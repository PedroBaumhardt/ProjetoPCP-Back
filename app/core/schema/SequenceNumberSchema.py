from pydantic import BaseModel, field_validator


class SequenceNumberSchema(BaseModel):
    sequence_number: int

    @field_validator("sequence_number")
    @classmethod
    def validate_sequence_number(cls, value):
        if value < 0:
            raise ValueError("O número de sequência deve ser um inteiro positivo")
        return value