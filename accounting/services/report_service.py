from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from accounting.models.account import Account
from accounting.models.entry import Entry, EntryLine
from accounting.schemas.report import (
    BalanceReportItem,
    BalanceReportResponse,
    TurnoverReportItem,
    TurnoverReportResponse,
)


class ReportService:
    """Generate accounting reports."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def balance(self, date_from: date, date_to: date) -> BalanceReportResponse:
        aggregates = await self._fetch_aggregates(date_from, date_to)
        items: list[BalanceReportItem] = []
        total_debit = Decimal("0")
        total_credit = Decimal("0")

        for row in aggregates:
            opening_balance = Decimal(row.opening_balance or 0)
            debit = Decimal(row.period_debit or 0)
            credit = Decimal(row.period_credit or 0)
            closing_balance = opening_balance + debit - credit

            items.append(
                BalanceReportItem(
                    account_id=row.account_id,
                    account_code=row.account_code,
                    account_name=row.account_name,
                    opening_balance=opening_balance,
                    debit=debit,
                    credit=credit,
                    closing_balance=closing_balance,
                )
            )
            total_debit += debit
            total_credit += credit

        return BalanceReportResponse(
            date_from=date_from,
            date_to=date_to,
            items=items,
            total_debit=total_debit,
            total_credit=total_credit,
        )

    async def turnover(self, date_from: date, date_to: date) -> TurnoverReportResponse:
        aggregates = await self._fetch_aggregates(date_from, date_to)
        items: list[TurnoverReportItem] = []
        total_turnover_debit = Decimal("0")
        total_turnover_credit = Decimal("0")

        for row in aggregates:
            opening_debit = Decimal(row.opening_debit or 0)
            opening_credit = Decimal(row.opening_credit or 0)
            turnover_debit = Decimal(row.period_debit or 0)
            turnover_credit = Decimal(row.period_credit or 0)
            closing_debit = opening_debit + turnover_debit
            closing_credit = opening_credit + turnover_credit

            items.append(
                TurnoverReportItem(
                    account_id=row.account_id,
                    account_code=row.account_code,
                    account_name=row.account_name,
                    opening_debit=opening_debit,
                    opening_credit=opening_credit,
                    turnover_debit=turnover_debit,
                    turnover_credit=turnover_credit,
                    closing_debit=closing_debit,
                    closing_credit=closing_credit,
                )
            )
            total_turnover_debit += turnover_debit
            total_turnover_credit += turnover_credit

        return TurnoverReportResponse(
            date_from=date_from,
            date_to=date_to,
            items=items,
            total_turnover_debit=total_turnover_debit,
            total_turnover_credit=total_turnover_credit,
        )

    async def _fetch_aggregates(self, date_from: date, date_to: date):
        # Используем and_/or_ для совместимости с NULL values в outer join
        before_period = (Entry.date < date_from) & (Entry.date != None)  # noqa: E711
        within_period = (Entry.date >= date_from) & (Entry.date <= date_to)

        query = (
            select(
                Account.id.label("account_id"),
                Account.code.label("account_code"),
                Account.name.label("account_name"),
                func.coalesce(
                    func.sum(case((before_period, EntryLine.debit - EntryLine.credit), else_=0)),
                    0,
                ).label("opening_balance"),
                func.coalesce(
                    func.sum(case((before_period, EntryLine.debit), else_=0)),
                    0,
                ).label("opening_debit"),
                func.coalesce(
                    func.sum(case((before_period, EntryLine.credit), else_=0)),
                    0,
                ).label("opening_credit"),
                func.coalesce(
                    func.sum(case((within_period, EntryLine.debit), else_=0)),
                    0,
                ).label("period_debit"),
                func.coalesce(
                    func.sum(case((within_period, EntryLine.credit), else_=0)),
                    0,
                ).label("period_credit"),
            )
            .select_from(Account)
            .join(EntryLine, EntryLine.account_id == Account.id, isouter=True)
            .join(Entry, Entry.id == EntryLine.entry_id, isouter=True)
            .group_by(Account.id, Account.code, Account.name)
            .order_by(Account.code)
        )

        result = await self.session.execute(query)
        return result.all()
