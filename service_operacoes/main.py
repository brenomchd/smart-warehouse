import os
import asyncio
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List

from models import Sensor, Brigada
from observer import SensorObserver, Alerta, BrigadaObserver, ServicoOperacoes

app = FastAPI(title="Warehouse Operations & Safety Service")

# Enable CORS for cross-service and frontend interactions
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

INVENTORY_SERVICE_URL = os.getenv("INVENTORY_SERVICE_URL", "http://service-inventario:8000")

# -------------------------------------------------------------
# MEMORY DATABASE SEED
# -------------------------------------------------------------
brigadas_db = [
    Brigada(id="B1", nome_oficial="Brigada Alpha (Resposta Rápida)", status="DISPONIVEL"),
    Brigada(id="B2", nome_oficial="Brigada Beta (Suporte e Resgate)", status="DISPONIVEL")
]

sensores_db = [
    # Zona 1 (Tipo A) - Temp máx 25°C, Umid máx 60%
    Sensor(id="S_TEMP_Z1", tipo="Temperatura", limite_seguranca=25.0, zona_id="Z1", leitura_atual=21.0),
    Sensor(id="S_HUM_Z1", tipo="Umidade", limite_seguranca=60.0, zona_id="Z1", leitura_atual=45.0),
    
    # Zona 2 (Tipo B) - Temp máx 20°C, Umid máx 70%
    Sensor(id="S_TEMP_Z2", tipo="Temperatura", limite_seguranca=20.0, zona_id="Z2", leitura_atual=15.0),
    Sensor(id="S_HUM_Z2", tipo="Umidade", limite_seguranca=70.0, zona_id="Z2", leitura_atual=50.0),
    
    # Zona 3 (Tipo C) - Temp máx 40°C, Umid máx 80%
    Sensor(id="S_TEMP_Z3", tipo="Temperatura", limite_seguranca=40.0, zona_id="Z3", leitura_atual=28.0),
    Sensor(id="S_HUM_Z3", tipo="Umidade", limite_seguranca=80.0, zona_id="Z3", leitura_atual=60.0),
]

alertas_ativos: List[Alerta] = []

# -------------------------------------------------------------
# DYNAMIC OBSERVER FOR LISTING ACTIVE ALERTS
# -------------------------------------------------------------
class AlertsLoggerObserver(SensorObserver):
    """
    Observer extra para capturar os alertas gerados e mantê-los na lista
    de alertas ativos em memória para exibição no dashboard.
    """
    def update(self, alerta: Alerta) -> None:
        # Evita duplicados para o mesmo sensor/zona
        for existing in alertas_ativos:
            if existing.zona_id == alerta.zona_id and existing.descricao.split(':')[0] == alerta.descricao.split(':')[0]:
                return
        alertas_ativos.append(alerta)

# Instanciar observadores principais
brigada_observer = BrigadaObserver(brigadas_db)
servico_operacoes = ServicoOperacoes(INVENTORY_SERVICE_URL)
alerts_logger = AlertsLoggerObserver()

# Anexar observadores a todos os sensores da base
def attach_observers():
    for sensor in sensores_db:
        sensor.attach(brigada_observer)
        sensor.attach(servico_operacoes)
        sensor.attach(alerts_logger)

attach_observers()

# -------------------------------------------------------------
# PYDANTIC SCHEMAS FOR API REQUESTS
# -------------------------------------------------------------
class LeituraSensorSchema(BaseModel):
    zona_id: str
    tipo: str  # "Temperatura" ou "Umidade"
    leitura: float

# -------------------------------------------------------------
# API ENDPOINTS
# -------------------------------------------------------------

@app.get("/api/sensores")
def get_sensores():
    """Retorna todos os sensores e suas leituras atuais."""
    return [s.to_dict() for s in sensores_db]

@app.get("/api/alertas")
def get_alertas():
    """Retorna a lista de alertas de segurança ativos."""
    return [a.to_dict() for a in alertas_ativos]

@app.get("/api/brigadas")
def get_brigadas():
    """Retorna o status atual das brigadas de segurança."""
    return [b.to_dict() for b in brigadas_db]

