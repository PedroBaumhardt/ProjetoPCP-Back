import datetime
import math
import uuid
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.model import OrdemProducaoModel
from app.core.repository import OrdemProducaoRepository
from app.core.service import BaseService
from app.core.service.ProductService import ProductService
from app.core.service.ProductStructureService import ProductStructureService
from app.core.service.StockService import StockService

_MINUTES_PER_DAY = 24 * 60

class ProductionOrderService(BaseService[OrdemProducaoModel]):
    repository: OrdemProducaoRepository

    _STATUS: dict[str, str] = {
        "ready": "liberada",
        "in_progress": "em_producao",
        "finished": "concluida",
        "cancelled": "cancelada",
    }
    _INITIAL_STATUS: str = _STATUS["ready"]
    _OUTSIDE_SEQUENCE: int = -1

    def __init__(self, session: AsyncSession):
        super().__init__(OrdemProducaoRepository(session))

    async def get_all(self, params: dict | None = None) -> list[dict]:
        data = await self.repository.get_all(params)
        dict_data = []
        for item in data:
            dict_data.append(item.to_dict())
        return dict_data

    async def get_by_id(self, id: str) -> dict:
        data = await self.repository.get_by_id(uuid.UUID(id))
        if not data:
            raise ValueError("Ordem de produção não encontrada")
        return data.to_dict()

    async def update_priority(self, id: str, priority: str) -> None:
        mdl = await self.repository.get_by_id(uuid.UUID(id))
        if not mdl:
            raise ValueError("Ordem de produção não encontrada")
        mdl.prioridade = priority
        await self.repository.update(mdl)

    async def create(self,
                     numero: str | None,
                     produto_codigo: str,
                     prioridade: str,
                     quantidade_planejada: int,
                     data_emissao: datetime.date | None = None,
                     pedido_numero: str | None = None,
                     observacao: str | None = None,
                     ) -> None:
        if data_emissao is None:
            data_emissao = datetime.date.today()

        sequencia_programacao = await self.repository.get_highest_sequencia_programacao()
        if sequencia_programacao is None:
            sequencia_programacao = -1
        sequencia_programacao += 1

        product_service = ProductService(self.repository.session)
        lote_minimo = await product_service.get_lote_minimo_by_code(produto_codigo)
        if quantidade_planejada < lote_minimo:
            raise ValueError("A quantidade planejada é menor que o lote mínimo do produto")

        production_days = await self._get_prod_time_by_code_in_days(produto_codigo,
                                                                    product_service,
                                                                    mult=quantidade_planejada)

        # Inicio e fim seguem a fila: a ordem entra no fim da sequencia, comecando quando a ultima termina (ou hoje, se vazia)
        data_inicio_prevista = await self.repository.get_higher_data_fim_prevista()
        if not data_inicio_prevista:
            data_inicio_prevista = datetime.date.today()
        data_fim_prevista = data_inicio_prevista + datetime.timedelta(days=production_days)

        status = self._INITIAL_STATUS
        quantidade_produzida = 0

        mdl = OrdemProducaoModel(
            produto_codigo=produto_codigo,
            pedido_numero=pedido_numero,
            prioridade=prioridade,
            sequencia_programacao=sequencia_programacao,
            quantidade_planejada=quantidade_planejada,
            quantidade_produzida=quantidade_produzida,
            data_emissao=data_emissao,
            data_inicio_prevista=data_inicio_prevista,
            data_fim_prevista=data_fim_prevista,
            status=status,
            observacao=observacao
        )
        # Sem numero o banco gera; None explicito iria como NULL no insert
        if numero is not None:
            mdl.numero = numero
        await self.repository.create(mdl)

    async def start(self, id: str) -> None:
        id = uuid.UUID(id)
        mdl = await self.repository.get_by_id(id)

        if not mdl:
            raise ValueError("Ordem de produção não encontrada")
        elif mdl.status != self._STATUS["ready"]:
            raise ValueError("A ordem de produção não está em um estado válido para iniciar")

        p_structure_service = ProductStructureService(self.repository.session)
        materials = await p_structure_service.get_material_quantities_with_product_code(mdl.produto_codigo)

        stock_service = StockService(self.repository.session)
        for material, qty_per_unit in materials.items():
            await stock_service.reserve_by_material_code(material, qty_per_unit * mdl.quantidade_planejada)

        mdl.status = self._STATUS["in_progress"]
        await self.repository.update(mdl)

    async def cancel(self, id: str) -> None:
        id = uuid.UUID(id)
        mdl = await self.repository.get_by_id(id)

        if not mdl:
            raise ValueError("Ordem de produção não encontrada")
        elif mdl.status == self._STATUS["finished"]:
            raise ValueError("A ordem de produção já foi concluída")

        mdl.status = self._STATUS["cancelled"]
        location = await self._remove_from_sequence(mdl)

        await self._recalc_ending_date_since(location)

    async def produce(self, id: str) -> int: # Produz um lote (lote_minimo do produto) e retorna a quantidade produzida até agora
        id = uuid.UUID(id)

        mdl = await self.repository.get_by_id(id)
        if mdl is None:
            raise ValueError("Ordem de produção não encontrada")
        elif mdl.status != self._STATUS["in_progress"]:
            raise ValueError("A ordem de produção não está em produção")
        elif mdl.quantidade_produzida >= mdl.quantidade_planejada:
            raise ValueError("A ordem de produção já atingiu a quantidade planejada")

        product_service = ProductService(self.repository.session)
        lote = await product_service.get_lote_minimo_by_code(mdl.produto_codigo)
        # O ultimo lote pode ser parcial: nunca produz/consome alem do que falta (nem do que foi reservado no start)
        lote = min(lote, mdl.quantidade_planejada - mdl.quantidade_produzida)

        # Consome da reserva feita no start a quantidade de cada material para o lote produzido
        p_structure_service = ProductStructureService(self.repository.session)
        materials = await p_structure_service.get_material_quantities_with_product_code(mdl.produto_codigo)

        stock_service = StockService(self.repository.session)
        for material, qty_per_unit in materials.items():
            await stock_service.consume_reserved_by_material_code(material, qty_per_unit * lote)

        mdl.quantidade_produzida += lote
        await self.repository.update(mdl)

        if mdl.quantidade_produzida >= mdl.quantidade_planejada:
            await self.end(mdl)

        return mdl.quantidade_produzida

    async def end(self, mdl: OrdemProducaoModel) -> None:
        mdl.status = self._STATUS["finished"]
        mdl.data_conclusao = datetime.date.today()
        location = await self._remove_from_sequence(mdl)

        await self._recalc_ending_date_since(location)

    async def update_sequence_number(self, id: str, new_seq_number: int) -> None:
        # Regras: Se novo numero já está na fila, trocam de lugar
        #         Se novo numero é maior que fim da fila, vai para o fim da fila
        id = uuid.UUID(id)

        if new_seq_number < 0:
            raise ValueError("O número de sequência não pode ser negativo")

        mdl = await self.repository.get_by_id(id)
        if mdl is None:
            raise ValueError("Ordem de produção não encontrada")
        elif mdl.status != self._STATUS["ready"]:
            raise ValueError("A ordem de produção não está em um estado válido para mudar de sequência")
        elif mdl.sequencia_programacao < 0:
            raise ValueError("A ordem de produção não está na fila")

        mdl_at_location = await self.repository.get_by_sequence_num(new_seq_number)
        if mdl_at_location is not None:
            await self._flip_sequence_numbers(mdl, mdl_at_location)
            return

        # Ainda contém a própria mdl, então nunca é None aqui. Após a remoção abaixo, essa posição fica livre
        end_of_queue = await self.repository.get_highest_sequencia_programacao()
        end_of_queue = cast(int, end_of_queue)

        location = await self._remove_from_sequence(mdl)
        mdl.sequencia_programacao = end_of_queue
        await self.repository.update(mdl)

        await self._recalc_ending_date_since(location)

    async def _flip_sequence_numbers(self, mdl1: OrdemProducaoModel, mdl2: OrdemProducaoModel) -> None:
        seq1, seq2 = mdl1.sequencia_programacao, mdl2.sequencia_programacao
        if seq1 == seq2:
            return

        # O índice único não é adiável: tira mdl1 da fila antes de trocar, gravando a cada passo
        mdl1.sequencia_programacao = self._OUTSIDE_SEQUENCE
        await self.repository.update(mdl1)

        mdl2.sequencia_programacao = seq1
        await self.repository.update(mdl2)

        mdl1.sequencia_programacao = seq2
        await self.repository.update(mdl1)

        await self._recalc_ending_date_since(min(seq1, seq2))

    @staticmethod
    async def _get_prod_time_by_code_in_days(cod: str, prod_service: ProductService, mult: int = 1) -> int:
        production_minutes = await prod_service.get_production_time_by_code(cod)
        production_minutes *= mult
        production_days = math.ceil(production_minutes / _MINUTES_PER_DAY)
        return production_days

    async def _remove_from_sequence(self, mdl: OrdemProducaoModel) -> int: # Retorna o local onde foi removido da sequencia
        starting_point = mdl.sequencia_programacao

        mdl.sequencia_programacao = self._OUTSIDE_SEQUENCE
        await self.repository.update(mdl)

        mdl_list = await self.repository.get_all_sequence_ordered(starting_point)
        for mdl in mdl_list:
            mdl.sequencia_programacao -= 1
            await self.repository.update(mdl)
        return starting_point

    async def _recalc_ending_date_since(self, since:int = 0) -> None:
        product_service = ProductService(self.repository.session)

        since_query = since
        if since < 0:
            raise KeyError("Não é possível calcular datas com sequência negativa")
        elif since > 0:
            since_query -= 1 # Faz a query buscando 1 anterior para usar de ponto de partida nos calculos

        mdl_list = await self.repository.get_all_sequence_ordered(since=since_query)
        if len(mdl_list) <= 0:
            return

        # Se vamos recalcular tudo, não tem uma data de partida
        curr_high_dt = mdl_list[0].data_fim_prevista if since > 0 else datetime.date.today()
        for mdl in mdl_list:
            if mdl.sequencia_programacao < since: continue

            # Inicio e fim sao calculados pela fila: cada ordem comeca quando a anterior termina
            start_dt = curr_high_dt
            production_time = await self._get_prod_time_by_code_in_days(mdl.produto_codigo,
                                                                         product_service,
                                                                         mult=mdl.quantidade_planejada)
            mdl.data_inicio_prevista = start_dt
            mdl.data_fim_prevista = start_dt + datetime.timedelta(days=production_time)
            curr_high_dt = mdl.data_fim_prevista

            await self.repository.update(mdl)