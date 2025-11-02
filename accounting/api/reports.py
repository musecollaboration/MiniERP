from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from accounting.core.dependencies import get_db
from accounting.schemas.report import BalanceReportResponse, TurnoverReportResponse
from accounting.services.report_service import ReportService

router = APIRouter(tags=["Reports"])


@router.get("/balance", response_model=BalanceReportResponse, summary="Балансовый отчёт")
async def balance_report(
    date_from: date = Query(..., description="Начало периода", example="2024-01-01"),
    date_to: date = Query(..., description="Конец периода", example="2024-01-31"),
    session: AsyncSession = Depends(get_db),
) -> BalanceReportResponse:
    service = ReportService(session)
    return await service.balance(date_from, date_to)


@router.get("/turnover", response_model=TurnoverReportResponse, summary="Оборотно-сальдовая ведомость")
async def turnover_report(
    date_from: date = Query(..., description="Начало периода", example="2024-01-01"),
    date_to: date = Query(..., description="Конец периода", example="2024-01-31"),
    session: AsyncSession = Depends(get_db),
) -> TurnoverReportResponse:
    service = ReportService(session)
    return await service.turnover(date_from, date_to)
