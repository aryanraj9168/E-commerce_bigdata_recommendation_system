-- =============================================================================
-- E-Commerce Big Data Platform - Database Schema
-- Migration 001: Initial Schema
-- =============================================================================

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- =============================================================================
-- USERS
-- =============================================================================
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         VARCHAR(20) UNIQUE NOT NULL,         -- matches generator ID e.g. U0000001
    username        VARCHAR(100) NOT NULL,
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL DEFAULT 'user', -- admin | analyst | user
    age             INTEGER,
    gender          VARCHAR(30),
    location        VARCHAR(100),
    country         VARCHAR(100),
    region          VARCHAR(100),
    account_type    VARCHAR(20) DEFAULT 'free',
    is_premium      BOOLEAN DEFAULT FALSE,
    preferred_categories TEXT,
    device_preference    VARCHAR(20),
    total_purchases INTEGER DEFAULT 0,
    total_spend     DECIMAL(12, 2) DEFAULT 0.00,
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email      ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_user_id    ON users(user_id);
CREATE INDEX IF NOT EXISTS idx_users_role       ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_region     ON users(region);

-- =============================================================================
-- PRODUCTS
-- =============================================================================
CREATE TABLE IF NOT EXISTS products (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id      VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    category        VARCHAR(100) NOT NULL,
    subcategory     VARCHAR(100),
    brand           VARCHAR(100),
    price           DECIMAL(10, 2) NOT NULL,
    original_price  DECIMAL(10, 2),
    discount_pct    DECIMAL(5, 2) DEFAULT 0.0,
    stock_quantity  INTEGER DEFAULT 0,
    rating_avg      DECIMAL(3, 1) DEFAULT 0.0,
    rating_count    INTEGER DEFAULT 0,
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_products_product_id ON products(product_id);
CREATE INDEX IF NOT EXISTS idx_products_category   ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_price      ON products(price);
CREATE INDEX IF NOT EXISTS idx_products_rating     ON products(rating_avg DESC);
CREATE INDEX IF NOT EXISTS idx_products_name_trgm  ON products USING gin(name gin_trgm_ops);

-- =============================================================================
-- RECOMMENDATIONS
-- =============================================================================
CREATE TABLE IF NOT EXISTS recommendations (
    id              BIGSERIAL PRIMARY KEY,
    user_id         VARCHAR(20) NOT NULL,
    product_id      VARCHAR(20) NOT NULL,
    rank            INTEGER NOT NULL,
    score           DECIMAL(10, 6) NOT NULL,
    name            VARCHAR(255),
    category        VARCHAR(100),
    price           DECIMAL(10, 2),
    brand           VARCHAR(100),
    rating_avg      DECIMAL(3, 1),
    discount_pct    DECIMAL(5, 2),
    model_version   VARCHAR(50) DEFAULT 'als_v1',
    generated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, product_id, model_version)
);

CREATE INDEX IF NOT EXISTS idx_recs_user_id      ON recommendations(user_id, rank);
CREATE INDEX IF NOT EXISTS idx_recs_product_id   ON recommendations(product_id);
CREATE INDEX IF NOT EXISTS idx_recs_model_ver    ON recommendations(model_version);
CREATE INDEX IF NOT EXISTS idx_recs_generated_at ON recommendations(generated_at DESC);

-- =============================================================================
-- COLD START (POPULARITY FALLBACK)
-- =============================================================================
CREATE TABLE IF NOT EXISTS cold_start_recommendations (
    id               BIGSERIAL PRIMARY KEY,
    product_id       VARCHAR(20) NOT NULL,
    name             VARCHAR(255),
    category         VARCHAR(100),
    price            DECIMAL(10, 2),
    brand            VARCHAR(100),
    rating_avg       DECIMAL(3, 1),
    discount_pct     DECIMAL(5, 2),
    purchase_count   INTEGER DEFAULT 0,
    revenue          DECIMAL(12, 2) DEFAULT 0.00,
    popularity_score DECIMAL(12, 4) DEFAULT 0.0,
    recommendation_type VARCHAR(50) DEFAULT 'popularity',
    generated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cold_start_score ON cold_start_recommendations(popularity_score DESC);

-- =============================================================================
-- CUSTOMER SEGMENTS
-- =============================================================================
CREATE TABLE IF NOT EXISTS customer_segments (
    id                  BIGSERIAL PRIMARY KEY,
    user_id             VARCHAR(20) NOT NULL UNIQUE,
    cluster             INTEGER NOT NULL,
    segment_name        VARCHAR(100),
    total_spend         DECIMAL(12, 2) DEFAULT 0.00,
    purchase_frequency  INTEGER DEFAULT 0,
    avg_order_value     DECIMAL(10, 2) DEFAULT 0.00,
    recency_days        INTEGER DEFAULT 365,
    category_diversity  INTEGER DEFAULT 0,
    num_sessions        INTEGER DEFAULT 0,
    num_views           INTEGER DEFAULT 0,
    num_carts           INTEGER DEFAULT 0,
    avg_rating_given    DECIMAL(3, 2) DEFAULT 3.00,
    return_rate         DECIMAL(5, 4) DEFAULT 0.0,
    assigned_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_segments_user_id ON customer_segments(user_id);
CREATE INDEX IF NOT EXISTS idx_segments_cluster ON customer_segments(cluster);

-- =============================================================================
-- SEGMENT SUMMARY (one row per cluster)
-- =============================================================================
CREATE TABLE IF NOT EXISTS segment_summary (
    id                      BIGSERIAL PRIMARY KEY,
    cluster                 INTEGER NOT NULL UNIQUE,
    segment_name            VARCHAR(100),
    description             TEXT,
    color                   VARCHAR(10),
    cluster_size            INTEGER DEFAULT 0,
    total_cluster_spend     DECIMAL(15, 2) DEFAULT 0.00,
    avg_total_spend         DECIMAL(12, 2) DEFAULT 0.00,
    avg_purchase_frequency  DECIMAL(8, 2) DEFAULT 0.00,
    avg_avg_order_value     DECIMAL(10, 2) DEFAULT 0.00,
    avg_recency_days        DECIMAL(8, 2) DEFAULT 0.00,
    avg_category_diversity  DECIMAL(8, 2) DEFAULT 0.00,
    avg_num_sessions        DECIMAL(10, 2) DEFAULT 0.00,
    generated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- ML MODELS REGISTRY
-- =============================================================================
CREATE TABLE IF NOT EXISTS ml_models (
    id                  BIGSERIAL PRIMARY KEY,
    model_id            VARCHAR(100) UNIQUE NOT NULL,
    model_type          VARCHAR(50) NOT NULL,          -- ALS | KMeans
    training_timestamp  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    dataset_version     VARCHAR(50),
    -- ALS params
    rank                INTEGER,
    max_iter            INTEGER,
    reg_param           DECIMAL(8, 4),
    alpha               DECIMAL(8, 4),
    -- KMeans params
    k                   INTEGER,
    -- Metrics
    rmse                DECIMAL(10, 6),
    precision_at_k      DECIMAL(8, 6),
    recall_at_k         DECIMAL(8, 6),
    map_at_k            DECIMAL(8, 6),
    ndcg_at_k           DECIMAL(8, 6),
    silhouette_score    DECIMAL(8, 6),
    wssse               DECIMAL(15, 4),
    -- Metadata
    training_records    BIGINT,
    training_duration_s DECIMAL(10, 2),
    top_k               INTEGER,
    elbow_results       TEXT,
    cluster_sizes       TEXT,
    segment_labels      TEXT,
    model_path          VARCHAR(500),
    status              VARCHAR(20) DEFAULT 'active',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ml_models_type   ON ml_models(model_type);
CREATE INDEX IF NOT EXISTS idx_ml_models_status ON ml_models(status);

-- =============================================================================
-- ML EVALUATION RESULTS
-- =============================================================================
CREATE TABLE IF NOT EXISTS ml_evaluation_results (
    id              BIGSERIAL PRIMARY KEY,
    model_id        VARCHAR(100),
    k               INTEGER,
    rmse            DECIMAL(10, 6),
    evaluated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- ANALYTICS TABLES (populated by Spark analytics job)
-- =============================================================================
CREATE TABLE IF NOT EXISTS analytics_kpis (
    id           BIGSERIAL PRIMARY KEY,
    metric_name  VARCHAR(100) NOT NULL,
    metric_value DECIMAL(20, 4) NOT NULL,
    metric_unit  VARCHAR(50),
    computed_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_kpis_name ON analytics_kpis(metric_name);

CREATE TABLE IF NOT EXISTS analytics_daily_revenue (
    id              BIGSERIAL PRIMARY KEY,
    year            INTEGER,
    month           INTEGER,
    day             INTEGER,
    event_date      VARCHAR(20),
    date            DATE,
    revenue         DECIMAL(15, 2),
    orders          INTEGER,
    avg_order_value DECIMAL(10, 2),
    unique_customers INTEGER,
    items_sold      INTEGER,
    revenue_7d_avg  DECIMAL(15, 2),
    revenue_30d_avg DECIMAL(15, 2),
    orders_7d_avg   DECIMAL(10, 2)
);
CREATE INDEX IF NOT EXISTS idx_daily_rev_date ON analytics_daily_revenue(date DESC);

CREATE TABLE IF NOT EXISTS analytics_monthly_revenue (
    id              BIGSERIAL PRIMARY KEY,
    year            INTEGER,
    month           INTEGER,
    period_label    VARCHAR(10),
    revenue         DECIMAL(15, 2),
    orders          INTEGER,
    avg_order_value DECIMAL(10, 2),
    unique_customers INTEGER,
    prev_revenue    DECIMAL(15, 2),
    mom_growth_pct  DECIMAL(8, 4)
);

CREATE TABLE IF NOT EXISTS analytics_hourly_revenue (
    id              BIGSERIAL PRIMARY KEY,
    hour            INTEGER UNIQUE,
    revenue         DECIMAL(15, 2),
    orders          INTEGER,
    avg_order_value DECIMAL(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_dow_revenue (
    id           BIGSERIAL PRIMARY KEY,
    dow_num      INTEGER UNIQUE,
    day_name     VARCHAR(20),
    revenue      DECIMAL(15, 2),
    orders       INTEGER
);

CREATE TABLE IF NOT EXISTS analytics_categories (
    id               BIGSERIAL PRIMARY KEY,
    category         VARCHAR(100) UNIQUE NOT NULL,
    revenue          DECIMAL(15, 2),
    orders           INTEGER,
    avg_order_value  DECIMAL(10, 2),
    unique_customers INTEGER,
    items_sold       INTEGER,
    avg_discount     DECIMAL(8, 2),
    revenue_share_pct DECIMAL(6, 4)
);

CREATE TABLE IF NOT EXISTS analytics_top_products (
    id               BIGSERIAL PRIMARY KEY,
    product_id       VARCHAR(20) NOT NULL,
    name             VARCHAR(255),
    category         VARCHAR(100),
    brand            VARCHAR(100),
    price            DECIMAL(10, 2),
    rating_avg       DECIMAL(3, 1),
    revenue          DECIMAL(15, 2),
    orders           INTEGER,
    units_sold       INTEGER,
    avg_sale_price   DECIMAL(10, 2),
    avg_discount     DECIMAL(8, 2),
    unique_buyers    INTEGER,
    revenue_per_unit DECIMAL(10, 2)
);
CREATE INDEX IF NOT EXISTS idx_top_products_revenue ON analytics_top_products(revenue DESC);

CREATE TABLE IF NOT EXISTS analytics_product_trends (
    id                  BIGSERIAL PRIMARY KEY,
    product_id          VARCHAR(20),
    recent_revenue      DECIMAL(15, 2),
    recent_orders       INTEGER,
    prev_revenue        DECIMAL(15, 2),
    prev_orders         INTEGER,
    revenue_growth_pct  DECIMAL(10, 4),
    order_growth_pct    DECIMAL(10, 4)
);

CREATE TABLE IF NOT EXISTS analytics_devices (
    id               BIGSERIAL PRIMARY KEY,
    device           VARCHAR(50) UNIQUE,
    revenue          DECIMAL(15, 2),
    orders           INTEGER,
    avg_order_value  DECIMAL(10, 2),
    unique_customers INTEGER
);

CREATE TABLE IF NOT EXISTS analytics_regions (
    id                BIGSERIAL PRIMARY KEY,
    region            VARCHAR(100) UNIQUE,
    revenue           DECIMAL(15, 2),
    orders            INTEGER,
    avg_order_value   DECIMAL(10, 2),
    unique_customers  INTEGER,
    revenue_share_pct DECIMAL(6, 4)
);

CREATE TABLE IF NOT EXISTS analytics_funnel (
    id                    BIGSERIAL PRIMARY KEY,
    stage                 VARCHAR(50),
    count                 BIGINT,
    conversion_from_prev  DECIMAL(8, 4),
    stage_order           INTEGER
);

CREATE TABLE IF NOT EXISTS analytics_reviews (
    id              BIGSERIAL PRIMARY KEY,
    product_id      VARCHAR(20),
    name            VARCHAR(255),
    category        VARCHAR(100),
    avg_rating      DECIMAL(3, 2),
    review_count    INTEGER,
    positive_reviews INTEGER,
    negative_reviews INTEGER,
    neutral_reviews  INTEGER,
    positive_rate   DECIMAL(5, 4)
);

CREATE TABLE IF NOT EXISTS analytics_clv_tiers (
    id             BIGSERIAL PRIMARY KEY,
    clv_tier       VARCHAR(20),
    customer_count INTEGER,
    avg_clv        DECIMAL(12, 2),
    total_spend    DECIMAL(15, 2),
    avg_purchases  DECIMAL(8, 2)
);

CREATE TABLE IF NOT EXISTS analytics_payments (
    id              BIGSERIAL PRIMARY KEY,
    payment_method  VARCHAR(50),
    revenue         DECIMAL(15, 2),
    orders          INTEGER,
    avg_order_value DECIMAL(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_referrers (
    id              BIGSERIAL PRIMARY KEY,
    referrer        VARCHAR(100),
    revenue         DECIMAL(15, 2),
    orders          INTEGER,
    avg_order_value DECIMAL(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_discount_impact (
    id                  BIGSERIAL PRIMARY KEY,
    has_discount        VARCHAR(5),
    orders              INTEGER,
    revenue             DECIMAL(15, 2),
    avg_order_value     DECIMAL(10, 2),
    avg_discount_amount DECIMAL(10, 2)
);

-- =============================================================================
-- DATA QUALITY REPORTS
-- =============================================================================
CREATE TABLE IF NOT EXISTS data_quality_reports (
    id                  BIGSERIAL PRIMARY KEY,
    entity              VARCHAR(100) NOT NULL,
    raw_count           BIGINT,
    valid_count         BIGINT,
    rejected_count      BIGINT,
    duplicates_removed  BIGINT,
    nulls_filled        BIGINT,
    invalid_ids         BIGINT,
    corrupt_timestamps  BIGINT,
    invalid_prices      BIGINT,
    outliers_capped     BIGINT,
    quality_score       DECIMAL(6, 2),
    processed_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- =============================================================================
-- PIPELINE RUNS (Spark job audit log)
-- =============================================================================
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id               BIGSERIAL PRIMARY KEY,
    job_name         VARCHAR(100) NOT NULL,
    run_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    details          TEXT,
    status           VARCHAR(20) NOT NULL DEFAULT 'running',
    total_records    BIGINT,
    duration_seconds DECIMAL(10, 2),
    error_message    TEXT
);
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_job    ON pipeline_runs(job_name);
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_run_at ON pipeline_runs(run_at DESC);

-- =============================================================================
-- STREAMING REAL-TIME PURCHASES (written by Spark Streaming)
-- =============================================================================
CREATE TABLE IF NOT EXISTS streaming_purchases (
    id           BIGSERIAL PRIMARY KEY,
    event_id     VARCHAR(30),
    user_id      VARCHAR(20),
    product_id   VARCHAR(20),
    product_name VARCHAR(255),
    category     VARCHAR(100),
    price        DECIMAL(10, 2),
    quantity     INTEGER,
    revenue      DECIMAL(10, 2),
    device       VARCHAR(20),
    region       VARCHAR(100),
    payment_method VARCHAR(50),
    purchased_at TIMESTAMPTZ,
    inserted_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_stream_purch_at ON streaming_purchases(purchased_at DESC);

-- =============================================================================
-- SYSTEM CONFIG (key-value store for application settings)
-- =============================================================================
CREATE TABLE IF NOT EXISTS system_config (
    key         VARCHAR(100) PRIMARY KEY,
    value       TEXT NOT NULL,
    description VARCHAR(500),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Default config entries
INSERT INTO system_config(key, value, description) VALUES
    ('als_model_version',       'als_v1',  'Active ALS model version'),
    ('kmeans_model_version',    'kmeans_v1','Active K-Means model version'),
    ('recommendation_top_k',    '10',       'Default number of recommendations'),
    ('trending_window_minutes', '10',       'Trending products sliding window (minutes)'),
    ('cache_ttl_seconds',       '3600',     'Default cache TTL in seconds'),
    ('pipeline_last_run',       'never',    'Timestamp of last full pipeline run')
ON CONFLICT (key) DO NOTHING;

-- =============================================================================
-- SEED ADMIN USER (default credentials — change in production)
-- =============================================================================
-- Password: Admin@BigData2024  (bcrypt hash generated below)
-- Hash generated with: bcrypt.hashpw(b"Admin@BigData2024", bcrypt.gensalt(12))
INSERT INTO users (user_id, username, email, hashed_password, role, is_active)
VALUES (
    'U0000000',
    'admin',
    'admin@bigdata.local',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/NM.8EFTkKF8VDf7iK',
    'admin',
    TRUE
)
ON CONFLICT (email) DO NOTHING;

INSERT INTO users (user_id, username, email, hashed_password, role, is_active)
VALUES (
    'U0000001',
    'analyst',
    'analyst@bigdata.local',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/NM.8EFTkKF8VDf7iK',
    'analyst',
    TRUE
)
ON CONFLICT (email) DO NOTHING;
