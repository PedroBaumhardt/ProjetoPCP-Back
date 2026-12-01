import datetime
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model import PedidoModel
from app.core.repository import PedidoRepository
from app.core.service import BaseService
from app.core.service.ProductionOrderService import ProductionOrderService


class OrderService(BaseService[PedidoModel]):
    _INITIAL_STATUS: str = "pendente"

    def __init__(self, session: AsyncSession):
        super().__init__(PedidoRepository(session))

    async def get_all(self, params: dict | None = None) -> list[dict]:
        data = await self.repository.get_all(params)
        dict_data = []
        for item in data:
            dict_data.append(item.to_dict())
        return dict_data

    async def get_by_id(self, id: str) -> dict:
        data = await self.repository.get_by_id(uuid.UUID(id))
        if not data:
            raise ValueError("Pedido não encontrado")
        return data.to_dict()

    async def create(self,
                     numero: str | None,
                     cliente_id: str,
                     produto_codigo: str,
                     prioridade: str,
                     quantidade: int,
                     data_pedido: datetime.date,
                     data_entrega: datetime.date,
                     production_order_numero: str | None,
                     observacao: str | None = None,
                     ) -> None:
        mdl = PedidoModel(
            cliente_id=uuid.UUID(cliente_id),
            produto_codigo=produto_codigo,
            quantidade=quantidade,
            data_pedido=data_pedido,
            data_entrega=data_entrega,
            prioridade=prioridade,
            status=self._INITIAL_STATUS,
        )
        # Sem numero o banco gera; None explicito iria como NULL no insert
        if numero is not None:
            mdl.numero = numero
        mdl = await self.repository.create(mdl)

        # Toda ordem (pedido) cria junto a sua ordem de producao, vinculada pelo numero do pedido
        production_order_service = ProductionOrderService(self.repository.session)
        await production_order_service.create(
            numero=production_order_numero,
            produto_codigo=produto_codigo,
            prioridade=prioridade,
            quantidade_planejada=quantidade,
            pedido_numero=mdl.numero,
            observacao=observacao,
        )

    async def update_priority(self, id: str, priority: str) -> None:
        mdl = await self.repository.get_by_id(uuid.UUID(id))
        if not mdl:
            raise ValueError("Pedido não encontrado")
        mdl.prioridade = priority
        await self.repository.update(mdl)
