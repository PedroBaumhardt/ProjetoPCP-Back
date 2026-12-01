from pydantic import BaseModel, field_validator

from app.core.schema.PrioritySchema import PrioritySchema


class ProductionOrderSchema(BaseModel):
    code: str | None = None   # gerado pelo banco se vazio
    product: str              # produto_codigo
    priority: int
    quantity: int
    observation: str | None = None

    def priority_str(self) -> str:
        return PrioritySchema.number_to_priority(self.priority)

    @field_validator("priority")
    @classmethod
    def _validate_priority(cls, priority: int) -> int:
        if priority < 0 or priority > 2:
            raise ValueError("A prioridade deve estar entre 0 e 2")
        return priority