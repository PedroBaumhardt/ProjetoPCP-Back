from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.model.MaterialModel import MaterialModel
from app.core.repository.BaseRepository import BaseRepository


class MaterialRepository(BaseRepository[MaterialModel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, MaterialModel)

    # Filtros da tabela de materiais, cada param tem o nome da coluna; params vazios ou desconhecidos sao ignorados
    async def get_all(self, params: dict | None = None) -> Sequence[MaterialModel]:
        params = {k: v for k, v in (params or {}).items() if v}
        stmt = select(MaterialModel)

        if "codigo" in params:
            stmt = stmt.where(MaterialModel.codigo.icontains(params["codigo"], autoescape=True))
        if "descricao" in params:
            stmt = stmt.where(MaterialModel.descricao.icontains(params["descricao"], autoescape=True))
        # Varios valores vem separados por virgula (tipo=materia_prima,componente)
        if "tipo" in params:
            stmt = stmt.where(MaterialModel.tipo.in_(params["tipo"].split(",")))

        if "order_by" in params:
            stmt = self._order_by(stmt, params["order_by"])

        result = await self.session.execute(stmt)
        return result.scalars().all()

    # order_by=coluna (crescente) ou -coluna (decrescente); coluna que nao existe e ignorada
    def _order_by(self, stmt, order_by: str):
        desc = order_by.startswith("-")
        nome = order_by.removeprefix("-")
        if nome not in MaterialModel.__table__.columns:
            return stmt

        coluna = getattr(MaterialModel, nome)
        ordem = coluna.desc() if desc else coluna.asc()
        # Valores vazios (ex.: sem prazo de reposicao) ficam no fim; codigo desempata
        return stmt.order_by(ordem.nulls_last(), MaterialModel.codigo)
