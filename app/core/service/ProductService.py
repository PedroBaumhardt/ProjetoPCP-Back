import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model import ProdutoModel
from app.core.repository import ProdutoRepository
from app.core.service import BaseService
from app.core.service.ProductStructureService import ProductStructureService


class ProductService(BaseService[ProdutoModel]):
    repository: ProdutoRepository

    def __init__(self, session: AsyncSession):
        super().__init__(ProdutoRepository(session))

    async def get_all(self, params: dict | None = None) -> list[dict]:
        data = await self.repository.get_all(params)
        dict_data = []
        for item in data:
            dict_data.append(item.to_dict())
        return dict_data

    async def get_by_id(self, id: str) -> dict:
        data = await self.repository.get_by_id(uuid.UUID(id))
        if not data:
            raise ValueError("Produto não encontrado")
        return data.to_dict()

    async def get_structure(self, id: str) -> list[dict]:
        if not await self.repository.get_by_id(uuid.UUID(id)):
            raise ValueError("Produto não encontrado")
        p_structure_service = ProductStructureService(self.repository.session)
        return await p_structure_service.get_components_by_product_id(id)

    async def get_lote_minimo_by_code(self, codigo: str) -> int:
        lote_minimo = await self.repository.get_lote_minimo_by_code(codigo)
        if lote_minimo is None:
            raise ValueError("Produto não encontrado")
        return lote_minimo

    async def get_production_time_by_code(self, codigo: str) -> float:
        total = await self.repository.get_production_time_by_code(codigo)
        if total is None:
            raise ValueError("Produto não encontrado")
        return total
