from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    environment: Literal["development", "production", "test"] = "development"
    database_url: str = Field(..., alias="DATABASE_URL")
    redis_url: str = Field(..., alias="REDIS_URL")
    celery_broker_url: str = Field(..., alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field(..., alias="CELERY_RESULT_BACKEND")
    media_root: Path = Field(Path("./data/media"), alias="MEDIA_ROOT")
    ocr_tmp_dir: Path = Field(Path("./data/ocr_tmp"), alias="OCR_TMP_DIR")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    app_name: str = Field("MiniERP Accounting API", alias="APP_NAME")
    api_version: str = Field("0.1.0", alias="API_VERSION")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""

    return Settings()
