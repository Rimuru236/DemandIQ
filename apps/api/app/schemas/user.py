"""User schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from apps.api.app.schemas.common import BaseSchema


class UserCreate(BaseSchema):
    """User creation schema."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseSchema):
    """User response schema."""

    id: UUID
    email: str
    created_at: datetime


class UserWithTenantsResponse(UserResponse):
    """User response with tenant memberships."""

    tenants: list["TenantMembershipResponse"] = Field(default_factory=list)


class TenantMembershipResponse(BaseSchema):
    """Tenant membership for user context."""

    tenant_id: UUID
    tenant_name: str
    role: str
