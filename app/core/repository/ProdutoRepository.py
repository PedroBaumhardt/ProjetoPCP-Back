from typing import Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model.ProdutoModel import ProdutoModel
from app.core.model.RoteiroModel import RoteiroModel
from app.core.model.PassoRoteiroModel import PassoRoteiroModel
from app.core.repository.BaseRepository import BaseRepository


class ProdutoRepository(BaseRepository[ProdutoModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ProdutoModel)

    # Filtros da tabela de produtos, cada param tem o nome da coluna; params vazios ou desconhecidos sao ignorados
    async def get_all(self, params: dict | None = None) -> Sequence[ProdutoModel]:
        params = {k: v for k, v in (params or {}).items() if v}
        stmt = select(ProdutoModel)

        if "codigo" in params:
            stmt = stmt.where(ProdutoModel.codigo.icontains(params["codigo"], autoescape=True))
        if "descricao" in params:
            stmt = stmt.where(ProdutoModel.descricao.icontains(params["descricao"], autoescape=True))

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_lote_minimo_by_code(self, codigo: str) -> int | None:
        qry = select(ProdutoModel.lote_minimo).where(ProdutoModel.codigo == codigo)
        result = await self.session.execute(qry)
        return result.scalar_one_or_none()

    async def get_production_time_by_code(self, codigo: str) -> float | None:
        qry = (
            select(func.coalesce(func.sum(PassoRoteiroModel.tempo_unitario_min), 0.0))
            .select_from(ProdutoModel)
            .outerjoin(RoteiroModel, RoteiroModel.produto_id == ProdutoModel.id)
            .outerjoin(PassoRoteiroModel, PassoRoteiroModel.roteiro_id == RoteiroModel.id)
            .where(ProdutoModel.codigo == codigo)
            .group_by(ProdutoModel.id)
        )
        result = await self.session.execute(qry)
        return result.scalar_one_or_none()
