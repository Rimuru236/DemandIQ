"""Authentication service."""

from datetime import timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.config import settings
from apps.api.app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    needs_rehash,
    verify_password,
    verify_token_type,
)
from apps.api.app.models.user import User
from apps.api.app.repositories.user import UserRepository
from apps.api.app.repositories.tenant import TenantRepository


class AuthError(Exception):
    """Authentication error."""

    def __init__(self, message: str, code: str = "auth_error"):
        self.message = message
        self.code = code
        super().__init__(message)


class AuthService:
    """Service for authentication operations."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.tenant_repo = TenantRepository(session)

    async def register(
        self,
        email: str,
        password: str,
    ) -> User:
        """Register a new user."""
        # Check if email exists
        if await self.user_repo.email_exists(email):
            raise AuthError("Email already registered", "email_exists")

        # Hash password and create user
        password_hash = hash_password(password)
        user = await self.user_repo.create_user(email, password_hash)
        return user

    async def authenticate(
        self,
        email: str,
        password: str,
    ) -> User:
        """Authenticate a user by email and password."""
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise AuthError("Invalid email or password", "invalid_credentials")

        if not user.password_hash:
            raise AuthError("Invalid email or password", "invalid_credentials")

        if not verify_password(password, user.password_hash):
            raise AuthError("Invalid email or password", "invalid_credentials")

        # Rehash password if needed
        if needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)
            await self.session.flush()

        return user

    async def create_tokens(
        self,
        user: User,
        tenant_id: UUID | None = None,
        role: str | None = None,
    ) -> dict:
        """Create access and refresh tokens for a user."""
        access_token = create_access_token(
            subject=str(user.id),
            tenant_id=str(tenant_id) if tenant_id else None,
            role=role,
        )
        refresh_token = create_refresh_token(subject=str(user.id))

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_expire_minutes * 60,
        }

    async def refresh_tokens(self, refresh_token: str) -> dict:
        """Refresh access token using refresh token."""
        payload = decode_token(refresh_token)
        if not payload:
            raise AuthError("Invalid refresh token", "invalid_token")

        if not verify_token_type(payload, "refresh"):
            raise AuthError("Invalid token type", "invalid_token_type")

        user_id = payload.get("sub")
        if not user_id:
            raise AuthError("Invalid token payload", "invalid_token")

        user = await self.user_repo.get_by_id(UUID(user_id))
        if not user:
            raise AuthError("User not found", "user_not_found")

        return await self.create_tokens(user)

    async def get_user_from_token(self, token: str) -> User | None:
        """Get user from access token."""
        payload = decode_token(token)
        if not payload:
            return None

        if not verify_token_type(payload, "access"):
            return None

        user_id = payload.get("sub")
        if not user_id:
            return None

        return await self.user_repo.get_by_id(UUID(user_id))

    async def get_token_payload(self, token: str) -> dict | None:
        """Get decoded token payload."""
        return decode_token(token)
