"""FastAPI dependency injection."""
from typing import Annotated, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.database import get_db
from app.db.redis_client import get_cache, RedisCache
from app.core.security import decode_token
from app.core.exceptions import UnauthorizedError, ForbiddenError
from app.models.models import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if not credentials:
        raise UnauthorizedError("Missing authentication token")

    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise UnauthorizedError("Invalid or expired token")

    email = payload.get("sub")
    if not email:
        raise UnauthorizedError("Invalid token payload")

    result = await db.execute(select(User).where(User.email == email, User.is_active == True))
    user = result.scalar_one_or_none()
    if not user:
        raise UnauthorizedError("User not found")

    return user


async def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != "admin":
        raise ForbiddenError("Admin role required")
    return current_user


async def require_analyst_or_above(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role not in ("admin", "analyst"):
        raise ForbiddenError("Analyst role or above required")
    return current_user


# Type aliases for cleaner route signatures
CurrentUser     = Annotated[User, Depends(get_current_user)]
AdminUser       = Annotated[User, Depends(require_admin)]
AnalystUser     = Annotated[User, Depends(require_analyst_or_above)]
DBSession       = Annotated[AsyncSession, Depends(get_db)]
CacheClient     = Annotated[RedisCache, Depends(get_cache)]
