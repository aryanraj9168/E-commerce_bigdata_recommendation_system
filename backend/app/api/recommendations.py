"""Recommendation endpoints — serves ALS results with Redis caching."""
from typing import Optional
from fastapi import APIRouter, Query, HTTPException, status
from sqlalchemy import select, text

from app.models.models import Recommendation, User
from app.schemas.schemas import RecommendationResponse, RecommendationItem
from app.dependencies import DBSession, CacheClient, CurrentUser
from app.core.config import get_settings
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])
settings = get_settings()

REASON_TEMPLATES = {
    "Electronics":           "Recommended because you frequently interacted with Electronics.",
    "Clothing & Apparel":    "Recommended based on your browsing in Clothing & Apparel.",
    "Books & Education":     "Recommended based on your reading and education interests.",
    "Home & Garden":         "Recommended based on your Home & Garden interactions.",
    "Sports & Outdoors":     "Recommended based on your Sports & Outdoors activity.",
    "Beauty & Personal Care":"Recommended from your Beauty & Personal Care preferences.",
    "Toys & Games":          "Recommended based on your Toys & Games history.",
    "Food & Beverages":      "Recommended from your Food & Beverages preferences.",
    "Automotive":            "Recommended based on your Automotive interests.",
    "Health & Wellness":     "Recommended from your Health & Wellness history.",
    "Jewelry & Watches":     "Recommended based on your Jewelry & Watches interactions.",
    "Office Supplies":       "Recommended from your Office Supplies browsing.",
    "Pet Supplies":          "Recommended based on your Pet Supplies history.",
    "Music & Instruments":   "Recommended based on your Music interests.",
    "Art & Crafts":          "Recommended from your Art & Crafts activity.",
}
DEFAULT_REASON = "Recommended based on your interaction history."


def _add_reason(item: dict) -> str:
    cat = item.get("category", "")
    return REASON_TEMPLATES.get(cat, DEFAULT_REASON)


