from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from accounting.models.account import Account
from accounting.models.entry import Entry, EntryLine
from accounting.schemas.entry import EntryCreate


class EntryValidationError(ValueError):
    pass


class EntryService:
    """Business logic for ledger entries."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_entry(self, payload: EntryCreate) -> Entry:
        accounts = await self._load_accounts(line.account_id for line in payload.lines)
        self._ensure_accounts_active(accounts, payload)
        self._validate_balances(payload.lines)
        entry = Entry(
            date=payload.date,
            description=payload.description,
            document_id=payload.document_id,
        )
        entry.lines = [
            EntryLine(
                account_id=line.account_id,
                debit=line.debit,
                credit=line.credit,
            )
            for line in payload.lines
        ]

        self.session.add(entry)
        await self.session.flush()
        await self.session.commit()  # Ensure data is visible to subsequent requests
        await self.session.refresh(entry, attribute_names=["lines"])
        return entry

    async def _load_accounts(self, account_ids: Iterable[int]) -> dict[int, Account]:
        ids = list(set(account_ids))
        if not ids:
            raise EntryValidationError("Entry must reference at least one account")

        result = await self.session.execute(select(Account).where(Account.id.in_(ids)))
        accounts = {account.id: account for account in result.scalars().all()}
        missing = set(ids) - set(accounts.keys())
        if missing:
            raise EntryValidationError(f"Accounts not found: {sorted(missing)}")
        return accounts

    def _ensure_accounts_active(self, accounts: dict[int, Account], payload: EntryCreate) -> None:
        inactive = [line.account_id for line in payload.lines if not accounts[line.account_id].is_active]
        if inactive:
            raise EntryValidationError(f"Inactive accounts: {sorted(set(inactive))}")

    def _validate_balances(self, lines: Iterable) -> None:
        total_debit = sum((line.debit for line in lines), start=Decimal("0"))
        total_credit = sum((line.credit for line in lines), start=Decimal("0"))

        if total_debit <= 0 or total_credit <= 0:
            raise EntryValidationError("Entry amounts must be greater than zero")

        if total_debit != total_credit:
            raise EntryValidationError("Debits must equal credits")
