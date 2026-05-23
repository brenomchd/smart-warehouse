from abc import ABC, abstractmethod
from typing import List, Optional
from models import SlotVertical, Produto, Galpao

class IteratorProduto(ABC):
    @abstractmethod
    def hasNext(self) -> bool:
        """Retorna True se houver mais produtos para iterar."""
        pass

    @abstractmethod
    def next(self) -> Produto:
        """Retorna o próximo produto da iteração."""
        pass


class GalpaoAlocador(IteratorProduto):
    """
    Iterador concreto que percorre os slots ocupados do galpão
    e itera sobre os produtos contidos nos lotes desses slots.
    """
    def __init__(self, slots_ocupados: List[SlotVertical]):
        # Coleção interna de slots verticais ocupados (conforme UML)
        self.colecaoInterna: List[SlotVertical] = slots_ocupados
        self.posicaoAtual: int = 0  # Índice do slot atual
        self.produto_index: int = 0 # Índice do produto dentro do lote atual

    def hasNext(self) -> bool:
        # Se a posição atual passou da lista de slots, terminamos
        if self.posicaoAtual >= len(self.colecaoInterna):
            return False
            
        slot_atual = self.colecaoInterna[self.posicaoAtual]
        if not slot_atual.lote or not slot_atual.lote.produtos:
            # Pula slots inválidos ou vazios se houver
            self.posicaoAtual += 1
            self.produto_index = 0
            return self.hasNext()
            
        # Se o index do produto ultrapassou os produtos do lote atual, avança para o próximo slot
        if self.produto_index >= len(slot_atual.lote.produtos):
            self.posicaoAtual += 1
            self.produto_index = 0
            return self.hasNext()
            
        return True

    def next(self) -> Produto:
        if not self.hasNext():
            raise StopIteration("Fim da iteração.")
            
        slot_atual = self.colecaoInterna[self.posicaoAtual]
        produto = slot_atual.lote.produtos[self.produto_index]
        
        # Avança o índice do produto para a próxima chamada
        self.produto_index += 1
        return produto


class ColecaoArmazem:
    """
    Representa a coleção de produtos armazenados no galpão.
    Atua como o Aggregate do padrão Iterator.
    """
    def __init__(self, galpao: Galpao):
        self.galpao = galpao

    def createIterator(self) -> IteratorProduto:
        """
        Coleta todos os slots verticais ocupados do galpão
        e retorna um novo GalpaoAlocador para percorrê-los.
        """
        slots_ocupados: List[SlotVertical] = []
        for zona in self.galpao.zonas:
            for corredor in zona.corredores:
                for prateleira in corredor.prateleiras:
                    for slot in prateleira.slots:
                        if slot.ocupado and slot.lote:
                            slots_ocupados.append(slot)
                            
        return GalpaoAlocador(slots_ocupados)
