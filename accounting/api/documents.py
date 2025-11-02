from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from accounting.core.config import Settings
from accounting.core.dependencies import get_app_settings, get_db
from accounting.models.document import Document, DocumentStatus
from accounting.schemas.document import DocumentUploadResponse
from accounting.tasks.ocr import parse_document

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["Documents"])

_ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
}


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(..., description="PDF или изображение документа"),
    session: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> DocumentUploadResponse:
    if file.content_type not in _ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Неподдерживаемый тип файла")

    media_root = settings.media_root
    media_root.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename or "").suffix or _suffix_from_content_type(file.content_type)
    filename = f"{uuid.uuid4().hex}{extension}"
    destination = media_root / filename

    contents = await file.read()
    destination.write_bytes(contents)

    document = Document(file_path=str(destination), file_type=file.content_type or extension, status=DocumentStatus.PENDING)

    async with session.begin():
        session.add(document)

    await session.refresh(document)
    parse_document.delay(document.id)

    logger.info("Document uploaded", document_id=document.id, file_name=file.filename)
    return DocumentUploadResponse.model_validate(document)


def _suffix_from_content_type(content_type: str | None) -> str:
    if content_type == "application/pdf":
        return ".pdf"
    if content_type == "image/png":
        return ".png"
    if content_type == "image/jpeg":
        return ".jpg"
    return ""
