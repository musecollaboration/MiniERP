from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from accounting.models.document import DocumentStatus


class DocumentRead(BaseModel):
    id: int
    file_path: str
    file_type: str
    uploaded_at: datetime
    status: DocumentStatus

    model_config = ConfigDict(from_attributes=True)


class DocumentUploadResponse(BaseModel):
    id: int
    status: DocumentStatus

    model_config = ConfigDict(from_attributes=True)
