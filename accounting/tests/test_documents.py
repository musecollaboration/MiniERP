from __future__ import annotations

import io
from pathlib import Path

import pytest
from httpx import AsyncClient

from accounting.core.database import AsyncSessionFactory
from accounting.models.document import Document


@pytest.mark.anyio
async def test_document_upload_triggers_task(client: AsyncClient, monkeypatch) -> None:
    triggered: dict[str, int] = {}

    def fake_delay(document_id: int) -> None:
        triggered["document_id"] = document_id

    monkeypatch.setattr("accounting.tasks.ocr.parse_document.delay", fake_delay)

    file_content = b"\x89PNG\r\n\x1a\n" + b"0" * 10
    response = await client.post(
        "/documents/upload",
        files={"file": ("test.png", io.BytesIO(file_content), "image/png")},
    )

    assert response.status_code == 201
    data = response.json()
    assert triggered["document_id"] == data["id"]

    async with AsyncSessionFactory() as session:
        document = await session.get(Document, data["id"])
    assert document is not None
    assert Path(document.file_path).exists()
    assert document.status.value == "pending"