DEFAULT_SAFE_READINGS = {
    ("Z1", "Temperatura"): 21.0,
    ("Z1", "Umidade"): 45.0,
    ("Z2", "Temperatura"): 15.0,
    ("Z2", "Umidade"): 50.0,
    ("Z3", "Temperatura"): 28.0,
    ("Z3", "Umidade"): 60.0,
}

def processar_leitura(zona_id: str, tipo: str, leitura: float):
    # Encontra o sensor
    sensor_alvo = None
    for sensor in sensores_db:
        if sensor.zona_id == zona_id and sensor.tipo == tipo:
            sensor_alvo = sensor
            break
            
    if not sensor_alvo:
        return None, None

    # Executa a atualização
    alerta_gerado = sensor_alvo.atualizar_leitura(leitura)
    
    # Se a leitura voltou a um nível seguro, resolve o alerta correspondente
    if leitura <= sensor_alvo.limite_seguranca:
        # Remove alertas ativos deste sensor desta zona
        global alertas_ativos
        alertas_ativos = [
            a for a in alertas_ativos 
            if not (a.zona_id == zona_id and sensor_alvo.tipo in a.descricao)
        ]
        
        # Se não há mais alertas na zona, solicita a liberação da zona no inventário
        zona_com_alertas = any(a.zona_id == zona_id for a in alertas_ativos)
        if not zona_com_alertas and zona_id in servico_operacoes.zonasBloqueadas:
            servico_operacoes.liberarZona(zona_id)
            
        # Se todos os alertas foram limpos, libera as brigadas
        if len(alertas_ativos) == 0:
            for b in brigadas_db:
                b.status = "DISPONIVEL"
                
    return sensor_alvo, alerta_gerado

async def auto_resolve_sensor(zona_id: str, tipo: str):
    await asyncio.sleep(30)
    # Encontra a leitura padrão segura
    safe_reading = DEFAULT_SAFE_READINGS.get((zona_id, tipo), 20.0)
    processar_leitura(zona_id, tipo, safe_reading)

@app.post("/api/sensor/leitura")
def registrar_leitura(payload: LeituraSensorSchema, background_tasks: BackgroundTasks):
    """
    Simula e atualiza a leitura de um sensor de uma zona específica.
    Se o limite for excedido, o padrão Observer é disparado.
    Se um alerta crítico for gerado, agenda a auto-resolução para 30 segundos depois.
    """
    sensor_alvo, alerta_gerado = processar_leitura(payload.zona_id, payload.tipo, payload.leitura)
    if not sensor_alvo:
        raise HTTPException(
            status_code=404, 
            detail=f"Sensor do tipo '{payload.tipo}' para a zona '{payload.zona_id}' não encontrado."
        )
        
    # Se gerou um alerta crítico, agenda a auto-resolução
    if alerta_gerado and alerta_gerado.nivel_criticidade == "CRITICAL":
        background_tasks.add_task(auto_resolve_sensor, payload.zona_id, payload.tipo)
        
    return {
        "status": "success",
        "leitura_atualizada": sensor_alvo.to_dict(),
        "alerta_gerado": alerta_gerado.to_dict() if alerta_gerado else None
    }

@app.post("/api/sensores/reset")
def reset_sensores():
    """
    Reseta o estado de todos os sensores e brigadas para condições normais de segurança,
    limpa todos os alertas ativos e desbloqueia qualquer zona bloqueada no Inventário.
    """
    global alertas_ativos
    alertas_ativos.clear()
    
    # Resetar leituras para valores de segurança padrão
    for sensor in sensores_db:
        if sensor.tipo == "Temperatura":
            sensor.leitura_atual = 20.0 if sensor.zona_id != "Z3" else 28.0
        else:
            sensor.leitura_atual = 45.0 if sensor.zona_id != "Z3" else 60.0
            
    # Resetar brigadas
    for brigada in brigadas_db:
        brigada.status = "DISPONIVEL"
        
    # Desbloquear todas as zonas bloqueadas no inventário
    zonas_para_liberar = list(servico_operacoes.zonasBloqueadas)
    for zona_id in zonas_para_liberar:
        servico_operacoes.liberarZona(zona_id)
        
    return {
        "status": "success",
        "mensagem": "Todos os sensores, brigadas e zonas foram restaurados ao estado de segurança padrão."
    }
