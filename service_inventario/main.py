import os
from fastapi import FastAPI, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

from models import Galpao, Zona, Corredor, Prateleira, SlotVertical, Lote, Produto
from strategies import EstrategiaFIFO, EstrategiaAmbiental, EstrategiaDensidade
from iterator import ColecaoArmazem

app = FastAPI(title="Warehouse Inventory Service")

# Enable CORS for cross-service and frontend interactions
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------
# SEEDING WAREHOUSE DATA
# -------------------------------------------------------------
def seed_warehouse() -> Galpao:
    zonas = []
    
    # Zona 1: Climatizada / Alta Segurança (Tipo A)
    # Adequada para inflamáveis e produtos sensíveis
    z1_corredores = []
    for c_num in [1, 2]:
        prateleiras = []
        for p_num in [1, 2]:
            slots = []
            for s_num in [1, 2, 3]:
                # Slots com volumes variados para demonstrar EstrategiaDensidade (10m³, 20m³, 50m³)
                vol = 10.0 if s_num == 1 else (20.0 if s_num == 2 else 50.0)
                slots.append(SlotVertical(id=f"Z1-C{c_num}-P{p_num}-S{s_num}", nivel=s_num, capacidade_volumetrica=vol))
            prateleiras.append(Prateleira(numero=p_num, altura=4.0, peso_maximo=5000.0, slots=slots))
        z1_corredores.append(Corredor(numero=c_num, largura=2.5, prateleiras=prateleiras))
    zonas.append(Zona(id="Z1", temperatura_limite=22.0, umidade_limite=45.0, tipo="A", corredores=z1_corredores))

    # Zona 2: Frio / Seco (Tipo B)
    # Adequada para alimentos e químicos moderados
    z2_corredores = []
    for c_num in [1, 2]:
        prateleiras = []
        for p_num in [1, 2]:
            slots = []
            for s_num in [1, 2, 3]:
                vol = 15.0 if s_num == 1 else (30.0 if s_num == 2 else 60.0)
                slots.append(SlotVertical(id=f"Z2-C{c_num}-P{p_num}-S{s_num}", nivel=s_num, capacidade_volumetrica=vol))
            prateleiras.append(Prateleira(numero=p_num, altura=3.5, peso_maximo=4000.0, slots=slots))
        z2_corredores.append(Corredor(numero=c_num, largura=3.0, prateleiras=prateleiras))
    zonas.append(Zona(id="Z2", temperatura_limite=15.0, umidade_limite=55.0, tipo="B", corredores=z2_corredores))

    # Zona 3: Geral (Tipo C)
    # Para mercadorias comuns, sem climatização
    z3_corredores = []
    for c_num in [1, 2]:
        prateleiras = []
        for p_num in [1, 2]:
            slots = []
            for s_num in [1, 2, 3]:
                vol = 20.0 if s_num == 1 else (40.0 if s_num == 2 else 80.0)
                slots.append(SlotVertical(id=f"Z3-C{c_num}-P{p_num}-S{s_num}", nivel=s_num, capacidade_volumetrica=vol))
            prateleiras.append(Prateleira(numero=p_num, altura=5.0, peso_maximo=8000.0, slots=slots))
        z3_corredores.append(Corredor(numero=c_num, largura=3.5, prateleiras=prateleiras))
    zonas.append(Zona(id="Z3", temperatura_limite=35.0, umidade_limite=75.0, tipo="C", corredores=z3_corredores))

    return Galpao(
        id="G1",
        nome="Galpao Logistica Central",
        capacidade_total=36,
        estrategia_ativa="FIFO",
        zonas=zonas
    )

galpao_db = seed_warehouse()

# Helper function to find a slot by its ID
def find_slot_by_id(slot_id: str) -> Optional[SlotVertical]:
    for zona in galpao_db.zonas:
        for corredor in zona.corredores:
            for prateleira in corredor.prateleiras:
                for slot in prateleira.slots:
                    if slot.id == slot_id:
                        return slot
    return None

# Helper function to find a zona by its ID
def find_zona_by_id(zona_id: str) -> Optional[Zona]:
    for zona in galpao_db.zonas:
        if zona.id == zona_id:
            return zona
    return None

# -------------------------------------------------------------
# PYDANTIC SCHEMAS FOR API REQUESTS
# -------------------------------------------------------------
class ProdutoSchema(BaseModel):
    codigo: str
    nome: str
    categoria: str
    validade: str
    classe_risco: str
    volume: float
    peso_unitario: float

class LoteSchema(BaseModel):
    numero: str
    data_chegada: str
    quantidade: int
    data_validade: str
    produtos: List[ProdutoSchema]

class EstrategiaConfigSchema(BaseModel):
    estrategia: str

# -------------------------------------------------------------
# API ENDPOINTS
# -------------------------------------------------------------

@app.get("/api/galpao")
def get_galpao():
    """Retorna o estado completo do galpão (layout físico e ocupação)."""
    return galpao_db.to_dict()

