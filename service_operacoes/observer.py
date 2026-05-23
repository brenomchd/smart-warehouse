from abc import ABC, abstractmethod
from typing import List
import httpx
import logging

# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OperationsObserver")


class Alerta:
    def __init__(self, id: str, data_hora: str, descricao: str, nivel_criticidade: str, zona_id: str):
        self.id = id
        self.data_hora = data_hora
        self.descricao = descricao
        self.nivel_criticidade = nivel_criticidade  # INFO, WARNING, CRITICAL
        self.zona_id = zona_id

    def to_dict(self):
        return {
            "id": self.id,
            "data_hora": self.data_hora,
            "descricao": self.descricao,
            "nivel_criticidade": self.nivel_criticidade,
            "zona_id": self.zona_id
        }


class SensorObserver(ABC):
    @abstractmethod
    def update(self, alerta: Alerta) -> None:
        """Chamado pelo Subject quando ocorre um evento/alerta de sensor."""
        pass


class SensorSubject:
    def __init__(self):
        self._observers: List[SensorObserver] = []

    def attach(self, observer: SensorObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)
            logger.info(f"Observer {observer.__class__.__name__} anexado com sucesso.")

    def detach(self, observer: SensorObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)
            logger.info(f"Observer {observer.__class__.__name__} desanexado.")

    def notifyObservers(self, alerta: Alerta) -> None:
        logger.info(f"Notificando observadores sobre o alerta: {alerta.descricao}")
        for observer in self._observers:
            observer.update(alerta)


class BrigadaObserver(SensorObserver):
    """
    BrigadaObserver (implementa SensorObserver):
    Responsável por despachar brigadas de segurança e planejar rotas de evacuação em alertas críticos.
    """
    def __init__(self, brigadas: List):
        self.brigadas = brigadas  # Referência direta à lista em memória de Brigadas

    def update(self, alerta: Alerta) -> None:
        if alerta.nivel_criticidade == "CRITICAL":
            logger.warning(f"[BrigadaObserver] Alerta CRÍTICO recebido da ZONA {alerta.zona_id}. Despachando brigada!")
            
            # Encontra a primeira brigada disponível e despacha
            despachada = False
            for brigada in self.brigadas:
                if brigada.status == "DISPONIVEL":
                    brigada.status = "ATENDENDO_ALERTA"
                    logger.info(f"[BrigadaObserver] Brigada '{brigada.nome_oficial}' despachada para a ZONA {alerta.zona_id}.")
                    despachada = True
                    break
                    
            if not despachada:
                logger.error("[BrigadaObserver] Todas as brigadas estão ocupadas atendendo a outros alertas!")
                
            self.priorizarRotaEvacuacao(alerta.zona_id)

    def priorizarRotaEvacuacao(self, zona_id: str) -> None:
        """
        Determina e registra a prioridade da rota de evacuação.
        """
        logger.info(f"[BrigadaObserver] Rota de evacuação priorizada para a ZONA {zona_id}. Saídas de emergência SUL/LESTE liberadas.")


class ServicoOperacoes(SensorObserver):
    """
    ServicoOperacoes (implementa SensorObserver):
    Gerencia as zonas bloqueadas e coordena a segurança interagindo com o ServiceInventario via REST.
    """
    def __init__(self, inventory_service_url: str):
        self.inventory_service_url = inventory_service_url
        self.zonasBloqueadas: List[str] = []

    def update(self, alerta: Alerta) -> None:
        # Se for um alerta crítico, bloqueia a zona no Inventário para novas alocações
        if alerta.nivel_criticidade == "CRITICAL":
            if alerta.zona_id not in self.zonasBloqueadas:
                logger.warning(f"[ServicoOperacoes] Alerta CRÍTICO! Solicitando bloqueio imediato da ZONA {alerta.zona_id} no Inventário.")
                self.bloquearZona(alerta.zona_id)
        
    def bloquearZona(self, zona_id: str) -> None:
        """Comunica com o ServiceInventario via chamada HTTP para bloquear a zona física."""
        if zona_id not in self.zonasBloqueadas:
            self.zonasBloqueadas.append(zona_id)
            
        url = f"{self.inventory_service_url}/api/zona/{zona_id}/bloquear"
        try:
            # Síncrono para garantir o bloqueio imediato de segurança
            response = httpx.post(url, timeout=5.0)
            if response.status_code == 200:
                logger.info(f"[ServicoOperacoes] ZONA {zona_id} bloqueada com sucesso no ServiceInventario.")
            else:
                logger.error(f"[ServicoOperacoes] Falha ao bloquear ZONA {zona_id}. Status Code: {response.status_code}")
        except Exception as e:
            logger.error(f"[ServicoOperacoes] Erro de rede ao tentar bloquear ZONA {zona_id}: {str(e)}")

    def liberarZona(self, zona_id: str) -> None:
        """Comunica com o ServiceInventario via chamada HTTP para desbloquear a zona física."""
        if zona_id in self.zonasBloqueadas:
            self.zonasBloqueadas.remove(zona_id)
            
        url = f"{self.inventory_service_url}/api/zona/{zona_id}/liberar"
        try:
            response = httpx.post(url, timeout=5.0)
            if response.status_code == 200:
                logger.info(f"[ServicoOperacoes] ZONA {zona_id} liberada com sucesso no ServiceInventario.")
            else:
                logger.error(f"[ServicoOperacoes] Falha ao liberar ZONA {zona_id}. Status Code: {response.status_code}")
        except Exception as e:
            logger.error(f"[ServicoOperacoes] Erro de rede ao tentar liberar ZONA {zona_id}: {str(e)}")
