"""Customer segment endpoints."""
from fastapi import APIRouter, Query
from sqlalchemy import text

from app.dependencies import DBSession, CacheClient, AnalystUser
from app.core.config import get_settings

router   = APIRouter(prefix="/customers/segments", tags=["Segments"])
settings = get_settings()


@router.get("")
async def get_segments(db: DBSession, cache: CacheClient):
    """All segment summaries with statistics."""
    cached = await cache.get("segments:summary")
    if cached:
        return cached

    result = await db.execute(text("""
        SELECT cluster, segment_name, description, color,
               cluster_size, total_cluster_spend, avg_total_spend,
               avg_purchase_frequency, avg_avg_order_value,
               avg_recency_days, avg_category_diversity, avg_num_sessions
        FROM segment_summary
        ORDER BY avg_total_spend DESC
    """))
    rows = [dict(r._mapping) for r in result.fetchall()]
    out = {"segments": rows, "total_clusters": len(rows)}
    await cache.set("segments:summary", out, settings.REDIS_TTL_ANALYTICS)
    return out


@router.get("/distribution")
async def get_segment_distribution(db: DBSession, cache: CacheClient):
    """Cluster size distribution for pie/donut chart."""
    result = await db.execute(text("""
        SELECT segment_name, cluster_size,
               ROUND(cluster_size * 100.0 / SUM(cluster_size) OVER (), 2) AS percentage
        FROM segment_summary
        ORDER BY cluster_size DESC
    """))
    rows = [dict(r._mapping) for r in result.fetchall()]
    return {"data": rows}


@router.get("/customers")
async def get_segment_customers(
    db: DBSession,
    cache: CacheClient,
    cluster: int = Query(default=0, ge=0),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=5, le=100),
):
    """Paginated list of customers in a given cluster."""
    offset = (page - 1) * size
    result = await db.execute(text("""
        SELECT user_id, cluster, segment_name, total_spend,
               purchase_frequency, avg_order_value, recency_days,
               category_diversity, num_sessions, avg_rating_given
        FROM customer_segments
        WHERE cluster = :cluster
        ORDER BY total_spend DESC
        LIMIT :size OFFSET :offset
    """), {"cluster": cluster, "size": size, "offset": offset})
    rows = [dict(r._mapping) for r in result.fetchall()]

    count_result = await db.execute(
        text("SELECT COUNT(*) FROM customer_segments WHERE cluster = :cluster"),
        {"cluster": cluster}
    )
    total = count_result.scalar() or 0
    return {"data": rows, "total": total, "page": page, "size": size, "pages": -(-total // size)}


@router.get("/directory")
async def get_customer_directory(
    db: DBSession,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=5, le=100),
    search: str = Query(default=""),
):
    """Non-PII customer analytics directory joined with K-Means segments."""
    offset = (page - 1) * size
    where = ""
    params: dict = {"size": size, "offset": offset}
    if search.strip():
        where = (
            "WHERE (LOWER(u.user_id) LIKE :q OR LOWER(u.username) LIKE :q "
            "OR LOWER(COALESCE(u.region, '')) LIKE :q OR LOWER(COALESCE(cs.segment_name, '')) LIKE :q)"
        )
        params["q"] = f"%{search.strip().lower()}%"

    result = await db.execute(
        text(f"""
            SELECT u.user_id, u.username, u.role, u.region, u.account_type,
                   u.total_purchases, u.total_spend, u.created_at,
                   cs.cluster, cs.segment_name
            FROM users u
            LEFT JOIN customer_segments cs ON u.user_id = cs.user_id
            {where}
            ORDER BY COALESCE(u.total_spend, 0) DESC, u.created_at DESC
            LIMIT :size OFFSET :offset
        """),
        params,
    )
    rows = [dict(r._mapping) for r in result.fetchall()]

    count_params = {"q": params["q"]} if "q" in params else {}
    total_result = await db.execute(
        text(f"""
            SELECT COUNT(*)
            FROM users u
            LEFT JOIN customer_segments cs ON u.user_id = cs.user_id
            {where}
        """),
        count_params,
    )
    total = total_result.scalar() or 0
    return {
        "items": rows,
        "total": total,
        "page": page,
        "size": size,
        "pages": max(1, -(-total // size)),
    }
