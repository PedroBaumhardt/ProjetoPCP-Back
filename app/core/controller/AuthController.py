from sqlalchemy.ext.asyncio import AsyncSession

from app.core.controller.BaseController import BaseController
from app.core.service.AuthService import AuthService


class AuthController(BaseController[AuthService]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AuthService(session))

    async def login(self, email: str, password: str) -> dict:
        tkn = await self.service.login(email, password)
        return {"token": tkn}

    async def register(self, email: str, password: str) -> dict:
        tkn = await self.service.register(email, password)
        return {"token": tkn}