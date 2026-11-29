from fastapi import APIRouter, Request

from app.core.controller.OrderController import OrderController
from app.core.http.dependencies import SessionDep
from app.core.schema.PrioritySchema import PrioritySchema
from app.core.schema.OrderSchema import OrderSchema
from app.core.views.SuccessView import SuccessView
from app.core.views.ErrorView import ErrorView
from app.core.views.TableView import TableView
from app.core.views.headers.order import ORDER_HEADER

subrouter = APIRouter(
    prefix="/order",
    tags=["order"]
)

@subrouter.get("/all")
async def get_all_order(session: SessionDep, request: Request):
    try:
        qry_params = dict(request.query_params)
        tbl = await OrderController(session).get_all(qry_params)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, header=ORDER_HEADER, message="Pedidos carregados com sucesso").to_response()

@subrouter.get("/{id}")
async def get_order_by_id(session: SessionDep, id: str):
    try:
        ord = await OrderController(session).get_by_id(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Pedido carregado com sucesso", data=ord).to_response()

# POST

@subrouter.post("/")
async def create_order(session: SessionDep, body: OrderSchema):
    try:
        await OrderController(session).create(body)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Pedido criado com sucesso").to_response()

# PUT

@subrouter.put("/{id}/priority")
async def update_order_priority(session: SessionDep, id: str, body: PrioritySchema):
    priority = body.to_priority()
    try:
        await OrderController(session).update_priority(id, priority)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Prioridade do pedido atualizada com sucesso").to_response()