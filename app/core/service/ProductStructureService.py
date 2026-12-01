import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model import EstruturaProdutoModel
from app.core.repository import EstruturaProdutoRepository
from app.core.service import BaseService


class ProductStructureService(BaseService[EstruturaProdutoModel]):
    repository: EstruturaProdutoRepository

    def __init__(self, session: AsyncSession):
        super().__init__(EstruturaProdutoRepository(session))

    async def get_all(self, params: dict | None = None) -> list[dict]:
        data = await self.repository.get_all(params)
        dict_data = []
        for item in data:
            dict_data.append(item.to_dict())
        return dict_data

    async def get_by_id(self, id: str) -> dict:
        data = await self.repository.get_by_id(uuid.UUID(id))
        if not data:
            raise ValueError("Estrutura do produto não encontrada")
        return data.to_dict()

    # Componentes da estrutura do produto, um por linha; produto sem estrutura retorna lista vazia
    async def get_components_by_product_id(self, product_id: str) -> list[dict]:
        mdl = await self.repository.get_by_product_id(product_id)
        if mdl is None:
            return []

        components = sorted(mdl.componentes, key=lambda c: c.material_codigo)
        return [
            {
                "id": c.id,
                "material_codigo": c.material_codigo,
                "material_descricao": c.material_rel.descricao,
                "unidade_medida": c.material_rel.unidade_medida,
                "quantidade": c.quantidade,
                "perda_percentual": c.perda_percentual,
            }
            for c in components
        ]

    async def get_material_quantities_with_product_code(self, product_code: str) -> dict[str, float]:
        # Retorna {material_codigo: quantidade por unidade do produto, já com a perda}
        # Soma caso o material apareça mais de uma vez na estrutura
        mdl = await self.repository.get_by_product_code(product_code)
        if mdl is None:
            raise ValueError("Estrutura do produto não encontrada")

        quantities: dict[str, float] = {}
        for item in mdl.componentes:
            loss = (item.perda_percentual or 0) / 100
            qty = item.quantidade * (1 + loss)
            quantities[item.material_codigo] = quantities.get(item.material_codigo, 0) + qty
        return quantities
