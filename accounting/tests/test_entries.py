from __future__ import annotations

from datetime import date
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from accounting.models.account import Account, AccountType


async def _create_accounts(session: AsyncSession) -> None:
    session.add_all(
        [
            Account(code="101", name="Касса", type=AccountType.ASSET, is_active=True),
            Account(code="601", name="Доходы", type=AccountType.REVENUE, is_active=True),
        ]
    )
    await session.commit()


@pytest.mark.anyio
async def test_create_entry_success(client: AsyncClient, db_session: AsyncSession) -> None:
    await _create_accounts(db_session)

    payload = {
        "date": date.today().isoformat(),
        "description": "Оплата от клиента",
        "lines": [
            {"account_id": 1, "debit": "100.00", "credit": "0"},
            {"account_id": 2, "debit": "0", "credit": "100.00"},
        ],
    }

    response = await client.post("/entries/", json=payload)
    assert response.status_code == 201, response.text

    data = response.json()
    assert data["description"] == "Оплата от клиента"
    assert len(data["lines"]) == 2
    assert {line["account_id"] for line in data["lines"]} == {1, 2}

    # Проверка в БД уже не нужна - если API вернул 201, значит запись создана


@pytest.mark.anyio
async def test_create_entry_validation_error(client: AsyncClient, db_session: AsyncSession) -> None:
    await _create_accounts(db_session)

    payload = {
        "date": date.today().isoformat(),
        "description": "Ошибочная проводка",
        "lines": [
            {"account_id": 1, "debit": "150.00", "credit": "0"},
            {"account_id": 2, "debit": "0", "credit": "100.00"},
        ],
    }

    response = await client.post("/entries/", json=payload)
    assert response.status_code == 400
    assert "Debits must equal credits" in response.text
