from fastapi import APIRouter, Request

from app.core.controller.ProductionOrderController import ProductionOrderController
from app.core.http.dependencies import SessionDep
from app.core.schema.SequenceNumberSchema import SequenceNumberSchema
from app.core.schema.PrioritySchema import PrioritySchema
from app.core.schema.ProductionOrderSchema import ProductionOrderSchema
from app.core.views.SuccessView import SuccessView
from app.core.views.ErrorView import ErrorView
from app.core.views.TableView import TableView
from app.core.views.headers.production_order import PRODUCTION_ORDER_HEADER

subrouter = APIRouter(
    prefix="/production-order",
    tags=["production-order"]
)

# GET ========================================================================================

@subrouter.get("/all")
async def get_all_production_order(session: SessionDep, request: Request):
    try:
        qry_params = dict(request.query_params)
        tbl = await ProductionOrderController(session).get_all(qry_params)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return TableView(data=tbl, header=PRODUCTION_ORDER_HEADER, message="Ordens de producao carregadas com sucesso").to_response()

@subrouter.get("/{id}")
async def get_production_order_by_id(session: SessionDep, id: str):
    try:
        po = await ProductionOrderController(session).get_by_id(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Ordem de producao carregada com sucesso", data=po).to_response()


# POST =======================================================================================

@subrouter.post("/")
async def create_production_order(session: SessionDep, body: ProductionOrderSchema):
    try:
        await ProductionOrderController(session).create(body)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Ordem de producao criada com sucesso").to_response()


# UPDATE =====================================================================================

@subrouter.put("/{id}/priority")
async def update_production_order_priority(session: SessionDep, id: str, body: PrioritySchema):
    priority = body.to_priority()
    try:
        await ProductionOrderController(session).update_priority(id, priority)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Prioridade da ordem de producao atualizada com sucesso").to_response()

@subrouter.put("/{id}/sequence-number")
async def update_production_order_sequence_number(session: SessionDep, id: str, body: SequenceNumberSchema):
    try:
        await ProductionOrderController(session).update_sequence_number(id, body.sequence_number)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Numero de sequencia da ordem de producao atualizado com sucesso").to_response()

@subrouter.put("/{id}/start")
async def start_production_order(session: SessionDep, id: str):
    try:
        await ProductionOrderController(session).start(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Ordem de producao iniciada com sucesso").to_response()

@subrouter.put("/{id}/cancel")
async def cancel_production_order(session: SessionDep, id: str):
    try:
        await ProductionOrderController(session).cancel(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Ordem de producao cancelada com sucesso").to_response()

@subrouter.put("/{id}/produce")
async def produce_production_order(session: SessionDep, id: str):
    try:
        await ProductionOrderController(session).produce(id)
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e)).to_response()
    return SuccessView(message="Producao registrada com sucesso").to_response()