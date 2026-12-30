"""Tenant/workspace endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.database import get_db_session
from apps.api.app.schemas.tenant import (
    TenantCreate,
    TenantResponse,
    TenantMemberCreate,
    TenantMemberResponse,
    TenantMemberUpdate,
    TenantContextResponse,
    TenantUpdate,
)
from apps.api.app.services.tenant import TenantError, TenantService
from apps.api.app.api.deps import CurrentUser, Tenant, OwnerOnly

router = APIRouter()


@router.post(
    "",
    response_model=TenantResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new workspace",
)
async def create_tenant(
    data: TenantCreate,
    user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TenantResponse:
    """
    Create a new workspace/tenant.

    The authenticated user becomes the owner of the new workspace.
    """
    tenant_service = TenantService(session)
    tenant = await tenant_service.create_tenant(
        name=data.name,
        owner_id=user.id,
        timezone=data.timezone,
    )
    return TenantResponse(
        id=tenant.id,
        name=tenant.name,
        plan=tenant.plan,
        timezone=tenant.timezone,
        created_at=tenant.created_at,
    )


@router.get(
    "",
    response_model=list[TenantResponse],
    summary="List user's workspaces",
)
async def list_tenants(
    user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[TenantResponse]:
    """
    List all workspaces the authenticated user belongs to.
    """
    tenant_service = TenantService(session)
    tenants = await tenant_service.get_user_tenants(user.id)
    return [
        TenantResponse(
            id=t.id,
            name=t.name,
            plan=t.plan,
            timezone=t.timezone,
            created_at=t.created_at,
        )
        for t in tenants
    ]


@router.get(
    "/current",
    response_model=TenantContextResponse,
    summary="Get current workspace context",
)
async def get_current_tenant(
    ctx: Tenant,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TenantContextResponse:
    """
    Get the current workspace context based on X-Tenant-ID header.

    Returns tenant details and the user's role.
    """
    tenant_service = TenantService(session)
    tenant = await tenant_service.get_tenant(ctx.tenant_id)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    return TenantContextResponse(
        tenant=TenantResponse(
            id=tenant.id,
            name=tenant.name,
            plan=tenant.plan,
            timezone=tenant.timezone,
            created_at=tenant.created_at,
        ),
        role=ctx.role,
        user_id=ctx.user_id,
    )


@router.patch(
    "/current",
    response_model=TenantResponse,
    summary="Update current workspace",
)
async def update_tenant(
    data: TenantUpdate,
    ctx: OwnerOnly,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TenantResponse:
    """
    Update the current workspace details.

    Requires owner role.
    """
    tenant_service = TenantService(session)
    try:
        tenant = await tenant_service.update_tenant(
            tenant_id=ctx.tenant_id,
            actor_id=ctx.user_id,
            name=data.name,
            timezone=data.timezone,
        )
        return TenantResponse(
            id=tenant.id,
            name=tenant.name,
            plan=tenant.plan,
            timezone=tenant.timezone,
            created_at=tenant.created_at,
        )
    except TenantError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.get(
    "/current/members",
    response_model=list[TenantMemberResponse],
    summary="List workspace members",
)
async def list_members(
    ctx: Tenant,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[TenantMemberResponse]:
    """
    List all members of the current workspace.
    """
    tenant_service = TenantService(session)
    tenant = await tenant_service.get_tenant_with_members(ctx.tenant_id)

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )

    return [
        TenantMemberResponse(
            user_id=m.user_id,
            email=m.user.email,
            role=m.role,
            created_at=m.created_at,
        )
        for m in tenant.members
    ]


@router.post(
    "/current/members",
    response_model=TenantMemberResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add workspace member",
)
async def add_member(
    data: TenantMemberCreate,
    ctx: OwnerOnly,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TenantMemberResponse:
    """
    Add a new member to the workspace.

    Requires owner role.
    """
    tenant_service = TenantService(session)
    try:
        membership = await tenant_service.add_member(
            tenant_id=ctx.tenant_id,
            email=data.email,
            role=data.role,
            actor_id=ctx.user_id,
        )
        # Reload to get user info
        from apps.api.app.repositories.user import UserRepository

        user_repo = UserRepository(session)
        user = await user_repo.get_by_id(membership.user_id)

        return TenantMemberResponse(
            user_id=membership.user_id,
            email=user.email if user else "",
            role=membership.role,
            created_at=membership.created_at,
        )
    except TenantError as e:
        status_code = status.HTTP_400_BAD_REQUEST
        if e.code == "user_not_found":
            status_code = status.HTTP_404_NOT_FOUND
        elif e.code == "already_member":
            status_code = status.HTTP_409_CONFLICT
        raise HTTPException(status_code=status_code, detail=e.message)


@router.patch(
    "/current/members/{user_id}",
    response_model=TenantMemberResponse,
    summary="Update member role",
)
async def update_member(
    user_id: UUID,
    data: TenantMemberUpdate,
    ctx: OwnerOnly,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TenantMemberResponse:
    """
    Update a member's role.

    Requires owner role.
    """
    tenant_service = TenantService(session)
    try:
        membership = await tenant_service.update_member_role(
            tenant_id=ctx.tenant_id,
            user_id=user_id,
            role=data.role,
            actor_id=ctx.user_id,
        )
        from apps.api.app.repositories.user import UserRepository

        user_repo = UserRepository(session)
        user = await user_repo.get_by_id(membership.user_id)

        return TenantMemberResponse(
            user_id=membership.user_id,
            email=user.email if user else "",
            role=membership.role,
            created_at=membership.created_at,
        )
    except TenantError as e:
        status_code = status.HTTP_400_BAD_REQUEST
        if e.code == "member_not_found":
            status_code = status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=status_code, detail=e.message)


@router.delete(
    "/current/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove workspace member",
)
async def remove_member(
    user_id: UUID,
    ctx: OwnerOnly,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """
    Remove a member from the workspace.

    Requires owner role.
    """
    tenant_service = TenantService(session)
    try:
        removed = await tenant_service.remove_member(
            tenant_id=ctx.tenant_id,
            user_id=user_id,
            actor_id=ctx.user_id,
        )
        if not removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member not found",
            )
    except TenantError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )
