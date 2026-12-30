"""Import processing tasks."""

from apps.api.app.workers.celery_app import celery_app


@celery_app.task(
    bind=True,
    name="import.process_sales_csv",
    max_retries=3,
    default_retry_delay=60,
)
def process_sales_csv(self, job_id: str, tenant_id: str) -> dict:
    """
    Process a sales CSV import job.

    This task will be fully implemented in Week 2 (Data Ingestion).
    """
    # Placeholder - will be implemented in Week 2
    return {
        "job_id": job_id,
        "status": "completed",
        "rows_accepted": 0,
        "rows_rejected": 0,
    }


@celery_app.task(
    bind=True,
    name="import.process_products_csv",
    max_retries=3,
    default_retry_delay=60,
)
def process_products_csv(self, job_id: str, tenant_id: str) -> dict:
    """
    Process a products CSV import job.

    This task will be fully implemented in Week 2 (Data Ingestion).
    """
    # Placeholder - will be implemented in Week 2
    return {
        "job_id": job_id,
        "status": "completed",
        "rows_accepted": 0,
        "rows_rejected": 0,
    }