@app.post("/api/galpao/estrategia")
def set_estrategia(config: EstrategiaConfigSchema):
    """Muda a estratégia ativa de alocação."""
    est = config.estrategia.upper()
    if est not in ["FIFO", "AMBIENTAL", "DENSIDADE"]:
        raise HTTPException(status_code=400, detail="Estratégia inválida. Escolha entre: FIFO, AMBIENTAL, DENSIDADE")
    galpao_db.estrategia_ativa = est
    return {"status": "success", "estrategia_ativa": galpao_db.estrategia_ativa}

@app.post("/api/galpao/alocar")
def alocar_lote(lote_data: LoteSchema, estrategia_override: Optional[str] = None):
    """
    Aloca um lote utilizando a estratégia de alocação ativa (ou override).
    Retorna detalhes do slot alocado.
    """
    # Converter schema em entidade de domínio
    produtos = [
        Produto(
            codigo=p.codigo,
            nome=p.nome,
            categoria=p.categoria,
            validade=p.validade,
            classe_risco=p.classe_risco,
            volume=p.volume,
            peso_unitario=p.peso_unitario
        )
        for p in lote_data.produtos
    ]
    lote = Lote(
        numero=lote_data.numero,
        data_chegada=lote_data.data_chegada,
        quantidade=lote_data.quantidade,
        data_validade=lote_data.data_validade,
        produtos=produtos
    )

    # Selecionar a estratégia
    estrategia_nome = (estrategia_override or galpao_db.estrategia_ativa).upper()
    
    if estrategia_nome == "FIFO":
        estrategia = EstrategiaFIFO()
    elif estrategia_nome == "AMBIENTAL":
        estrategia = EstrategiaAmbiental()
    elif estrategia_nome == "DENSIDADE":
        estrategia = EstrategiaDensidade()
    else:
        raise HTTPException(status_code=400, detail="Estratégia de alocação desconhecida.")

    slot = estrategia.alocar(lote, galpao_db)
    
    if not slot:
        raise HTTPException(
            status_code=400, 
            detail=f"Não foi possível alocar o lote. Motivos possíveis: falta de espaço, prateleiras acima do limite de peso, incompatibilidade ambiental, ou zonas de destino bloqueadas. (Estratégia usada: {estrategia_nome})"
        )
        
    return {
        "status": "success",
        "mensagem": f"Lote {lote.numero} alocado com sucesso no slot {slot.id}!",
        "slot_id": slot.id,
        "estrategia_usada": estrategia_nome,
        "slot_detalhes": slot.to_dict()
    }

@app.post("/api/galpao/desocupar/{slot_id}")
def desocupar_slot(slot_id: str):
    """Libera o slot informado, removendo o lote atual."""
    slot = find_slot_by_id(slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot não encontrado.")
    if not slot.ocupado:
        return {"status": "ignored", "mensagem": "O slot já está livre."}
    
    lote_removido = slot.desocupar()
    return {
        "status": "success",
        "mensagem": f"Slot {slot_id} liberado com sucesso.",
        "lote_removido": lote_removido.to_dict() if lote_removido else None
    }

@app.post("/api/zona/{zona_id}/bloquear")
def bloquear_zona(zona_id: str):
    """
    Bloqueia uma zona por motivos de segurança.
    Novos lotes não poderão ser alocados nessa zona.
    """
    zona = find_zona_by_id(zona_id)
    if not zona:
        raise HTTPException(status_code=404, detail="Zona não encontrada.")
    zona.bloqueado = True
    return {"status": "success", "mensagem": f"Zona {zona_id} BLOQUEADA com sucesso.", "zona": zona.to_dict()}

@app.post("/api/zona/{zona_id}/liberar")
def liberar_zona(zona_id: str):
    """Libera uma zona bloqueada para operações normais."""
    zona = find_zona_by_id(zona_id)
    if not zona:
        raise HTTPException(status_code=404, detail="Zona não encontrada.")
    zona.bloqueado = False
    return {"status": "success", "mensagem": f"Zona {zona_id} LIBERADA com sucesso.", "zona": zona.to_dict()}

@app.get("/api/produtos")
def get_produtos():
    """
    Itera sobre o estoque do galpão usando o padrão Iterator (ColecaoArmazem + GalpaoAlocador).
    Retorna uma lista plana de todos os produtos armazenados.
    """
    colecao = ColecaoArmazem(galpao_db)
    iterator = colecao.createIterator()
    
    produtos_list = []
    while iterator.hasNext():
        produto = iterator.next()
        produtos_list.append(produto.to_dict())
        
    return {
        "total_produtos": len(produtos_list),
        "produtos": produtos_list
    }

# -------------------------------------------------------------
# STATIC FILES SERVING (Dashboard Web UI)
# -------------------------------------------------------------
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
else:
    # Caso diretório estático não exista temporariamente, cria apenas uma mensagem de fallback
    @app.get("/")
    def index():
        return {"mensagem": "ServiceInventario ativo. Dashboard não encontrado no diretório static/."}
