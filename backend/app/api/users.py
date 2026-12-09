"""User profile endpoints."""
from fastapi import APIRouter, Query
from sqlalchemy import select, text

from app.models.models import User
from app.schemas.schemas import UserResponse, UserProfileResponse, ProductListResponse
from app.dependencies import DBSession, CacheClient, CurrentUser
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserProfileResponse)
async def get_my_profile(current_user: CurrentUser, db: DBSession, cache: CacheClient):
    seg_result = await db.execute(
        text("SELECT segment_name FROM customer_segments WHERE user_id = :uid"),
        {"uid": current_user.user_id}
    )
    seg_row = seg_result.fetchone()

    clv_result = await db.execute(
        text("""
            SELECT act.clv_tier
            FROM analytics_clv_tiers act
            JOIN customer_segments cs ON cs.user_id = :uid
            LIMIT 1
        """),
        {"uid": current_user.user_id}
    )

    profile = UserProfileResponse.model_validate(current_user)
    profile.segment_name = seg_row.segment_name if seg_row else None
    return profile


@router.get("/{user_id}", response_model=UserProfileResponse)
async def get_user(user_id: str, db: DBSession, cache: CacheClient, current_user: CurrentUser):
    result = await db.execute(select(User).where(User.user_id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError(f"User {user_id} not found")

    seg_result = await db.execute(
        text("SELECT segment_name FROM customer_segments WHERE user_id = :uid"),
        {"uid": user_id}
    )
    seg_row = seg_result.fetchone()

    profile = UserProfileResponse.model_validate(user)
    profile.segment_name = seg_row.segment_name if seg_row else None
    return profile


@router.get("")
async def list_users(
    db: DBSession,
    cache: CacheClient,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=5, le=100),
    search: str = Query(default=""),
):
    offset = (page - 1) * size
    where  = "WHERE (LOWER(username) LIKE :search OR LOWER(email) LIKE :search)" if search else ""
    search_param = f"%{search.lower()}%"
    params = {"size": size, "offset": offset}
    if search:
        params["search"] = search_param
    result = await db.execute(
        text(f"""
            SELECT user_id, username, email, role, region, account_type,
                   is_premium, total_purchases, total_spend, created_at
            FROM users
            {where}
            ORDER BY created_at DESC
            LIMIT :size OFFSET :offset
        """),
        params
    )
    rows  = [dict(r._mapping) for r in result.fetchall()]
    total_result = await db.execute(
        text(f"SELECT COUNT(*) FROM users {where}"),
        {"search": search_param} if search else {}
    )
    total = total_result.scalar() or 0
    return {"items": rows, "total": total, "page": page, "size": size, "pages": -(-total // size)}