@router.get("/{user_id}", response_model=RecommendationResponse)
async def get_recommendations(
    user_id: str,
    db: DBSession,
    cache: CacheClient,
    top_k: int = Query(default=10, ge=1, le=50),
):
    cache_key = f"recs:v2:{user_id}:k{top_k}"

    # ── Cache-aside ────────────────────────────
    cached = await cache.get(cache_key)
    if cached:
        return RecommendationResponse(**cached)

    # ── 1. Fetch precomputed ALS recommendations if present ──
    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.user_id == user_id)
        .order_by(Recommendation.rank)
        .limit(top_k)
    )
    rows = result.scalars().all()

    rec_type = "als"

    if rows:
        items = [
            RecommendationItem(
                product_id=r.product_id,
                rank=r.rank,
                score=float(r.score),
                name=r.name,
                category=r.category,
                price=float(r.price) if r.price else None,
                brand=r.brand,
                rating_avg=float(r.rating_avg) if r.rating_avg else None,
                discount_pct=float(r.discount_pct) if r.discount_pct else None,
                reason=REASON_TEMPLATES.get(r.category or "", DEFAULT_REASON),
                model_version=r.model_version,
                generated_at=r.generated_at,
            )
            for r in rows
        ]
    else:
        # ── 2. Personalized Collaborative Category Affinity from user transactions ──
        hist_result = await db.execute(
            text("""
                SELECT category, COUNT(*) AS txns, SUM(final_price) AS spend
                FROM ecommerce_transactions
                WHERE user_id = :uid AND status = 'completed'
                GROUP BY category
                ORDER BY txns DESC, spend DESC
            """),
            {"uid": user_id},
        )
        cat_rows = hist_result.fetchall()

        if cat_rows:
            total_txns = sum(int(r.txns or 0) for r in cat_rows)
            top_cats = [r.category for r in cat_rows[:4] if r.category]
            cat_weight_map = {
                r.category: float(r.txns or 1) / max(total_txns, 1)
                for r in cat_rows
                if r.category
            }

            placeholders = ", ".join(f":c{i}" for i in range(len(top_cats)))
            params: dict = {f"c{i}": c for i, c in enumerate(top_cats)}
            params["limit"] = max(top_k * 3, 30)

            cand_result = await db.execute(
                text(f"""
                    SELECT p.product_id, p.name, p.category, p.price, p.brand,
                           p.rating_avg, p.discount_pct,
                           COALESCE(atp.revenue, 0) AS catalog_rev,
                           COALESCE(atp.orders, 0)  AS catalog_orders
                    FROM products p
                    LEFT JOIN analytics_top_products atp ON p.product_id = atp.product_id
                    WHERE p.category IN ({placeholders})
                      AND (p.is_active = TRUE OR p.is_active = 1)
                    ORDER BY COALESCE(atp.revenue, 0) DESC, p.rating_avg DESC, p.rating_count DESC
                    LIMIT :limit
                """),
                params,
            )
            cands = cand_result.fetchall()

            # Score by user's normalized category affinity + product quality/demand
            max_rev = max([float(c.catalog_rev or 0) for c in cands] or [1.0]) or 1.0
            scored = []
            for c in cands:
                aff = cat_weight_map.get(c.category, 0.1)
                demand = float(c.catalog_rev or 0) / max_rev
                rating = float(c.rating_avg or 3.5) / 5.0
                score = round(0.55 * aff + 0.30 * demand + 0.15 * rating, 4)
                scored.append((score, c))

            scored.sort(key=lambda x: x[0], reverse=True)
            chosen = scored[:top_k]
            rec_type = "collaborative"
            items = [
                RecommendationItem(
                    product_id=c.product_id,
                    rank=i + 1,
                    score=score,
                    name=c.name,
                    category=c.category,
                    price=float(c.price) if c.price else None,
                    brand=c.brand,
                    rating_avg=float(c.rating_avg) if c.rating_avg else None,
                    discount_pct=float(c.discount_pct) if c.discount_pct else None,
                    reason=(
                        f"Matched to your {c.category} affinity ({total_txns:,} completed user orders) "
                        f"& {float(c.rating_avg or 4.0):.1f}★ catalog rank"
                    ),
                    model_version="collaborative_affinity_v1",
                    generated_at=None,
                )
                for i, (score, c) in enumerate(chosen)
            ]
        else:
            # ── 3. True Cold-Start User -> Weighted Popularity Rankings ──
            cold_result = await db.execute(
                text("""
                    SELECT product_id, name, category, price, brand,
                           rating_avg, discount_pct, popularity_score AS score
                    FROM cold_start_recommendations
                    ORDER BY popularity_score DESC
                    LIMIT :k
                """),
                {"k": top_k},
            )
            cold_rows = cold_result.fetchall()
            rec_type = "popularity"

            items = [
                RecommendationItem(
                    product_id=r.product_id,
                    rank=i + 1,
                    score=float(r.score or 0),
                    name=r.name,
                    category=r.category,
                    price=float(r.price) if r.price else None,
                    brand=r.brand,
                    rating_avg=float(r.rating_avg) if r.rating_avg else None,
                    discount_pct=float(r.discount_pct) if r.discount_pct else None,
                    reason=f"Top trending item in {r.category}" if r.category else "Top trending catalog item",
                    model_version="popularity_v1",
                    generated_at=None,
                )
                for i, r in enumerate(cold_rows)
            ]

    response = RecommendationResponse(
        user_id=user_id,
        recommendations=items,
        total=len(items),
        recommendation_type=rec_type,
        model_version=items[0].model_version if items else None,
    )

    await cache.set(cache_key, response.model_dump(), settings.REDIS_TTL_RECOMMENDATIONS)
    return response


