from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
import structlog

from accounting.api import documents, entries, reports
from accounting.core.config import Settings, get_settings
from accounting.core.database import dispose_engine, init_engine


def configure_logging(settings: Settings) -> None:
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(level=log_level, format="%(message)s")
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        cache_logger_on_first_use=True,
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings)
    _ensure_directories(settings)
    await init_engine()
    yield
    await dispose_engine()


def _ensure_directories(settings: Settings) -> None:
    for path in (settings.media_root, settings.ocr_tmp_dir):
        Path(path).mkdir(parents=True, exist_ok=True)


def create_app() -> FastAPI:
    settings = get_settings()
    fastapi_app = FastAPI(
        title=settings.app_name,
        version=settings.api_version,
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
        contact={"name": "MiniERP", "email": "support@example.com"},
        openapi_tags=[
            {"name": "Entries", "description": "Операции с бухгалтерскими проводками"},
            {"name": "Reports", "description": "Финансовые отчёты"},
            {"name": "Documents", "description": "Работа с документами и OCR"},
        ],
    )

    fastapi_app.state.settings = settings

    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=True,
    )

    fastapi_app.include_router(entries.router, prefix="/entries")
    fastapi_app.include_router(reports.router, prefix="/reports")
    fastapi_app.include_router(documents.router, prefix="/documents")

    @fastapi_app.get("/health", tags=["Health"], summary="Проверка готовности")
    async def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    return fastapi_app


app = create_app()
