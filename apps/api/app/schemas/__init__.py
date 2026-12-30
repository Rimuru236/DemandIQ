"""Pydantic schemas for API request/response validation."""

from apps.api.app.schemas.auth import (
    TokenResponse,
    LoginRequest,
    RegisterRequest,
    RefreshRequest,
)
from apps.api.app.schemas.user import UserResponse, UserCreate
from apps.api.app.schemas.tenant import (
    TenantCreate,
    TenantResponse,
    TenantMemberResponse,
)
from apps.api.app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse,
)
from apps.api.app.schemas.common import (
    ErrorResponse,
    PaginatedResponse,
    HealthResponse,
)

__all__ = [
    "TokenResponse",
    "LoginRequest",
    "RegisterRequest",
    "RefreshRequest",
    "UserResponse",
    "UserCreate",
    "TenantCreate",
    "TenantResponse",
    "TenantMemberResponse",
    "ProductCreate",
    "ProductUpdate",
    "ProductResponse",
    "ProductListResponse",
    "ErrorResponse",
    "PaginatedResponse",
    "HealthResponse",
]
