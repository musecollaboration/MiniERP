from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, async_sessionmaker

from accounting.core.config import get_settings
from accounting.core.database import Base
from accounting.core.dependencies import get_app_settings, get_db
from accounting.main import create_app


@pytest.fixture(scope="function")
async def engine_for_tests() -> AsyncGenerator[AsyncEngine, None]:
    """Создать отдельный engine для каждого теста."""
    settings = get_settings()
    engine = create_async_engine(settings.database_url, echo=False, pool_pre_ping=True)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(engine_for_tests: AsyncEngine) -> AsyncGenerator:
    """Предоставить сессию для прямого доступа к БД в тестах."""
    test_sessionmaker = async_sessionmaker(engine_for_tests, expire_on_commit=False)
    async with test_sessionmaker() as session:
        yield session


@pytest.fixture(autouse=True)
async def setup_database(engine_for_tests: AsyncEngine) -> AsyncGenerator[None, None]:
    """Создать таблицы перед каждым тестом и очистить после."""
    async with engine_for_tests.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(lambda sync_conn: Base.metadata.create_all(sync_conn, checkfirst=True))
    yield
    async with engine_for_tests.begin() as conn:
        await conn.execute(text("TRUNCATE TABLE entry_lines, entries, documents, accounts RESTART IDENTITY CASCADE"))


@pytest.fixture(name="app")
def fixture_app():
    return create_app()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def client(app, tmp_path, engine_for_tests: AsyncEngine) -> AsyncGenerator[AsyncClient, None]:
    base_settings = get_settings()
    original_media = base_settings.media_root
    original_ocr = base_settings.ocr_tmp_dir
    base_settings.media_root = tmp_path / "media"
    base_settings.ocr_tmp_dir = tmp_path / "ocr"

    async def _override_get_db() -> AsyncGenerator:
        test_sessionmaker = async_sessionmaker(engine_for_tests, expire_on_commit=False)
        async with test_sessionmaker() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_app_settings] = lambda: base_settings

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as async_client:
        yield async_client

    app.dependency_overrides.clear()
    base_settings.media_root = original_media
    base_settings.ocr_tmp_dir = original_ocr
