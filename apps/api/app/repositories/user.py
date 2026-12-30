"""User repository."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.app.models.user import User
from apps.api.app.models.tenant import TenantMember
from apps.api.app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for user operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, User)

    async def get_by_email(self, email: str) -> User | None:
        """Get user by email (case-insensitive)."""
        stmt = select(User).where(func.lower(User.email) == func.lower(email))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_with_memberships(self, user_id: UUID) -> User | None:
        """Get user with tenant memberships loaded."""
        stmt = (
            select(User)
            .where(User.id == user_id)
            .options(selectinload(User.tenant_memberships).selectinload(TenantMember.tenant))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def email_exists(self, email: str) -> bool:
        """Check if email already exists."""
        stmt = select(func.count()).where(func.lower(User.email) == func.lower(email))
        result = await self.session.execute(stmt)
        return (result.scalar() or 0) > 0

    async def create_user(self, email: str, password_hash: str) -> User:
        """Create a new user."""
        user = User(email=email.lower(), password_hash=password_hash)
        return await self.create(user)
