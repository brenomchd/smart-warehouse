from typing import List, Optional

class Produto:
    def __init__(
        self,
        codigo: str,
        nome: str,
        categoria: str,
        validade: str,
        classe_risco: str,
        volume: float,
        peso_unitario: float
    ):
        self.codigo = codigo
        self.nome = nome
        self.categoria = categoria
        self.validade = validade
        self.classe_risco = classe_risco
        self.volume = volume
        self.peso_unitario = peso_unitario

    def to_dict(self):
        return {
            "codigo": self.codigo,
            "nome": self.nome,
            "categoria": self.categoria,
            "validade": self.validade,
            "classe_risco": self.classe_risco,
            "volume": self.volume,
            "peso_unitario": self.peso_unitario
        }


class Lote:
    def __init__(
        self,
        numero: str,
        data_chegada: str,
        quantidade: int,
        data_validade: str,
        produtos: List[Produto]
    ):
        self.numero = numero
        self.data_chegada = data_chegada
        self.quantidade = quantidade
        self.data_validade = data_validade
        self.produtos = produtos

    @property
    def volume_total(self) -> float:
        return sum(p.volume for p in self.produtos) * self.quantidade

    @property
    def peso_total(self) -> float:
        return sum(p.peso_unitario for p in self.produtos) * self.quantidade

    def to_dict(self):
        return {
            "numero": self.numero,
            "data_chegada": self.data_chegada,
            "quantidade": self.quantidade,
            "data_validade": self.data_validade,
            "produtos": [p.to_dict() for p in self.produtos],
            "volume_total": self.volume_total,
            "peso_total": self.peso_total
        }


class SlotVertical:
    def __init__(
        self,
        id: str,
        nivel: int,
        capacidade_volumetrica: float,
        ocupado: bool = False,
        lote: Optional[Lote] = None
    ):
        self.id = id
        self.nivel = nivel
        self.capacidade_volumetrica = capacidade_volumetrica
        self.ocupado = ocupado
        self.lote = lote

    def alocar_lote(self, lote: Lote) -> bool:
        if self.ocupado:
            return False
        self.lote = lote
        self.ocupado = True
        return True

    def desocupar(self) -> Optional[Lote]:
        lote = self.lote
        self.lote = None
        self.ocupado = False
        return lote

    def to_dict(self):
        return {
            "id": self.id,
            "nivel": self.nivel,
            "ocupado": self.ocupado,
            "capacidade_volumetrica": self.capacidade_volumetrica,
            "lote": self.lote.to_dict() if self.lote else None
        }


class Prateleira:
    def __init__(
        self,
        numero: int,
        altura: float,
        peso_maximo: float,
        slots: List[SlotVertical]
    ):
        self.numero = numero
        self.altura = altura
        self.peso_maximo = peso_maximo
        self.slots = slots

    def to_dict(self):
        return {
            "numero": self.numero,
            "altura": self.altura,
            "peso_maximo": self.peso_maximo,
            "slots": [s.to_dict() for s in self.slots]
        }


class Corredor:
    def __init__(
        self,
        numero: int,
        largura: float,
        prateleiras: List[Prateleira]
    ):
        self.numero = numero
        self.largura = largura
        self.prateleiras = prateleiras

    def to_dict(self):
        return {
            "numero": self.numero,
            "largura": self.largura,
            "prateleiras": [p.to_dict() for p in self.prateleiras]
        }


class Zona:
    def __init__(
        self,
        id: str,
        temperatura_limite: float,
        umidade_limite: float,
        tipo: str,
        corredores: List[Corredor],
        bloqueado: bool = False
    ):
        self.id = id
        self.temperatura_limite = temperatura_limite
        self.umidade_limite = umidade_limite
        self.tipo = tipo  # A, B, C
        self.corredores = corredores
        self.bloqueado = bloqueado

    def to_dict(self):
        return {
            "id": self.id,
            "temperatura_limite": self.temperatura_limite,
            "umidade_limite": self.umidade_limite,
            "tipo": self.tipo,
            "bloqueado": self.bloqueado,
            "corredores": [c.to_dict() for c in self.corredores]
        }


class Galpao:
    def __init__(
        self,
        id: str,
        nome: str,
        capacidade_total: int,
        estrategia_ativa: str,
        zonas: List[Zona]
    ):
        self.id = id
        self.nome = nome
        self.capacidade_total = capacidade_total
        self.estrategia_ativa = estrategia_ativa  # 'FIFO', 'Ambiental', 'Densidade'
        self.zonas = zonas

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "capacidade_total": self.capacidade_total,
            "estrategia_ativa": self.estrategia_ativa,
            "zonas": [z.to_dict() for z in self.zonas]
        }
