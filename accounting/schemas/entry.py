from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EntryLineBase(BaseModel):
    account_id: int
    debit: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)
    credit: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)

    model_config = ConfigDict(from_attributes=True)


class EntryLineCreate(EntryLineBase):
    pass


class EntryLineRead(EntryLineBase):
    id: int


class EntryBase(BaseModel):
    date: date
    description: str = Field(..., min_length=1, max_length=512)
    document_id: int | None = None
    lines: list[EntryLineCreate]

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def validate_lines(self) -> "EntryBase":
        if not self.lines:
            raise ValueError("Entry must contain at least one line")
        return self


class EntryCreate(EntryBase):
    pass


class EntryRead(BaseModel):
    id: int
    date: date
    description: str
    document_id: int | None
    created_at: datetime
    lines: list[EntryLineRead]

    model_config = ConfigDict(from_attributes=True)


class EntrySummary(BaseModel):
    total_debit: Decimal
    total_credit: Decimal

    model_config = ConfigDict(from_attributes=True)
