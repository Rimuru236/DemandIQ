"""Common schemas used across the API."""

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class ErrorDetail(BaseSchema):
    """Error detail for validation errors."""

    loc: list[str | int] = Field(default_factory=list)
    msg: str
    type: str


class ErrorResponse(BaseSchema):
    """Standard error response format."""

    code: str
    message: str
    details: list[ErrorDetail] | dict[str, Any] | None = None
    request_id: str | None = None


class PaginationMeta(BaseSchema):
    """Pagination metadata."""

    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_prev: bool


class PaginatedResponse(BaseSchema, Generic[T]):
    """Generic paginated response."""

    items: list[T]
    meta: PaginationMeta


class HealthResponse(BaseSchema):
    """Health check response."""

    status: str = "ok"
    version: str = "0.1.0"
    timestamp: datetime


class JobStatusResponse(BaseSchema):
    """Background job status response."""

    job_id: str
    status: str
    status_url: str
    created_at: datetime
    completed_at: datetime | None = None
