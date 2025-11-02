from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from accounting.core.dependencies import get_db
from accounting.schemas.entry import EntryCreate, EntryRead
from accounting.services.entry_service import EntryService, EntryValidationError

router = APIRouter(tags=["Entries"])


@router.post("/", response_model=EntryRead, status_code=status.HTTP_201_CREATED, summary="Создать бухгалтерскую проводку")
async def create_entry(payload: EntryCreate, session: AsyncSession = Depends(get_db)) -> EntryRead:
    """Создать бухгалтерскую проводку с валидацией двойной записи."""

    service = EntryService(session)
    try:
        entry = await service.create_entry(payload)
    except EntryValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return EntryRead.model_validate(entry)
