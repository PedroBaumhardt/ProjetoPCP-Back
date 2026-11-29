from typing import Awaitable, Callable

from fastapi import APIRouter, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.http.dependencies import SessionDep
from app.core.views.ErrorView import ErrorView
from app.core.views.BaseView import BaseView
from app.core.views.SuccessView import SuccessView
from app.core.controller.AuthController import AuthController
from app.core.schema.AuthSchema import AuthSchema

subrouter = APIRouter(
    prefix="/auth",
    tags=["auth"],
)

async def _run(session: AsyncSession, action: Callable, success_message: str = "", **kwargs) -> BaseView:
    try:
        response = await action(**kwargs)
    except ValueError as e:
        await session.rollback()
        return ErrorView(message=str(e))
    except Exception as e:
        await session.rollback()
        return ErrorView(message=str(e))

    return SuccessView(message=success_message, **response)

@subrouter.post("/login")
async def login(session: SessionDep, body: AuthSchema):
    view = await _run(
        session=session,
        action=AuthController(session).login,
        email=body.email,
        password=body.password,
        success_message="Login bem sucedido"
    )
    return view.to_response()

@subrouter.post("/signin")
async def signin(session: SessionDep, body: AuthSchema):
    view = await _run(
        session=session,
        action=AuthController(session).register,
        email=body.email,
        password=body.password,
        success_message="Cadastro bem sucedido"
    )
    return view.to_response()