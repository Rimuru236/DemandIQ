"""API dependencies for authentication and tenant context."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.database import get_db_session
from apps.api.app.core.security import decode_token, verify_token_type
from apps.api.app.models.user import User
from apps.api.app.models.tenant import TenantMember, MemberRole
from apps.api.app.repositories.user import UserRepository
from apps.api.app.repositories.tenant import TenantRepository

# Security scheme
security = HTTPBearer(auto_error=False)


class AuthContext:
    """Authenticated user context."""

    def __init__(
        self,
        user: User,
        tenant_id: UUID | None = None,
        role: str | None = None,
    ):
        self.user = user
        self.tenant_id = tenant_id
        self.role = role

    @property
    def user_id(self) -> UUID:
        return self.user.id


class TenantContext(AuthContext):
    """Authenticated user context with tenant."""

    def __init__(
        self,
        user: User,
        tenant_id: UUID,
        role: str,
        membership: TenantMember,
    ):
        super().__init__(user, tenant_id, role)
        self.membership = membership

    def has_role(self, *roles: str) -> bool:
        """Check if user has any of the specified roles."""
        return self.role in roles

    def require_role(self, *roles: str) -> None:
        """Require user to have one of the specified roles."""
        if not self.has_role(*roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required: {', '.join(roles)}",
            )

    @property
    def is_owner(self) -> bool:
        return self.role == MemberRole.OWNER.value

    @property
    def is_analyst(self) -> bool:
        return self.role in [MemberRole.OWNER.value, MemberRole.ANALYST.value]

    @property
    def is_viewer(self) -> bool:
        return True  # All roles can view


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> User:
    """Get the current authenticated user from the JWT token."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_token_type(payload, "access"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(UUID(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_auth_context(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthContext:
    """Get authentication context with optional tenant info from token."""
    user = await get_current_user(credentials, session)

    # Extract tenant info from token if present
    payload = decode_token(credentials.credentials)
    tenant_id = payload.get("tenant_id") if payload else None
    role = payload.get("role") if payload else None

    return AuthContext(
        user=user,
        tenant_id=UUID(tenant_id) if tenant_id else None,
        role=role,
    )


async def get_tenant_context(
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    x_tenant_id: Annotated[str | None, Header(alias="X-Tenant-ID")] = None,
) -> TenantContext:
    """
    Get tenant context from X-Tenant-ID header.

    The tenant ID must be provided in the header and the user
    must be a member of that tenant.
    """
    if not x_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-ID header is required",
        )

    try:
        tenant_id = UUID(x_tenant_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant ID format",
        )

    tenant_repo = TenantRepository(session)
    membership = await tenant_repo.get_membership(tenant_id, user.id)

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this workspace",
        )

    return TenantContext(
        user=user,
        tenant_id=tenant_id,
        role=membership.role,
        membership=membership,
    )


# Type aliases for dependency injection
CurrentUser = Annotated[User, Depends(get_current_user)]
Auth = Annotated[AuthContext, Depends(get_auth_context)]
Tenant = Annotated[TenantContext, Depends(get_tenant_context)]


def require_roles(*roles: str):
    """Dependency factory that requires specific roles."""

    async def check_roles(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        ctx.require_role(*roles)
        return ctx

    return check_roles


# Convenience dependencies for common role requirements
OwnerOnly = Annotated[TenantContext, Depends(require_roles(MemberRole.OWNER.value))]
AnalystOrOwner = Annotated[
    TenantContext,
    Depends(require_roles(MemberRole.OWNER.value, MemberRole.ANALYST.value)),
]
