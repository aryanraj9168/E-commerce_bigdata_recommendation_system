"""SQLAlchemy ORM models matching the database schema."""
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Column, String, Integer, BigInteger, Boolean,
    Numeric, Text, DateTime, func
)
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.db.database import Base


class User(Base):
    __tablename__ = "users"
    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id          = Column(String(20), unique=True, nullable=False, index=True)
    username         = Column(String(100), nullable=False)
    email            = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password  = Column(String(255), nullable=False)
    role             = Column(String(20), nullable=False, default="user")
    age              = Column(Integer)
    gender           = Column(String(30))
    location         = Column(String(100))
    country          = Column(String(100))
    region           = Column(String(100))
    account_type     = Column(String(20), default="free")
    is_premium       = Column(Boolean, default=False)
    preferred_categories = Column(Text)
    device_preference    = Column(String(20))
    total_purchases  = Column(Integer, default=0)
    total_spend      = Column(Numeric(12, 2), default=0)
    is_active        = Column(Boolean, default=True)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    updated_at       = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Product(Base):
    __tablename__ = "products"
    id             = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id     = Column(String(20), unique=True, nullable=False, index=True)
    name           = Column(String(255), nullable=False)
    description    = Column(Text)
    category       = Column(String(100), nullable=False, index=True)
    subcategory    = Column(String(100))
    brand          = Column(String(100))
    price          = Column(Numeric(10, 2), nullable=False)
    original_price = Column(Numeric(10, 2))
    discount_pct   = Column(Numeric(5, 2), default=0)
    stock_quantity = Column(Integer, default=0)
    rating_avg     = Column(Numeric(3, 1), default=0)
    rating_count   = Column(Integer, default=0)
    is_active      = Column(Boolean, default=True)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())
    updated_at     = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Recommendation(Base):
    __tablename__ = "recommendations"
    id            = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id       = Column(String(20), nullable=False, index=True)
    product_id    = Column(String(20), nullable=False)
    rank          = Column(Integer, nullable=False)
    score         = Column(Numeric(10, 6), nullable=False)
    name          = Column(String(255))
    category      = Column(String(100))
    price         = Column(Numeric(10, 2))
    brand         = Column(String(100))
    rating_avg    = Column(Numeric(3, 1))
    discount_pct  = Column(Numeric(5, 2))
    model_version = Column(String(50), default="als_v1")
    generated_at  = Column(DateTime(timezone=True), server_default=func.now())


class CustomerSegment(Base):
    __tablename__ = "customer_segments"
    id                 = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id            = Column(String(20), nullable=False, unique=True, index=True)
    cluster            = Column(Integer, nullable=False, index=True)
    segment_name       = Column(String(100))
    total_spend        = Column(Numeric(12, 2), default=0)
    purchase_frequency = Column(Integer, default=0)
    avg_order_value    = Column(Numeric(10, 2), default=0)
    recency_days       = Column(Integer, default=365)
    category_diversity = Column(Integer, default=0)
    num_sessions       = Column(Integer, default=0)
    num_views          = Column(Integer, default=0)
    num_carts          = Column(Integer, default=0)
    avg_rating_given   = Column(Numeric(3, 2), default=3.0)
    return_rate        = Column(Numeric(5, 4), default=0.0)
    assigned_at        = Column(DateTime(timezone=True), server_default=func.now())


class SegmentSummary(Base):
    __tablename__ = "segment_summary"
    id                     = Column(BigInteger, primary_key=True, autoincrement=True)
    cluster                = Column(Integer, unique=True, nullable=False)
    segment_name           = Column(String(100))
    description            = Column(Text)
    color                  = Column(String(10))
    cluster_size           = Column(Integer, default=0)
    total_cluster_spend    = Column(Numeric(15, 2), default=0)
    avg_total_spend        = Column(Numeric(12, 2), default=0)
    avg_purchase_frequency = Column(Numeric(8, 2), default=0)
    avg_avg_order_value    = Column(Numeric(10, 2), default=0)
    avg_recency_days       = Column(Numeric(8, 2), default=0)
    avg_category_diversity = Column(Numeric(8, 2), default=0)
    avg_num_sessions       = Column(Numeric(10, 2), default=0)
    generated_at           = Column(DateTime(timezone=True), server_default=func.now())


class MLModel(Base):
    __tablename__ = "ml_models"
    id                  = Column(BigInteger, primary_key=True, autoincrement=True)
    model_id            = Column(String(100), unique=True, nullable=False)
    model_type          = Column(String(50), nullable=False)
    training_timestamp  = Column(DateTime(timezone=True), server_default=func.now())
    dataset_version     = Column(String(50))
    rank                = Column(Integer)
    max_iter            = Column(Integer)
    reg_param           = Column(Numeric(8, 4))
    alpha               = Column(Numeric(8, 4))
    k                   = Column(Integer)
    rmse                = Column(Numeric(10, 6))
    precision_at_k      = Column(Numeric(8, 6))
    recall_at_k         = Column(Numeric(8, 6))
    map_at_k            = Column(Numeric(8, 6))
    ndcg_at_k           = Column(Numeric(8, 6))
    silhouette_score    = Column(Numeric(8, 6))
    wssse               = Column(Numeric(15, 4))
    training_records    = Column(BigInteger)
    training_duration_s = Column(Numeric(10, 2))
    top_k               = Column(Integer)
    elbow_results       = Column(Text)
    cluster_sizes       = Column(Text)
    segment_labels      = Column(Text)
    model_path          = Column(String(500))
    status              = Column(String(20), default="active")
    created_at          = Column(DateTime(timezone=True), server_default=func.now())


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"
    id               = Column(BigInteger, primary_key=True, autoincrement=True)
    job_name         = Column(String(100), nullable=False, index=True)
    run_at           = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    details          = Column(Text)
    status           = Column(String(20), nullable=False, default="running")
    total_records    = Column(BigInteger)
    duration_seconds = Column(Numeric(10, 2))
    error_message    = Column(Text)


class DataQualityReport(Base):
    __tablename__ = "data_quality_reports"
    id                 = Column(BigInteger, primary_key=True, autoincrement=True)
    entity             = Column(String(100), nullable=False)
    raw_count          = Column(BigInteger)
    valid_count        = Column(BigInteger)
    rejected_count     = Column(BigInteger)
    duplicates_removed = Column(BigInteger)
    nulls_filled       = Column(BigInteger)
    invalid_ids        = Column(BigInteger)
    corrupt_timestamps = Column(BigInteger)
    invalid_prices     = Column(BigInteger)
    outliers_capped    = Column(BigInteger)
    quality_score      = Column(Numeric(6, 2))
    processed_at       = Column(DateTime(timezone=True), server_default=func.now())
