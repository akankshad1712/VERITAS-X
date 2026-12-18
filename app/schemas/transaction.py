from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TransactionCreate(BaseModel):
    external_id: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0, le=100_000_000)
    currency: str = Field(min_length=3, max_length=3)
    merchant_id: str = Field(min_length=1, max_length=120)
    customer_id: str = Field(min_length=1, max_length=120)
    country: str = Field(min_length=2, max_length=2)
    channel: str = Field(min_length=2, max_length=30)
    occurred_at: datetime

    @field_validator("currency", "country", "channel")
    @classmethod
    def uppercase_codes(cls, value: str) -> str:
        return value.upper()


class TransactionRead(TransactionCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class CaseUpdate(BaseModel):
    status: str
    owner: str | None = None
    resolution_note: str | None = None
