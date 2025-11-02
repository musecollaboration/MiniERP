from __future__ import annotations

import asyncio
from datetime import date
from decimal import Decimal
from pathlib import Path

from celery import shared_task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from accounting.core.config import get_settings
from accounting.core.database import AsyncSessionFactory
from accounting.models.account import Account, AccountType
from accounting.models.document import Document, DocumentStatus
from accounting.schemas.entry import EntryCreate, EntryLineCreate
from accounting.services.entry_service import EntryService, EntryValidationError
from accounting.utils.ocr import extract_amount, extract_counterparty, extract_text

logger = structlog.get_logger(__name__)


@shared_task(name="accounting.tasks.parse_document")
def parse_document(document_id: int) -> None:
    """Celery task entry point for OCR parsing."""

    asyncio.run(_parse_document(document_id))


async def _parse_document(document_id: int) -> None:
    settings = get_settings()
    ocr_tmp = settings.ocr_tmp_dir
    ocr_tmp.mkdir(parents=True, exist_ok=True)

    async with AsyncSessionFactory() as session:
        document = await session.get(Document, document_id)
        if not document:
            logger.warning("Document not found", document_id=document_id)
            return

        media_path = Path(document.file_path)
        if not media_path.is_absolute():
            media_path = settings.media_root / media_path

        try:
            text = extract_text(media_path, ocr_tmp)
            amount = extract_amount(text)
            counterparty = extract_counterparty(text) or "Неизвестный контрагент"

            if amount is None:
                await _mark_failed(session, document, reason="amount_not_found")
                return

            debit_account = await _first_active_account(session, AccountType.ASSET)
            credit_account = await _first_active_account(session, AccountType.LIABILITY)

            if not debit_account or not credit_account:
                await _mark_failed(session, document, reason="accounts_missing")
                return

            entry_payload = EntryCreate(
                date=date.today(),
                description=f"OCR импорт — {counterparty}",
                document_id=document.id,
                lines=[
                    EntryLineCreate(account_id=debit_account.id, debit=amount, credit=Decimal("0")),
                    EntryLineCreate(account_id=credit_account.id, debit=Decimal("0"), credit=amount),
                ],
            )

            service = EntryService(session)
            try:
                await service.create_entry(entry_payload)
            except EntryValidationError as exc:  # pragma: no cover - defensive branch
                await _mark_failed(session, document, reason=str(exc))
                logger.warning("Entry validation failed", document_id=document.id, error=str(exc))
                return

            document.status = DocumentStatus.PROCESSED
            await session.commit()
            logger.info("Document processed", document_id=document.id, amount=str(amount))
        except Exception as exc:  # pragma: no cover - logged and re-raised for visibility
            await _mark_failed(session, document, reason=str(exc))
            logger.exception("OCR parsing failed", document_id=document.id)
            raise


async def _mark_failed(session: AsyncSession, document: Document, reason: str) -> None:
    document.status = DocumentStatus.FAILED
    await session.commit()
    logger.error("Document parsing failed", document_id=document.id, reason=reason)


async def _first_active_account(session: AsyncSession, account_type: AccountType) -> Account | None:
    result = await session.execute(
        select(Account)
        .where(Account.type == account_type, Account.is_active.is_(True))
        .order_by(Account.code)
        .limit(1)
    )
    return result.scalars().first()
