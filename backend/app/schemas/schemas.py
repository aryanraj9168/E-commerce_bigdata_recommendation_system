"""Pydantic v2 request/response schemas."""
from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from decimal import Decimal


# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────
class LoginRequest(BaseModel):
    email:    str
    password: str = Field(min_length=6)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    email:    str
    password: str = Field(min_length=8)
    role:     str = Field(default="user", pattern="^(admin|analyst|user)$")


class TokenResponse(BaseModel):
    access_token:  str
    refresh_token: str
    token_type:    str = "bearer"
    expires_in:    int
    user_id:       str
    role:          str


class RefreshRequest(BaseModel):
    refresh_token: str


# ─────────────────────────────────────────────
# USERS
# ─────────────────────────────────────────────
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id:              str
    username:             str
    email:                str
    role:                 str
    age:                  Optional[int]
    gender:               Optional[str]
    region:               Optional[str]
    country:              Optional[str]
    account_type:         Optional[str]
    is_premium:           Optional[bool]
    preferred_categories: Optional[str]
    total_purchases:      Optional[int]
    total_spend:          Optional[Decimal]
    created_at:           Optional[datetime]


class UserProfileResponse(UserResponse):
    segment_name: Optional[str] = None
    clv_tier:     Optional[str] = None


# ─────────────────────────────────────────────
# PRODUCTS
# ─────────────────────────────────────────────
class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id:     str
    name:           str
    category:       str
    subcategory:    Optional[str]
    brand:          Optional[str]
    price:          Decimal
    original_price: Optional[Decimal]
    discount_pct:   Optional[Decimal]
    stock_quantity: Optional[int]
    rating_avg:     Optional[Decimal]
    rating_count:   Optional[int]
    is_active:      Optional[bool]


class ProductListResponse(BaseModel):
    items:   List[ProductResponse]
    total:   int
    page:    int
    size:    int
    pages:   int


# ─────────────────────────────────────────────
# RECOMMENDATIONS
# ─────────────────────────────────────────────
class RecommendationItem(BaseModel):
    product_id:    str
    rank:          int
    score:         float
    name:          Optional[str]
    category:      Optional[str]
    price:         Optional[float]
    brand:         Optional[str]
    rating_avg:    Optional[float]
    discount_pct:  Optional[float]
    reason:        Optional[str] = None
    model_version: Optional[str]
    generated_at:  Optional[datetime]


class RecommendationResponse(BaseModel):
    user_id:         str
    recommendations: List[RecommendationItem]
    total:           int
    recommendation_type: str = "als"
    model_version:   Optional[str]


class SimilarProductsResponse(BaseModel):
    product_id:    str
    similar:       List[RecommendationItem]


# ─────────────────────────────────────────────
# ANALYTICS
# ─────────────────────────────────────────────
class KPIResponse(BaseModel):
    metric_name:  str
    metric_value: float
    metric_unit:  str
    computed_at:  Optional[str]


class OverviewResponse(BaseModel):
    kpis: List[KPIResponse]


class RevenueDataPoint(BaseModel):
    date:            Optional[str]
    period_label:    Optional[str]
    revenue:         float
    orders:          int
    avg_order_value: Optional[float]
    unique_customers: Optional[int]
    mom_growth_pct:  Optional[float] = None


class CategoryData(BaseModel):
    category:         str
    revenue:          float
    orders:           int
    avg_order_value:  float
    unique_customers: int
    revenue_share_pct: float


class TopProductData(BaseModel):
    product_id:      str
    name:            Optional[str]
    category:        Optional[str]
    brand:           Optional[str]
    price:           Optional[float]
    revenue:         float
    orders:          int
    units_sold:      Optional[int]
    unique_buyers:   Optional[int]
    rating_avg:      Optional[float]


class FunnelData(BaseModel):
    stage:               str
    count:               int
    conversion_from_prev: float
    stage_order:         int


