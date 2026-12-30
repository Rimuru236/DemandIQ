"""Tenant service."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.models.tenant import Tenant, TenantMember, MemberRole
from apps.api.app.repositories.tenant import TenantRepository
from apps.api.app.repositories.user import UserRepository


class TenantError(Exception):
    """Tenant operation error."""

    def __init__(self, message: str, code: str = "tenant_error"):
        self.message = message
        self.code = code
        super().__init__(message)


class TenantService:
    """Service for tenant operations."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.tenant_repo = TenantRepository(session)
        self.user_repo = UserRepository(session)

    async def create_tenant(
        self,
        name: str,
        owner_id: UUID,
        timezone: str = "UTC",
    ) -> Tenant:
        """Create a new tenant with the user as owner."""
        tenant = await self.tenant_repo.create_tenant(
            name=name,
            owner_id=owner_id,
            timezone=timezone,
        )
        return tenant

    async def get_tenant(self, tenant_id: UUID) -> Tenant | None:
        """Get tenant by ID."""
        return await self.tenant_repo.get_by_id(tenant_id)

    async def get_tenant_with_members(self, tenant_id: UUID) -> Tenant | None:
        """Get tenant with members loaded."""
        return await self.tenant_repo.get_with_members(tenant_id)

    async def get_user_tenants(self, user_id: UUID) -> list[Tenant]:
        """Get all tenants for a user."""
        return await self.tenant_repo.get_user_tenants(user_id)

    async def get_membership(
        self,
        tenant_id: UUID,
        user_id: UUID,
    ) -> TenantMember | None:
        """Get user's membership in a tenant."""
        return await self.tenant_repo.get_membership(tenant_id, user_id)

    async def check_access(
        self,
        tenant_id: UUID,
        user_id: UUID,
        required_roles: list[str] | None = None,
    ) -> TenantMember:
        """
        Check if user has access to tenant.

        Raises TenantError if access denied.
        Returns the membership if access granted.
        """
        membership = await self.tenant_repo.get_membership(tenant_id, user_id)
        if not membership:
            raise TenantError("Access denied to this workspace", "access_denied")

        if required_roles and membership.role not in required_roles:
            raise TenantError(
                f"Insufficient permissions. Required: {', '.join(required_roles)}",
                "insufficient_permissions",
            )

        return membership

    async def add_member(
        self,
        tenant_id: UUID,
        email: str,
        role: str,
        actor_id: UUID,
    ) -> TenantMember:
        """Add a member to tenant. Actor must be owner."""
        # Check actor is owner
        await self.check_access(tenant_id, actor_id, [MemberRole.OWNER.value])

        # Find user by email
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise TenantError("User not found", "user_not_found")

        # Check if already a member
        existing = await self.tenant_repo.get_membership(tenant_id, user.id)
        if existing:
            raise TenantError("User is already a member", "already_member")

        return await self.tenant_repo.add_member(tenant_id, user.id, role)

    async def update_member_role(
        self,
        tenant_id: UUID,
        user_id: UUID,
        role: str,
        actor_id: UUID,
    ) -> TenantMember:
        """Update a member's role. Actor must be owner."""
        # Check actor is owner
        await self.check_access(tenant_id, actor_id, [MemberRole.OWNER.value])

        # Can't demote the last owner
        if role != MemberRole.OWNER.value:
            current = await self.tenant_repo.get_membership(tenant_id, user_id)
            if current and current.role == MemberRole.OWNER.value:
                owner_count = await self.tenant_repo.count_owners(tenant_id)
                if owner_count <= 1:
                    raise TenantError(
                        "Cannot remove the last owner",
                        "last_owner",
                    )

        membership = await self.tenant_repo.update_member_role(
            tenant_id, user_id, role
        )
        if not membership:
            raise TenantError("Member not found", "member_not_found")

        return membership

    async def remove_member(
        self,
        tenant_id: UUID,
        user_id: UUID,
        actor_id: UUID,
    ) -> bool:
        """Remove a member from tenant. Actor must be owner."""
        # Check actor is owner
        await self.check_access(tenant_id, actor_id, [MemberRole.OWNER.value])

        # Can't remove the last owner
        current = await self.tenant_repo.get_membership(tenant_id, user_id)
        if current and current.role == MemberRole.OWNER.value:
            owner_count = await self.tenant_repo.count_owners(tenant_id)
            if owner_count <= 1:
                raise TenantError(
                    "Cannot remove the last owner",
                    "last_owner",
                )

        return await self.tenant_repo.remove_member(tenant_id, user_id)

    async def update_tenant(
        self,
        tenant_id: UUID,
        actor_id: UUID,
        name: str | None = None,
        timezone: str | None = None,
    ) -> Tenant:
        """Update tenant details. Actor must be owner."""
        # Check actor is owner
        await self.check_access(tenant_id, actor_id, [MemberRole.OWNER.value])

        tenant = await self.tenant_repo.get_by_id(tenant_id)
        if not tenant:
            raise TenantError("Tenant not found", "tenant_not_found")

        update_data = {}
        if name is not None:
            update_data["name"] = name
        if timezone is not None:
            update_data["timezone"] = timezone

        if update_data:
            tenant = await self.tenant_repo.update(tenant, update_data)

        return tenant
