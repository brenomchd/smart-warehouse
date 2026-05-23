from abc import ABC, abstractmethod
from typing import Optional
from models import Lote, Galpao, SlotVertical, Zona, Produto

class EstrategiaAlocacao(ABC):
    @abstractmethod
    def alocar(self, lote: Lote, galpao: Galpao) -> Optional[SlotVertical]:
        """
        Aloca o lote no galpão seguindo a estratégia específica.
        Retorna o slot vertical selecionado se alocado com sucesso, ou None se nenhum slot disponível for encontrado.
        """
        pass


class EstrategiaFIFO(EstrategiaAlocacao):
    """
    Estratégia FIFO (First-In-First-Out / Primeiro Disponível):
    Aloca o lote no primeiro slot livre e não bloqueado encontrado de forma sequencial.
    """
    def alocar(self, lote: Lote, galpao: Galpao) -> Optional[SlotVertical]:
        for zona in galpao.zonas:
            if zona.bloqueado:
                continue
            for corredor in zona.corredores:
                for prateleira in corredor.prateleiras:
                    # Verifica se a prateleira suporta o peso do lote
                    if lote.peso_total > prateleira.peso_maximo:
                        continue
                    for slot in prateleira.slots:
                        if not slot.ocupado:
                            # Verifica se o volume do lote cabe no slot
                            if lote.volume_total <= slot.capacidade_volumetrica:
                                slot.alocar_lote(lote)
                                return slot
        return None


class EstrategiaAmbiental(EstrategiaAlocacao):
    """
    Estratégia Ambiental:
    Aloca o lote validando a compatibilidade de segurança do produto com os limites ambientais da zona.
    """
    def alocar(self, lote: Lote, galpao: Galpao) -> Optional[SlotVertical]:
        for zona in galpao.zonas:
            if zona.bloqueado:
                continue
            
            # Valida compatibilidade ambiental para todos os produtos do lote
            compativel = True
            for produto in lote.produtos:
                if not self.validaCompatibilidadeSensor(zona, produto):
                    compativel = False
                    break
            
            if not compativel:
                continue
                
            for corredor in zona.corredores:
                for prateleira in corredor.prateleiras:
                    if lote.peso_total > prateleira.peso_maximo:
                        continue
                    for slot in prateleira.slots:
                        if not slot.ocupado and lote.volume_total <= slot.capacidade_volumetrica:
                            slot.alocar_lote(lote)
                            return slot
        return None

    def validaCompatibilidadeSensor(self, zona: Zona, produto: Produto) -> bool:
        """
        Valida se as características de risco do produto são compatíveis com os limites e tipo da zona.
        """
        # Se a zona estiver bloqueada por alertas de segurança, é incompatível
        if zona.bloqueado:
            return False

        # Regras de negócio de exemplo baseadas em classe_risco e tipo da zona:
        # Classe de risco: "Inflamavel", "Quimico", "Alimenticio", "Geral"
        # Tipo de Zona: A (Climatizado/Seguro), B (Frio/Seco), C (Geral)
        
        risco = produto.classe_risco.upper()
        tipo_zona = zona.tipo.upper()
        
        if risco == "INFLAMAVEL":
            # Inflamáveis precisam de zonas climatizadas de alta segurança (Tipo A) com limite de temperatura baixo (< 25°C)
            if tipo_zona != "A" or zona.temperatura_limite > 25.0:
                return False
                
        elif risco == "ALIMENTICIO":
            # Alimentícios precisam de zonas frias ou climatizadas (Tipo A ou B) com controle de umidade (< 60%)
            if tipo_zona not in ["A", "B"] or zona.umidade_limite > 60.0:
                return False
                
        elif risco == "QUIMICO":
            # Químicos não podem ser armazenados em zonas gerais de carga padrão (Tipo C)
            if tipo_zona == "C":
                return False

        return True


class EstrategiaDensidade(EstrategiaAlocacao):
    """
    Estratégia de Densidade:
    Maximiza a ocupação volumétrica escolhendo o slot que melhor se ajusta ao volume do lote.
    """
    def alocar(self, lote: Lote, galpao: Galpao) -> Optional[SlotVertical]:
        melhor_slot: Optional[SlotVertical] = None
        melhor_eficiencia = -1.0
        
        for zona in galpao.zonas:
            if zona.bloqueado:
                continue
            for corredor in zona.corredores:
                for prateleira in corredor.prateleiras:
                    if lote.peso_total > prateleira.peso_maximo:
                        continue
                    for slot in prateleira.slots:
                        if not slot.ocupado and lote.volume_total <= slot.capacidade_volumetrica:
                            eficiencia = self.calcularOtimizacaoEspaco(slot, lote.volume_total)
                            # Queremos o slot onde o lote ocupe a maior porcentagem possível (eficiência mais próxima de 1.0)
                            if eficiencia > melhor_eficiencia:
                                melhor_eficiencia = eficiencia
                                melhor_slot = slot
                                
        if melhor_slot:
            melhor_slot.alocar_lote(lote)
            return melhor_slot
            
        return None

    def calcularOtimizacaoEspaco(self, slot: SlotVertical, volume_lote: float) -> float:
        """
        Calcula a taxa de ocupação volumétrica do slot (valor entre 0 e 1).
        """
        if slot.capacidade_volumetrica <= 0:
            return 0.0
        return volume_lote / slot.capacidade_volumetrica
