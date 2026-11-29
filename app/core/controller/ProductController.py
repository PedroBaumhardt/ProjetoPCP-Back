from sqlalchemy.ext.asyncio import AsyncSession

from app.core.controller import BaseController
from app.core.service.ProductService import ProductService


class ProductController(BaseController[ProductService]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ProductService(session))

    async def get_all(self, params: dict | None = None) -> list[dict]:
        data = await self.service.get_all(params)
        return data

    async def get_by_id(self, id: str) -> dict:
        data = await self.service.get_by_id(id)
        return data

    async def get_structure(self, id: str) -> list[dict]:
        data = await self.service.get_structure(id)
        return data
