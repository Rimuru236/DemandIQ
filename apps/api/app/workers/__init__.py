"""Celery workers and background tasks."""

from apps.api.app.workers.celery_app import celery_app

__all__ = ["celery_app"]
