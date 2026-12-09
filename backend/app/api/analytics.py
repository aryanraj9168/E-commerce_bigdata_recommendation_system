"""Analytics API endpoints — all backed by Redis cache."""
from typing import Optional, List
from fastapi import APIRouter, Query
from sqlalchemy import text

from app.schemas.schemas import (
    OverviewResponse, KPIResponse, RevenueDataPoint,
    CategoryData, TopProductData, FunnelData,
)
from app.dependencies import DBSession, CacheClient, AnalystUser
from app.core.config import get_settings

router  = APIRouter(prefix="/analytics", tags=["Analytics"])
settings = get_settings()


async def _query_list(db, sql: str, params: dict = {}) -> list:
    result = await db.execute(text(sql), params)
    return [dict(row._mapping) for row in result.fetchall()]


@router.get("/overview")
async def get_overview(db: DBSession, cache: CacheClient):
    """Top-level KPIs for the executive dashboard."""
    cached = await cache.get("analytics:overview")
    if cached:
        return cached

    rows = await _query_list(db, "SELECT * FROM analytics_kpis ORDER BY metric_name")
    kpis = [
        {"metric_name": r["metric_name"],
         "metric_value": float(r["metric_value"]),
         "metric_unit": r.get("metric_unit", ""),
         "computed_at": str(r.get("computed_at", ""))}
        for r in rows
    ]
    result = {"kpis": kpis}
    await cache.set("analytics:overview", result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/revenue/daily")
async def get_daily_revenue(
    db: DBSession, cache: CacheClient,
    days: int = Query(default=90, ge=7, le=365),
):
    cache_key = f"analytics:revenue:daily:{days}"
    cached = await cache.get(cache_key)
    if cached:
        return cached

    rows = await _query_list(db, f"""
        SELECT date, revenue, orders, avg_order_value, unique_customers,
               revenue_7d_avg, revenue_30d_avg
        FROM analytics_daily_revenue
        ORDER BY date DESC
        LIMIT {days}
    """)
    result = {"data": rows, "days": days}
    await cache.set(cache_key, result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/revenue/monthly")
async def get_monthly_revenue(db: DBSession, cache: CacheClient):
    cached = await cache.get("analytics:revenue:monthly")
    if cached:
        return cached

    rows = await _query_list(db, """
        SELECT period_label, revenue, orders, avg_order_value,
               unique_customers, mom_growth_pct
        FROM analytics_monthly_revenue
        ORDER BY year, month
    """)
    result = {"data": rows}
    await cache.set("analytics:revenue:monthly", result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/revenue/hourly")
async def get_hourly_revenue(db: DBSession, cache: CacheClient):
    cached = await cache.get("analytics:revenue:hourly")
    if cached:
        return cached

    rows = await _query_list(db, "SELECT hour, revenue, orders, avg_order_value FROM analytics_hourly_revenue ORDER BY hour")
    result = {"data": rows}
    await cache.set("analytics:revenue:hourly", result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/categories")
async def get_categories(db: DBSession, cache: CacheClient):
    cached = await cache.get("analytics:categories")
    if cached:
        return cached

    rows = await _query_list(db, """
        SELECT category, revenue, orders, avg_order_value,
               unique_customers, items_sold, revenue_share_pct
        FROM analytics_categories
        ORDER BY revenue DESC
    """)
    result = {"data": rows}
    await cache.set("analytics:categories", result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/products/top")
async def get_top_products(
    db: DBSession, cache: CacheClient,
    limit: int = Query(default=20, ge=5, le=100),
    category: Optional[str] = None,
):
    cache_key = f"analytics:products:top:{limit}:{category or 'all'}"
    cached = await cache.get(cache_key)
    if cached:
        return cached

    where = "WHERE category = :cat" if category else ""
    rows = await _query_list(db, f"""
        SELECT product_id, name, category, brand, price, revenue,
               orders, units_sold, unique_buyers, rating_avg, revenue_per_unit
        FROM analytics_top_products
        {where}
        ORDER BY revenue DESC
        LIMIT {limit}
    """, {"cat": category} if category else {})
    result = {"data": rows, "limit": limit}
    await cache.set(cache_key, result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/products/trending")
async def get_trending_products(db: DBSession, cache: CacheClient, limit: int = 20):
    cache_key = f"analytics:products:trending:{limit}"
    cached = await cache.get(cache_key)
    if cached:
        return cached

    rows = await _query_list(db, f"""
        SELECT pt.product_id, atp.name, atp.category, atp.brand,
               pt.recent_revenue, pt.recent_orders,
               pt.revenue_growth_pct, pt.order_growth_pct
        FROM analytics_product_trends pt
        LEFT JOIN analytics_top_products atp ON pt.product_id = atp.product_id
        ORDER BY pt.revenue_growth_pct DESC
        LIMIT {limit}
    """)
    result = {"data": rows}
    await cache.set(cache_key, result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/funnel")
async def get_funnel(db: DBSession, cache: CacheClient):
    cached = await cache.get("analytics:funnel")
    if cached:
        return cached

    rows = await _query_list(db, "SELECT * FROM analytics_funnel ORDER BY stage_order")
    result = {"data": rows}
    await cache.set("analytics:funnel", result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/devices")
async def get_devices(db: DBSession, cache: CacheClient):
    rows = await _query_list(db, "SELECT * FROM analytics_devices ORDER BY revenue DESC")
    return {"data": rows}


@router.get("/regions")
async def get_regions(db: DBSession, cache: CacheClient):
    rows = await _query_list(db, "SELECT * FROM analytics_regions ORDER BY revenue DESC")
    return {"data": rows}


@router.get("/clv")
async def get_clv_tiers(db: DBSession, cache: CacheClient):
    cached = await cache.get("analytics:clv")
    if cached:
        return cached

    rows = await _query_list(db, "SELECT * FROM analytics_clv_tiers ORDER BY avg_clv DESC")
    result = {"data": rows}
    await cache.set("analytics:clv", result, settings.REDIS_TTL_ANALYTICS)
    return result


@router.get("/payments")
async def get_payments(db: DBSession, cache: CacheClient):
    rows = await _query_list(db, "SELECT * FROM analytics_payments ORDER BY revenue DESC")
    return {"data": rows}


@router.get("/referrers")
async def get_referrers(db: DBSession, cache: CacheClient):
    rows = await _query_list(db, "SELECT * FROM analytics_referrers ORDER BY revenue DESC")
    return {"data": rows}


@router.get("/discount-impact")
async def get_discount_impact(db: DBSession, cache: CacheClient):
    rows = await _query_list(db, "SELECT * FROM analytics_discount_impact ORDER BY has_discount")
    return {"data": rows}


@router.get("/quality")
async def get_data_quality(db: DBSession, cache: CacheClient):
    """Latest data quality report from the cleaning pipeline."""
    cached = await cache.get("analytics:quality")
    if cached:
        return cached

    rows = await _query_list(db, """
        SELECT entity, raw_count, valid_count, rejected_count,
               duplicates_removed, nulls_filled, invalid_ids,
               corrupt_timestamps, invalid_prices, quality_score, processed_at
        FROM (
            SELECT entity, raw_count, valid_count, rejected_count,
                   duplicates_removed, nulls_filled, invalid_ids,
                   corrupt_timestamps, invalid_prices, quality_score, processed_at,
                   ROW_NUMBER() OVER (PARTITION BY entity ORDER BY processed_at DESC) as rn
            FROM data_quality_reports
        ) sub
        WHERE rn = 1
        ORDER BY entity
    """)

    overall_score = (
        sum(float(r.get("quality_score") or 0) for r in rows) / len(rows)
        if rows else 0.0
    )
    result = {
        "entities":      rows,
        "overall_score": round(overall_score, 2),
        "entity_count":  len(rows),
    }
    await cache.set("analytics:quality", result, settings.REDIS_TTL_ANALYTICS)
    return result
