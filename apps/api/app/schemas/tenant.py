"""Tenant schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from apps.api.app.schemas.common import BaseSchema


class TenantCreate(BaseSchema):
    """Tenant creation schema."""

    name: str = Field(min_length=1, max_length=255)
    timezone: str = Field(default="UTC", max_length=50)


class TenantUpdate(BaseSchema):
    """Tenant update schema."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    timezone: str | None = Field(default=None, max_length=50)


class TenantResponse(BaseSchema):
    """Tenant response schema."""

    id: UUID
    name: str
    plan: str
    timezone: str
    created_at: datetime


class TenantMemberResponse(BaseSchema):
    """Tenant member response schema."""

    user_id: UUID
    email: str
    role: str
    created_at: datetime


class TenantMemberCreate(BaseSchema):
    """Add member to tenant."""

    email: str
    role: str = Field(default="viewer", pattern="^(owner|analyst|viewer)$")


class TenantMemberUpdate(BaseSchema):
    """Update member role."""

    role: str = Field(pattern="^(owner|analyst|viewer)$")


class TenantContextResponse(BaseSchema):
    """Current tenant context response."""

    tenant: TenantResponse
    role: str
    user_id: UUID
