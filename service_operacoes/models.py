import uuid
from datetime import datetime
from typing import List, Optional
from observer import SensorSubject, Alerta

class Brigada:
    def __init__(self, id: str, nome_oficial: str, status: str = "DISPONIVEL"):
        self.id = id
        self.nome_oficial = nome_oficial
        self.status = status  # "DISPONIVEL", "ATENDENDO_ALERTA"

    def to_dict(self):
        return {
            "id": self.id,
            "nome_oficial": self.nome_oficial,
            "status": self.status
        }


class Sensor(SensorSubject):
    def __init__(self, id: str, tipo: str, limite_seguranca: float, zona_id: str, leitura_atual: float = 0.0):
        super().__init__()
        self.id = id
        self.tipo = tipo  # "Temperatura", "Umidade"
        self.leitura_atual = leitura_atual
        self.limite_seguranca = limite_seguranca
        self.zona_id = zona_id

    def atualizar_leitura(self, nova_leitura: float) -> Optional[Alerta]:
        """
        Atualiza a leitura do sensor. Se o limite de segurança for ultrapassado,
        cria um ALERTA e notifica todos os observadores anexados.
        """
        self.leitura_atual = nova_leitura
        
        # Se ultrapassar o limite, gera um alerta e dispara padrão Observer
        if self.leitura_atual > self.limite_seguranca:
            excesso = self.leitura_atual - self.limite_seguranca
            alerta = Alerta(
                id=str(uuid.uuid4())[:8],
                data_hora=datetime.now().isoformat(),
                descricao=f"Alerta de segurança na ZONA {self.zona_id}: {self.tipo} atual ({self.leitura_atual}) excedeu o limite seguro de {self.limite_seguranca} por {excesso:.1f} unidades!",
                nivel_criticidade="CRITICAL",
                zona_id=self.zona_id
            )
            self.notifyObservers(alerta)
            return alerta
            
        return None

    def to_dict(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "leitura_atual": self.leitura_atual,
            "limite_seguranca": self.limite_seguranca,
            "zona_id": self.zona_id
        }
