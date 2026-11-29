from fastapi import APIRouter, Request

from app.core.controller.ProductController import ProductController
from app.core.http.dependencies import SessionDep
from app.core.views.SuccessView import SuccessView
from app.core.views.ErrorView import ErrorView
from app.core.views.TableView import TableView
from app.core.views.headers.product import PRODUCT_HEADER, PRODUCT_STRUCTURE_HEADER

subrouter = APIRouter(
    prefix="/product",
    tags=["product"]
)

@subrouter.get("/all")
async def get_all_product(session: SessionDep, request: Request):
    try:
        qry_params = dict(request.query_params)
        tbl = await ProductController(session).get_all(qry_params)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, header=PRODUCT_HEADER, message="Produtos carregados com sucesso").to_response()

@subrouter.get("/{id}")
async def get_product_by_id(session: SessionDep, id: str):
    try:
        prod = await ProductController(session).get_by_id(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Produto carregado com sucesso", data=prod).to_response()

@subrouter.get("/{id}/structure")
async def get_product_structure(session: SessionDep, id: str):
    try:
        tbl = await ProductController(session).get_structure(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, header=PRODUCT_STRUCTURE_HEADER, message="Estrutura do produto carregada com sucesso").to_response()
