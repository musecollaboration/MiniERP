from __future__ import annotations

from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from accounting.models.account import Account, AccountType


async def _bootstrap_data(session: AsyncSession) -> None:
    session.add_all(
        [
            Account(code="101", name="Касса", type=AccountType.ASSET, is_active=True),
            Account(code="600", name="Расходы", type=AccountType.EXPENSE, is_active=True),
        ]
    )
    await session.commit()


@pytest.mark.anyio
async def test_balance_report(client: AsyncClient, db_session: AsyncSession) -> None:
    await _bootstrap_data(db_session)

    payload = {
        "date": date.today().isoformat(),
        "description": "Оплата поставщику",
        "lines": [
            {"account_id": 1, "debit": "0", "credit": "200.00"},
            {"account_id": 2, "debit": "200.00", "credit": "0"},
        ],
    }

    response = await client.post("/entries/", json=payload)
    assert response.status_code == 201

    report = await client.get(
        "/reports/balance/",
        params={
            "date_from": date.today().replace(day=1).isoformat(),
            "date_to": date.today().isoformat(),
        },
        follow_redirects=True,
    )
    assert report.status_code == 200
    data = report.json()
    assert data["total_debit"] == "200.00"
    assert data["total_credit"] == "200.00"
    assert len(data["items"]) == 2


@pytest.mark.anyio
async def test_turnover_report(client: AsyncClient, db_session: AsyncSession) -> None:
    await _bootstrap_data(db_session)

    # First entry creates opening balance (before period)
    opening_date = (date.today().replace(day=1) - timedelta(days=1)).isoformat()
    payload_opening = {
        "date": opening_date,
        "description": "Поступление аванса",
        "lines": [
            {"account_id": 1, "debit": "500.00", "credit": "0"},
            {"account_id": 2, "debit": "0", "credit": "500.00"},
        ],
    }
    response_opening = await client.post("/entries/", json=payload_opening)
    assert response_opening.status_code == 201

    # In-period entry
    payload_period = {
        "date": date.today().isoformat(),
        "description": "Закрытие аванса",
        "lines": [
            {"account_id": 1, "debit": "0", "credit": "300.00"},
            {"account_id": 2, "debit": "300.00", "credit": "0"},
        ],
    }
    response_period = await client.post("/entries/", json=payload_period)
    assert response_period.status_code == 201

    report = await client.get(
        "/reports/turnover/",
        params={
            "date_from": date.today().replace(day=1).isoformat(),
            "date_to": date.today().isoformat(),
        },
        follow_redirects=True,
    )
    assert report.status_code == 200
    data = report.json()
    assert data["total_turnover_debit"] == "300.00"
    assert data["total_turnover_credit"] == "300.00"
    assert any(item["opening_debit"] == "500.00" for item in data["items"])
