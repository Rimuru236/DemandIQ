"""Health check endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter

from apps.api.app.schemas.common import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Health check endpoint for liveness/readiness probes.

    Returns basic application health status.
    """
    return HealthResponse(
        status="ok",
        version="0.1.0",
        timestamp=datetime.now(timezone.utc),
    )
