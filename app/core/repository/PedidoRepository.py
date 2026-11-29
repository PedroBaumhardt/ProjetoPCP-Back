from datetime import date
from typing import Sequence

from sqlalchemy import select, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model.PedidoModel import PedidoModel
from app.core.repository.BaseRepository import BaseRepository

# Ordem real dos valores, em vez da alfabetica
_ORDEM_PRIORIDADE = {"baixa": 0, "normal": 1, "alta": 2}
_ORDEM_STATUS = {"pendente": 0, "em_producao": 1, "atendido": 2, "cancelado": 3}


class PedidoRepository(BaseRepository[PedidoModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, PedidoModel)

    # Filtros da tabela de pedidos, cada param tem o nome da coluna; params vazios ou desconhecidos sao ignorados
    async def get_all(self, params: dict | None = None) -> Sequence[PedidoModel]:
        params = {k: v for k, v in (params or {}).items() if v}
        stmt = select(PedidoModel)

        if "numero" in params:
            stmt = stmt.where(PedidoModel.numero.icontains(params["numero"], autoescape=True))
        if "produto_codigo" in params:
            stmt = stmt.where(PedidoModel.produto_codigo == params["produto_codigo"])
        if "data_pedido" in params:
            stmt = stmt.where(PedidoModel.data_pedido == date.fromisoformat(params["data_pedido"]))
        if "data_entrega" in params:
            stmt = stmt.where(PedidoModel.data_entrega == date.fromisoformat(params["data_entrega"]))
        # Varios valores vem separados por virgula (status=pendente,atendido)
        if "prioridade" in params:
            stmt = stmt.where(PedidoModel.prioridade.in_(params["prioridade"].split(",")))
        if "status" in params:
            stmt = stmt.where(PedidoModel.status.in_(params["status"].split(",")))

        if "order_by" in params:
            stmt = self._order_by(stmt, params["order_by"])

        result = await self.session.execute(stmt)
        return result.scalars().all()

    # order_by=coluna (crescente) ou -coluna (decrescente); coluna que nao existe e ignorada
    def _order_by(self, stmt, order_by: str):
        desc = order_by.startswith("-")
        nome = order_by.removeprefix("-")
        if nome not in PedidoModel.__table__.columns:
            return stmt

        coluna = getattr(PedidoModel, nome)
        if nome == "prioridade":
            coluna = case(_ORDEM_PRIORIDADE, value=coluna, else_=len(_ORDEM_PRIORIDADE))
        elif nome == "status":
            coluna = case(_ORDEM_STATUS, value=coluna, else_=len(_ORDEM_STATUS))

        # numero desempata, pra ordem das linhas iguais nao mudar entre requests
        return stmt.order_by(coluna.desc() if desc else coluna.asc(), PedidoModel.numero)
