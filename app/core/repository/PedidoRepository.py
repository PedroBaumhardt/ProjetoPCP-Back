from datetime import date
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model.PedidoModel import PedidoModel
from app.core.repository.BaseRepository import BaseRepository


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

        result = await self.session.execute(stmt)
        return result.scalars().all()