@router.get("/{user_id}/similar", response_model=RecommendationResponse)
async def get_similar_users_recommendations(
    user_id: str,
    db: DBSession,
    cache: CacheClient,
    top_k: int = Query(default=10, ge=1, le=20),
):
    """
    Returns recommendations that are popular among peer shoppers in the same K-Means segment.
    """
    cache_key = f"recs:v2:similar:{user_id}:k{top_k}"
    cached = await cache.get(cache_key)
    if cached:
        return RecommendationResponse(**cached)

    # Find user's K-Means segment
    seg_result = await db.execute(
        text("SELECT cluster, segment_name FROM customer_segments WHERE user_id = :uid"),
        {"uid": user_id},
    )
    row = seg_result.fetchone()
    cluster = row.cluster if row else None
    segment_name = row.segment_name if row else None

    if cluster is None:
        return await get_recommendations(user_id, db, cache, top_k)

    # 1. Try precomputed ALS recommendations shared in cluster
    result = await db.execute(
        text("""
            SELECT p.product_id, p.name, p.category, p.price, p.brand,
                   p.rating_avg, p.discount_pct,
                   COUNT(r.product_id) AS score
            FROM recommendations r
            JOIN customer_segments cs ON r.user_id = cs.user_id
            JOIN products p ON r.product_id = p.product_id
            WHERE cs.cluster = :cluster
              AND r.user_id != :uid
            GROUP BY p.product_id, p.name, p.category, p.price, p.brand,
                     p.rating_avg, p.discount_pct
            ORDER BY score DESC
            LIMIT :k
        """),
        {"cluster": cluster, "uid": user_id, "k": top_k},
    )
    rows = result.fetchall()

    # 2. If recommendations table is empty, aggregate peer purchases in the same cluster
    if not rows:
        peer_tx_result = await db.execute(
            text("""
                SELECT p.product_id, p.name, p.category, p.price, p.brand,
                       p.rating_avg, p.discount_pct,
                       COUNT(*) AS peer_orders,
                       SUM(t.final_price) AS peer_spend
                FROM ecommerce_transactions t
                JOIN customer_segments cs ON t.user_id = cs.user_id
                JOIN products p ON t.product_id = p.product_id
                WHERE cs.cluster = :cluster
                  AND t.user_id != :uid
                  AND t.status = 'completed'
                GROUP BY p.product_id, p.name, p.category, p.price, p.brand,
                         p.rating_avg, p.discount_pct
                ORDER BY peer_orders DESC, peer_spend DESC
                LIMIT :k
            """),
            {"cluster": cluster, "uid": user_id, "k": top_k},
        )
        rows = [
            type(
                "PeerRecRow",
                (),
                {
                    "product_id": r.product_id,
                    "name": r.name,
                    "category": r.category,
                    "price": r.price,
                    "brand": r.brand,
                    "rating_avg": r.rating_avg,
                    "discount_pct": r.discount_pct,
                    "score": float(r.peer_orders or 0),
                },
            )()
            for r in peer_tx_result.fetchall()
        ]

    # 3. Fallback to global cold-start catalog popularity if cluster had no peer orders
    if not rows:
        return await get_recommendations(user_id, db, cache, top_k)

    reason_text = (
        f"Co-purchased by peers in Cluster {cluster} ({segment_name})"
        if segment_name
        else f"Co-purchased by shoppers in Cluster {cluster}"
    )

    items = [
        RecommendationItem(
            product_id=r.product_id,
            rank=i + 1,
            score=float(r.score),
            name=r.name,
            category=r.category,
            price=float(r.price) if r.price else None,
            brand=r.brand,
            rating_avg=float(r.rating_avg) if r.rating_avg else None,
            discount_pct=float(r.discount_pct) if r.discount_pct else None,
            reason=reason_text,
            model_version="segment_copurchase_v1",
            generated_at=None,
        )
        for i, r in enumerate(rows)
    ]

    response = RecommendationResponse(
        user_id=user_id,
        recommendations=items,
        total=len(items),
        recommendation_type="segment",
        model_version="segment_copurchase_v1",
    )
    await cache.set(cache_key, response.model_dump(), settings.REDIS_TTL_RECOMMENDATIONS)
    return response
