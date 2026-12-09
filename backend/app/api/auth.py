"""Authentication endpoints: login, register, refresh, logout."""
from datetime import timedelta
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
import uuid

from app.models.models import User
from app.schemas.schemas import LoginRequest, RegisterRequest, TokenResponse, RefreshRequest
from app.core.security import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_token,
)
from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError
from app.dependencies import DBSession, CacheClient

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()

NEXT_USER_ID = 100_000  # starting offset for app-created users


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: DBSession, cache: CacheClient):
    # Check email uniqueness
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")

    user_id = f"U{uuid.uuid4().hex[:7].upper()}"
    user = User(
        user_id=user_id,
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    await db.flush()

    access  = create_access_token({"sub": user.email, "role": user.role, "uid": user.user_id})
    refresh = create_refresh_token({"sub": user.email})

    await cache.set(f"refresh:{user.email}", refresh, settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400)

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=user.user_id,
        role=user.role,
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: DBSession, cache: CacheClient):
    result = await db.execute(select(User).where(User.email == payload.email, User.is_active == True))
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise UnauthorizedError("Invalid email or password")

    access  = create_access_token({"sub": user.email, "role": user.role, "uid": user.user_id})
    refresh = create_refresh_token({"sub": user.email})

    await cache.set(f"refresh:{user.email}", refresh, settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400)

    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=user.user_id,
        role=user.role,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshRequest, db: DBSession, cache: CacheClient):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise UnauthorizedError("Invalid refresh token")

    email = decoded.get("sub")
    stored = await cache.get(f"refresh:{email}")
    if stored != payload.refresh_token:
        raise UnauthorizedError("Refresh token revoked or expired")

    result = await db.execute(select(User).where(User.email == email, User.is_active == True))
    user = result.scalar_one_or_none()
    if not user:
        raise UnauthorizedError("User not found")

    new_access  = create_access_token({"sub": user.email, "role": user.role, "uid": user.user_id})
    new_refresh = create_refresh_token({"sub": user.email})

    await cache.set(f"refresh:{email}", new_refresh, settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 86400)

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=user.user_id,
        role=user.role,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(cache: CacheClient, current_user=None):
    # Token revocation via cache deletion
    # (actual auth dependency handled at route level)
    pass
