"""Authentication endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.database import get_db_session
from apps.api.app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from apps.api.app.schemas.user import UserResponse
from apps.api.app.services.auth import AuthError, AuthService
from apps.api.app.api.deps import CurrentUser

router = APIRouter()


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register(
    data: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenResponse:
    """
    Register a new user account.

    Returns access and refresh tokens on success.
    """
    auth_service = AuthService(session)

    try:
        user = await auth_service.register(
            email=data.email,
            password=data.password,
        )
        tokens = await auth_service.create_tokens(user)
        return TokenResponse(**tokens)
    except AuthError as e:
        if e.code == "email_exists":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=e.message,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user",
)
async def login(
    data: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenResponse:
    """
    Authenticate with email and password.

    Returns access and refresh tokens on success.
    """
    auth_service = AuthService(session)

    try:
        user = await auth_service.authenticate(
            email=data.email,
            password=data.password,
        )
        tokens = await auth_service.create_tokens(user)
        return TokenResponse(**tokens)
    except AuthError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
        )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
)
async def refresh_token(
    data: RefreshRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenResponse:
    """
    Refresh the access token using a valid refresh token.
    """
    auth_service = AuthService(session)

    try:
        tokens = await auth_service.refresh_tokens(data.refresh_token)
        return TokenResponse(**tokens)
    except AuthError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
        )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
)
async def get_current_user_info(
    user: CurrentUser,
) -> UserResponse:
    """
    Get the current authenticated user's information.
    """
    return UserResponse(
        id=user.id,
        email=user.email,
        created_at=user.created_at,
    )
