"""Authentication schemas."""

from pydantic import EmailStr, Field

from apps.api.app.schemas.common import BaseSchema


class RegisterRequest(BaseSchema):
    """User registration request."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseSchema):
    """User login request."""

    email: EmailStr
    password: str


class RefreshRequest(BaseSchema):
    """Token refresh request."""

    refresh_token: str


class TokenResponse(BaseSchema):
    """Authentication token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseSchema):
    """JWT token payload."""

    sub: str
    tenant_id: str | None = None
    role: str | None = None
    type: str
    exp: int
    iat: int
