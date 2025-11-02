from __future__ import annotations

from celery import Celery

from accounting.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "minierp",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_default_queue="default",
    task_routes={
        "accounting.tasks.ocr.*": {"queue": "ocr"},
    },
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    worker_prefetch_multiplier=1,
)

celery_app.autodiscover_tasks(["accounting.tasks"])
