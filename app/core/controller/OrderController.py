from sqlalchemy.ext.asyncio import AsyncSession

from app.core.controller import BaseController
from app.core.service.OrderService import OrderService
from app.core.schema.OrderSchema import OrderSchema


class OrderController(BaseController[OrderService]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(OrderService(session))

    async def get_all(self, params: dict | None = None) -> list[dict]:
        data = await self.service.get_all(params)
        return data

    async def get_by_id(self, id: str) -> dict:
        data = await self.service.get_by_id(id)
        return data

    async def create(self, order: OrderSchema) -> None:
        await self.service.create(
            numero=order.code,
            cliente_id=order.customer,
            produto_codigo=order.product,
            prioridade=order.priority_str(),
            quantidade=order.quantity,
            data_pedido=order.order_date,
            data_entrega=order.delivery_date,
            production_order_numero=order.production_order_code,
            observacao=order.observation,
        )

    async def update_priority(self, id: str, priority: str) -> None:
        await self.service.update_priority(id, priority)
