from fastapi import APIRouter, Request

from app.core.controller.ProductStructureController import ProductStructureController
from app.core.http.dependencies import SessionDep
from app.core.views.SuccessView import SuccessView
from app.core.views.ErrorView import ErrorView
from app.core.views.TableView import TableView

subrouter = APIRouter(
    prefix="/product-structure",
    tags=["product-structure"]
)

@subrouter.get("/all")
async def get_all_product_structure(session: SessionDep, request: Request):
    try:
        qry_params = dict(request.query_params)
        tbl = await ProductStructureController(session).get_all(qry_params)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, message="Estruturas de produtos carregadas com sucesso").to_response()

@subrouter.get("/{id}")
async def get_product_structure_by_id(session: SessionDep, id: str):
    try:
        ps = await ProductStructureController(session).get_by_id(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Estrutura de produto carregada com sucesso", data=ps).to_response()