# ─────────────────────────────────────────────
# SEGMENTS
# ─────────────────────────────────────────────
class SegmentSummaryResponse(BaseModel):
    cluster:               int
    segment_name:          Optional[str]
    description:           Optional[str]
    color:                 Optional[str]
    cluster_size:          int
    total_cluster_spend:   float
    avg_total_spend:       float
    avg_purchase_frequency: float
    avg_avg_order_value:   float
    avg_recency_days:      float


class CustomerSegmentResponse(BaseModel):
    user_id:            str
    cluster:            int
    segment_name:       Optional[str]
    total_spend:        float
    purchase_frequency: int
    avg_order_value:    float
    recency_days:       int


# ─────────────────────────────────────────────
# ML MODELS
# ─────────────────────────────────────────────
class MLModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    model_id:           str
    model_type:         str
    training_timestamp: Optional[datetime]
    rank:               Optional[int]
    max_iter:           Optional[int]
    reg_param:          Optional[float]
    alpha:              Optional[float]
    k:                  Optional[int]
    rmse:               Optional[float]
    precision_at_k:     Optional[float]
    recall_at_k:        Optional[float]
    map_at_k:           Optional[float]
    ndcg_at_k:          Optional[float]
    silhouette_score:   Optional[float]
    wssse:              Optional[float]
    training_records:   Optional[int]
    training_duration_s: Optional[float]
    status:             Optional[str]
    cluster_sizes:      Optional[str]
    segment_labels:     Optional[str]


# ─────────────────────────────────────────────
# PIPELINE
# ─────────────────────────────────────────────
class PipelineRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id:               int
    job_name:         str
    run_at:           Optional[datetime]
    status:           str
    total_records:    Optional[int]
    duration_seconds: Optional[float]
    error_message:    Optional[str]


# ─────────────────────────────────────────────
# STREAMING / REAL-TIME
# ─────────────────────────────────────────────
class StreamingMetrics(BaseModel):
    active_users:       int = 0
    active_sessions:    int = 0
    events_per_second:  float = 0.0
    revenue_per_minute: float = 0.0
    purchases_per_minute: float = 0.0
    total_events:       int = 0
    kafka_connected:    bool = False
    spark_streaming_connected: bool = False
    updated_at:         Optional[str] = None


class TrendingProduct(BaseModel):
    product_id:    str
    product_name:  Optional[str]
    category:      Optional[str]
    trend_score:   float
    event_count:   int
    purchase_count: int
    unique_users:  int
    window_start:  Optional[str]


class RecentPurchase(BaseModel):
    event_id:     Optional[str]
    user_id:      str
    product_id:   str
    product_name: Optional[str]
    category:     Optional[str]
    price:        Optional[float]
    revenue:      Optional[float]
    device:       Optional[str]
    region:       Optional[str]
    purchased_at: Optional[str]


class LiveEvent(BaseModel):
    event_id:    Optional[str]
    event_type:  str
    user_id:     str
    product_id:  Optional[str]
    product_name: Optional[str]
    category:    Optional[str]
    device:      Optional[str]
    region:      Optional[str]
    timestamp:   Optional[str]


# ─────────────────────────────────────────────
# SYSTEM
# ─────────────────────────────────────────────
class ServiceHealth(BaseModel):
    name:    str
    status:  str           # online | offline | degraded
    latency_ms: Optional[float] = None
    details: Optional[str] = None


class SystemHealthResponse(BaseModel):
    status:   str
    services: List[ServiceHealth]
    timestamp: str


class DataQualityReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    entity:             str
    raw_count:          Optional[int]
    valid_count:        Optional[int]
    rejected_count:     Optional[int]
    duplicates_removed: Optional[int]
    nulls_filled:       Optional[int]
    invalid_ids:        Optional[int]
    corrupt_timestamps: Optional[int]
    invalid_prices:     Optional[int]
    quality_score:      Optional[float]
    processed_at:       Optional[datetime]


# ─────────────────────────────────────────────
# PAGINATION
# ─────────────────────────────────────────────
class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page:  int
    size:  int
    pages: int
