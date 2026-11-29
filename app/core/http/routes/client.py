from fastapi import APIRouter, Request

from app.core.controller.ClientController import ClientController
from app.core.http.dependencies import SessionDep
from app.core.views.SuccessView import SuccessView
from app.core.views.ErrorView import ErrorView
from app.core.views.TableView import TableView
from app.core.views.headers.client import CLIENT_HEADER

subrouter = APIRouter(
    prefix="/client",
    tags=["client"]
)

@subrouter.get("/all")
async def get_all_client(session: SessionDep, request: Request):
    try:
        qry_params = dict(request.query_params)
        tbl = await ClientController(session).get_all(qry_params)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, header=CLIENT_HEADER, message="Clientes carregados com sucesso").to_response()

@subrouter.get("/{id}")
async def get_client_by_id(session: SessionDep, id: str):
    try:
        cli = await ClientController(session).get_by_id(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Cliente carregado com sucesso", data=cli).to_response()
