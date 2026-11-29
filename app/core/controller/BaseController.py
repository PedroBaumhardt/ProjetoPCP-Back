from typing import TypeVar, Generic

ServiceType = TypeVar("ServiceType")


class BaseController(Generic[ServiceType]):
    def __init__(self, service: ServiceType) -> None:
        self.service = service
