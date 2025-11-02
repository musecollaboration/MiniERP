from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class BalanceReportItem(BaseModel):
    account_id: int
    account_code: str
    account_name: str
    opening_balance: Decimal
    debit: Decimal
    credit: Decimal
    closing_balance: Decimal

    model_config = ConfigDict(from_attributes=True)


class BalanceReportResponse(BaseModel):
    date_from: date
    date_to: date
    items: list[BalanceReportItem]
    total_debit: Decimal
    total_credit: Decimal

    model_config = ConfigDict(from_attributes=True)


class TurnoverReportItem(BaseModel):
    account_id: int
    account_code: str
    account_name: str
    opening_debit: Decimal
    opening_credit: Decimal
    turnover_debit: Decimal
    turnover_credit: Decimal
    closing_debit: Decimal
    closing_credit: Decimal

    model_config = ConfigDict(from_attributes=True)


class TurnoverReportResponse(BaseModel):
    date_from: date
    date_to: date
    items: list[TurnoverReportItem]
    total_turnover_debit: Decimal
    total_turnover_credit: Decimal

    model_config = ConfigDict(from_attributes=True)
