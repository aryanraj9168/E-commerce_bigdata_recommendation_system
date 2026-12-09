"""Product endpoints with search and pagination."""
from typing import Optional
from fastapi import APIRouter, Query
from sqlalchemy import select, text

from app.models.models import Product
from app.schemas.schemas import ProductResponse, ProductListResponse
from app.dependencies import DBSession, CacheClient, CurrentUser
from app.core.exceptions import NotFoundError

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=ProductListResponse)
async def list_products(
    db: DBSession,
    cache: CacheClient,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=5, le=100),
    category: Optional[str] = None,
    search:   Optional[str] = None,
    sort_by:  str = Query(default="rating_avg", pattern="^(price|rating_avg|rating_count|discount_pct)$"),
    order:    str = Query(default="desc", pattern="^(asc|desc)$"),
):
    cache_key = f"products:list:{page}:{size}:{category}:{search}:{sort_by}:{order}"
    cached = await cache.get(cache_key)
    if cached:
        return ProductListResponse(**cached)

    conditions = ["(is_active = TRUE OR is_active = 1)"]
    params: dict = {"size": size, "offset": (page - 1) * size}

    if category:
        conditions.append("category = :category")
        params["category"] = category
    if search:
        conditions.append("LOWER(name) LIKE :search")
        params["search"] = f"%{search.lower()}%"

    where = "WHERE " + " AND ".join(conditions)

    result = await db.execute(text(f"""
        SELECT product_id, name, category, subcategory, brand, price,
               original_price, discount_pct, stock_quantity, rating_avg, rating_count, is_active
        FROM products
        {where}
        ORDER BY {sort_by} {order.upper()}
        LIMIT :size OFFSET :offset
    """), params)
    rows = [dict(r._mapping) for r in result.fetchall()]

    total_result = await db.execute(text(f"SELECT COUNT(*) FROM products {where}"), {k: v for k, v in params.items() if k not in ("size", "offset")})
    total = total_result.scalar() or 0

    out = ProductListResponse(
        items=rows, total=total, page=page, size=size, pages=-(-total // size)
    )
    await cache.set(cache_key, out.model_dump(), 600)
    return out


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str, db: DBSession, cache: CacheClient):
    cache_key = f"product:{product_id}"
    cached = await cache.get(cache_key)
    if cached:
        return ProductResponse(**cached)

    result = await db.execute(select(Product).where(Product.product_id == product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise NotFoundError(f"Product {product_id} not found")

    out = ProductResponse.model_validate(product)
    await cache.set(cache_key, out.model_dump(), 3600)
    return out


@router.get("/categories/list")
async def get_categories(db: DBSession, cache: CacheClient):
    cached = await cache.get("products:categories")
    if cached:
        return cached

    result = await db.execute(text("SELECT DISTINCT category FROM products ORDER BY category"))
    categories = [r.category for r in result.fetchall()]
    out = {"categories": categories}
    await cache.set("products:categories", out, 3600)
    return out
