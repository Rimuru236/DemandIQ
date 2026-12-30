"""Celery application configuration."""

from celery import Celery

from apps.api.app.core.config import settings

celery_app = Celery(
    "demandiq",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "apps.api.app.workers.tasks.import_tasks",
        "apps.api.app.workers.tasks.forecast_tasks",
    ],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    task_soft_time_limit=3300,  # 55 minutes soft limit
    worker_prefetch_multiplier=1,  # Fair task distribution
    task_acks_late=True,  # Acknowledge after task completes
    task_reject_on_worker_lost=True,
    result_expires=86400,  # Results expire after 1 day
)

# Task routing
celery_app.conf.task_routes = {
    "apps.api.app.workers.tasks.import_tasks.*": {"queue": "imports"},
    "apps.api.app.workers.tasks.forecast_tasks.*": {"queue": "forecasts"},
}

# Default queue
celery_app.conf.task_default_queue = "default"
