from fastapi import APIRouter, Request

from app.core.controller.ResourceController import ResourceController
from app.core.http.dependencies import SessionDep
from app.core.views.SuccessView import SuccessView
from app.core.views.ErrorView import ErrorView
from app.core.views.TableView import TableView

subrouter = APIRouter(
    prefix="/resource",
    tags=["resource"]
)

@subrouter.get("/all")
async def get_all_resource(session: SessionDep, request: Request):
    try:
        qry_params = dict(request.query_params)
        tbl = await ResourceController(session).get_all(qry_params)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, message="Recursos carregados com sucesso").to_response()

@subrouter.get("/{id}")
async def get_resource_by_id(session: SessionDep, id: str):
    try:
        res = await ResourceController(session).get_by_id(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Recurso carregado com sucesso", data=res).to_response()
