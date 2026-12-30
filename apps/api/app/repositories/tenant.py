"""Tenant repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.app.models.tenant import Tenant, TenantMember, MemberRole
from apps.api.app.models.user import User
from apps.api.app.repositories.base import BaseRepository


class TenantRepository(BaseRepository[Tenant]):
    """Repository for tenant operations."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Tenant)

    async def get_with_members(self, tenant_id: UUID) -> Tenant | None:
        """Get tenant with members loaded."""
        stmt = (
            select(Tenant)
            .where(Tenant.id == tenant_id)
            .options(selectinload(Tenant.members).selectinload(TenantMember.user))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_tenants(self, user_id: UUID) -> list[Tenant]:
        """Get all tenants a user belongs to."""
        stmt = (
            select(Tenant)
            .join(TenantMember)
            .where(TenantMember.user_id == user_id)
            .options(selectinload(Tenant.members))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_membership(
        self,
        tenant_id: UUID,
        user_id: UUID,
    ) -> TenantMember | None:
        """Get a specific membership."""
        stmt = select(TenantMember).where(
            TenantMember.tenant_id == tenant_id,
            TenantMember.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_tenant(
        self,
        name: str,
        owner_id: UUID,
        timezone: str = "UTC",
    ) -> Tenant:
        """Create a new tenant with the creator as owner."""
        tenant = Tenant(name=name, timezone=timezone)
        self.session.add(tenant)
        await self.session.flush()

        # Add creator as owner
        membership = TenantMember(
            tenant_id=tenant.id,
            user_id=owner_id,
            role=MemberRole.OWNER.value,
        )
        self.session.add(membership)
        await self.session.flush()
        await self.session.refresh(tenant)

        return tenant

    async def add_member(
        self,
        tenant_id: UUID,
        user_id: UUID,
        role: str = MemberRole.VIEWER.value,
    ) -> TenantMember:
        """Add a member to a tenant."""
        membership = TenantMember(
            tenant_id=tenant_id,
            user_id=user_id,
            role=role,
        )
        self.session.add(membership)
        await self.session.flush()
        await self.session.refresh(membership)
        return membership

    async def update_member_role(
        self,
        tenant_id: UUID,
        user_id: UUID,
        role: str,
    ) -> TenantMember | None:
        """Update a member's role."""
        membership = await self.get_membership(tenant_id, user_id)
        if membership:
            membership.role = role
            await self.session.flush()
            await self.session.refresh(membership)
        return membership

    async def remove_member(
        self,
        tenant_id: UUID,
        user_id: UUID,
    ) -> bool:
        """Remove a member from a tenant."""
        membership = await self.get_membership(tenant_id, user_id)
        if membership:
            await self.session.delete(membership)
            await self.session.flush()
            return True
        return False

    async def count_owners(self, tenant_id: UUID) -> int:
        """Count owners in a tenant."""
        from sqlalchemy import func

        stmt = (
            select(func.count())
            .select_from(TenantMember)
            .where(
                TenantMember.tenant_id == tenant_id,
                TenantMember.role == MemberRole.OWNER.value,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar() or 0
