from datetime import date
from typing import Sequence

from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model.OrdemProducaoModel import OrdemProducaoModel
from app.core.repository.BaseRepository import BaseRepository

# Ordem real dos valores, em vez da alfabetica
_ORDEM_PRIORIDADE = {"baixa": 0, "normal": 1, "alta": 2}
_ORDEM_STATUS = {"liberada": 0, "em_producao": 1, "concluida": 2, "cancelada": 3}


class OrdemProducaoRepository(BaseRepository[OrdemProducaoModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, OrdemProducaoModel)

    # Filtros da tabela de ordens de producao, cada param tem o nome da coluna; params vazios ou desconhecidos sao ignorados
    async def get_all(self, params: dict | None = None) -> Sequence[OrdemProducaoModel]:
        params = {k: v for k, v in (params or {}).items() if v}
        stmt = select(OrdemProducaoModel)

        if "numero" in params:
            stmt = stmt.where(OrdemProducaoModel.numero.icontains(params["numero"], autoescape=True))
        if "pedido_numero" in params:
            stmt = stmt.where(OrdemProducaoModel.pedido_numero.icontains(params["pedido_numero"], autoescape=True))
        if "produto_codigo" in params:
            stmt = stmt.where(OrdemProducaoModel.produto_codigo == params["produto_codigo"])
        if "data_inicio_prevista" in params:
            stmt = stmt.where(OrdemProducaoModel.data_inicio_prevista == date.fromisoformat(params["data_inicio_prevista"]))
        if "data_fim_prevista" in params:
            stmt = stmt.where(OrdemProducaoModel.data_fim_prevista == date.fromisoformat(params["data_fim_prevista"]))
        # Varios valores vem separados por virgula (status=liberada,em_producao)
        if "prioridade" in params:
            stmt = stmt.where(OrdemProducaoModel.prioridade.in_(params["prioridade"].split(",")))
        if "status" in params:
            stmt = stmt.where(OrdemProducaoModel.status.in_(params["status"].split(",")))

        stmt = self._order_by(stmt, params.get("order_by", ""))

        result = await self.session.execute(stmt)
        return result.scalars().all()

    # order_by=coluna (crescente) ou -coluna (decrescente); sem order_by ou com coluna que nao existe, segue a fila (sequencia_programacao)
    def _order_by(self, stmt, order_by: str):
        desc = order_by.startswith("-")
        nome = order_by.removeprefix("-")
        if nome not in OrdemProducaoModel.__table__.columns:
            desc, nome = False, "sequencia_programacao"

        coluna = getattr(OrdemProducaoModel, nome)
        if nome == "prioridade":
            coluna = case(_ORDEM_PRIORIDADE, value=coluna, else_=len(_ORDEM_PRIORIDADE))
        elif nome == "status":
            coluna = case(_ORDEM_STATUS, value=coluna, else_=len(_ORDEM_STATUS))
        elif nome == "sequencia_programacao":
            # Fora da fila (-1) vira NULL pra ficar sempre no fim, nos dois sentidos
            coluna = case((coluna < 0, None), else_=coluna)

        ordem = coluna.desc() if desc else coluna.asc()
        # numero desempata, pra ordem das linhas iguais nao mudar entre requests
        return stmt.order_by(ordem.nulls_last(), OrdemProducaoModel.numero)

    # maior sequencia_programacao entre todas as ordens (None se a tabela estiver vazia)
    async def get_highest_sequencia_programacao(self) -> int | None:
        result = await self.session.execute(select(func.max(OrdemProducaoModel.sequencia_programacao)))
        return result.scalar_one_or_none()

    # maior data_fim_prevista entre todas as ordens (None se a tabela estiver vazia)
    async def get_higher_data_fim_prevista(self) -> date | None:
        result = await self.session.execute(select(func.max(OrdemProducaoModel.data_fim_prevista)))
        return result.scalar_one_or_none()

    # ordens ordenadas por sequencia_programacao; se since for informado, apenas sequencia_programacao >= since
    async def get_all_sequence_ordered(self, since: int | None = None) -> Sequence[OrdemProducaoModel]:
        stmt = select(OrdemProducaoModel)
        if since is not None:
            stmt = stmt.where(OrdemProducaoModel.sequencia_programacao >= since)
        stmt = stmt.order_by(OrdemProducaoModel.sequencia_programacao)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    # ordem com a sequencia_programacao informada (None se nao existir)
    # valores negativos (-1 = fora da sequencia) nao identificam uma ordem unica, entao retornam None
    async def get_by_sequence_num(self, sequence_num: int) -> OrdemProducaoModel | None:
        if sequence_num < 0:
            return None
        result = await self.session.execute(
            select(OrdemProducaoModel).where(OrdemProducaoModel.sequencia_programacao == sequence_num)
        )
        return result.scalar_one_or_none()
