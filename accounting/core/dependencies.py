from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from accounting.core.config import Settings, get_settings
from accounting.core.database import get_db as _get_db


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a database session for FastAPI dependencies."""

    async for session in _get_db():
        yield session


def get_app_settings() -> Settings:
    """Return application settings for dependency injection."""

    return get_settings()


async def get_current_user() -> dict[str, Any]:
    """Temporary authenticated user stub.

    Replace with real authentication for production deployments.
    """

    return {"id": "system", "role": "system"}
