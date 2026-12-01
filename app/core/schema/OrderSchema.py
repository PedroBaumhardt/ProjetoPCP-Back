import datetime

from pydantic import BaseModel, field_validator, model_validator

from app.core.schema.PrioritySchema import PrioritySchema


class OrderSchema(BaseModel):
    # Campos do proprio pedido
    code: str | None = None        # numero do pedido, gerado pelo banco se vazio
    customer: str                  # cliente_id
    product: str                   # produto_codigo (compartilhado com a ordem de producao)
    priority: int                  # compartilhado com a ordem de producao
    quantity: int                  # quantidade -> quantidade_planejada da ordem de producao
    order_date: datetime.date      # data_pedido
    delivery_date: datetime.date   # data_entrega

    # Campos exclusivos da ordem de producao criada junto, que nao derivam do pedido
    production_order_code: str | None = None   # gerado pelo banco se vazio
    observation: str | None = None

    def priority_str(self) -> str:
        return PrioritySchema.number_to_priority(self.priority)

    @field_validator("priority")
    @classmethod
    def _validate_priority(cls, priority: int) -> int:
        if priority < 0 or priority > 2:
            raise ValueError("A prioridade deve estar entre 0 e 2")
        return priority

    @model_validator(mode="after")
    def _validate_dates(self):
        if self.delivery_date < self.order_date:
            raise ValueError("A data de entrega não pode ser anterior à data do pedido")
        return self
