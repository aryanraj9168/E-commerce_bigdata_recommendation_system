"""
Database schema initializer for SQLite / local development.
Creates all necessary tables and indexes for the E-Commerce Big Data Platform.
"""
import sqlite3
import os
import bcrypt

SCHEMA_SQL = """
-- =============================================================================
-- USERS
-- =============================================================================
CREATE TABLE IF NOT EXISTS users (
    id                   TEXT PRIMARY KEY,
    user_id              VARCHAR(20) UNIQUE NOT NULL,
    username             VARCHAR(100) NOT NULL,
    email                VARCHAR(255) UNIQUE NOT NULL,
    hashed_password      VARCHAR(255) NOT NULL,
    role                 VARCHAR(20) NOT NULL DEFAULT 'user',
    age                  INTEGER,
    gender               VARCHAR(30),
    location             VARCHAR(100),
    country              VARCHAR(100),
    region               VARCHAR(100),
    account_type         VARCHAR(20) DEFAULT 'free',
    is_premium           BOOLEAN DEFAULT 0,
    preferred_categories TEXT,
    device_preference     VARCHAR(20),
    total_purchases      INTEGER DEFAULT 0,
    total_spend          NUMERIC(12, 2) DEFAULT 0.00,
    is_active            BOOLEAN DEFAULT 1,
    created_at           DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at           DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_users_email   ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_user_id ON users(user_id);
CREATE INDEX IF NOT EXISTS idx_users_role    ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_region  ON users(region);

-- =============================================================================
-- PRODUCTS
-- =============================================================================
CREATE TABLE IF NOT EXISTS products (
    id              TEXT PRIMARY KEY,
    product_id      VARCHAR(20) UNIQUE NOT NULL,
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    category        VARCHAR(100) NOT NULL,
    subcategory     VARCHAR(100),
    brand           VARCHAR(100),
    price           NUMERIC(10, 2) NOT NULL,
    original_price  NUMERIC(10, 2),
    discount_pct    NUMERIC(5, 2) DEFAULT 0.0,
    stock_quantity  INTEGER DEFAULT 0,
    rating_avg      NUMERIC(3, 1) DEFAULT 0.0,
    rating_count    INTEGER DEFAULT 0,
    is_active       BOOLEAN DEFAULT 1,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_products_product_id ON products(product_id);
CREATE INDEX IF NOT EXISTS idx_products_category   ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_price      ON products(price);
CREATE INDEX IF NOT EXISTS idx_products_rating     ON products(rating_avg DESC);

-- =============================================================================
-- RECOMMENDATIONS
-- =============================================================================
CREATE TABLE IF NOT EXISTS recommendations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         VARCHAR(20) NOT NULL,
    product_id      VARCHAR(20) NOT NULL,
    rank            INTEGER NOT NULL,
    score           NUMERIC(10, 6) NOT NULL,
    name            VARCHAR(255),
    category        VARCHAR(100),
    price           NUMERIC(10, 2),
    brand           VARCHAR(100),
    rating_avg      NUMERIC(3, 1),
    discount_pct    NUMERIC(5, 2),
    model_version   VARCHAR(50) DEFAULT 'als_v1',
    generated_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, product_id, model_version)
);

CREATE INDEX IF NOT EXISTS idx_recs_user_id ON recommendations(user_id, rank);
CREATE INDEX IF NOT EXISTS idx_recs_product_id ON recommendations(product_id);

-- =============================================================================
-- COLD START RECOMMENDATIONS
-- =============================================================================
CREATE TABLE IF NOT EXISTS cold_start_recommendations (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id          VARCHAR(20) NOT NULL,
    name                VARCHAR(255),
    category            VARCHAR(100),
    price               NUMERIC(10, 2),
    brand               VARCHAR(100),
    rating_avg          NUMERIC(3, 1),
    discount_pct        NUMERIC(5, 2),
    purchase_count      INTEGER DEFAULT 0,
    revenue             NUMERIC(12, 2) DEFAULT 0.00,
    popularity_score    NUMERIC(12, 4) DEFAULT 0.0,
    recommendation_type VARCHAR(50) DEFAULT 'popularity',
    generated_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- CUSTOMER SEGMENTS
-- =============================================================================
CREATE TABLE IF NOT EXISTS customer_segments (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             VARCHAR(20) NOT NULL UNIQUE,
    cluster             INTEGER NOT NULL,
    segment_name        VARCHAR(100),
    total_spend         NUMERIC(12, 2) DEFAULT 0.00,
    purchase_frequency  INTEGER DEFAULT 0,
    avg_order_value     NUMERIC(10, 2) DEFAULT 0.00,
    recency_days        INTEGER DEFAULT 365,
    category_diversity  INTEGER DEFAULT 0,
    num_sessions        INTEGER DEFAULT 0,
    num_views           INTEGER DEFAULT 0,
    num_carts           INTEGER DEFAULT 0,
    avg_rating_given    NUMERIC(3, 2) DEFAULT 3.00,
    return_rate         NUMERIC(5, 4) DEFAULT 0.0,
    assigned_at         DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_segments_user_id ON customer_segments(user_id);
CREATE INDEX IF NOT EXISTS idx_segments_cluster ON customer_segments(cluster);

-- =============================================================================
-- SEGMENT SUMMARY
-- =============================================================================
CREATE TABLE IF NOT EXISTS segment_summary (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    cluster                 INTEGER NOT NULL UNIQUE,
    segment_name            VARCHAR(100),
    description             TEXT,
    color                   VARCHAR(10),
    cluster_size            INTEGER DEFAULT 0,
    total_cluster_spend     NUMERIC(15, 2) DEFAULT 0.00,
    avg_total_spend         NUMERIC(12, 2) DEFAULT 0.00,
    avg_purchase_frequency  NUMERIC(8, 2) DEFAULT 0.00,
    avg_avg_order_value     NUMERIC(10, 2) DEFAULT 0.00,
    avg_recency_days        NUMERIC(8, 2) DEFAULT 0.00,
    avg_category_diversity  NUMERIC(8, 2) DEFAULT 0.00,
    avg_num_sessions        NUMERIC(10, 2) DEFAULT 0.00,
    generated_at            DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- ML MODELS REGISTRY
-- =============================================================================
CREATE TABLE IF NOT EXISTS ml_models (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id            VARCHAR(100) UNIQUE NOT NULL,
    model_type          VARCHAR(50) NOT NULL,
    training_timestamp  DATETIME DEFAULT CURRENT_TIMESTAMP,
    dataset_version     VARCHAR(50),
    rank                INTEGER,
    max_iter            INTEGER,
    reg_param           NUMERIC(8, 4),
    alpha               NUMERIC(8, 4),
    k                   INTEGER,
    rmse                NUMERIC(10, 6),
    precision_at_k      NUMERIC(8, 6),
    recall_at_k         NUMERIC(8, 6),
    map_at_k            NUMERIC(8, 6),
    ndcg_at_k           NUMERIC(8, 6),
    silhouette_score    NUMERIC(8, 6),
    wssse               NUMERIC(15, 4),
    training_records    BIGINT,
    training_duration_s NUMERIC(10, 2),
    top_k               INTEGER,
    elbow_results       TEXT,
    cluster_sizes       TEXT,
    segment_labels      TEXT,
    model_path          VARCHAR(500),
    status              VARCHAR(20) DEFAULT 'active',
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- ANALYTICS TABLES
-- =============================================================================
CREATE TABLE IF NOT EXISTS analytics_kpis (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_name  VARCHAR(100) NOT NULL,
    metric_value NUMERIC(20, 4) NOT NULL,
    metric_unit  VARCHAR(50),
    computed_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analytics_daily_revenue (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    year             INTEGER,
    month            INTEGER,
    day              INTEGER,
    event_date       VARCHAR(20),
    date             DATE,
    revenue          NUMERIC(15, 2),
    orders           INTEGER,
    avg_order_value  NUMERIC(10, 2),
    unique_customers INTEGER,
    items_sold       INTEGER,
    revenue_7d_avg   NUMERIC(15, 2),
    revenue_30d_avg  NUMERIC(15, 2),
    orders_7d_avg    NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_monthly_revenue (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    year             INTEGER,
    month            INTEGER,
    period_label     VARCHAR(10),
    revenue          NUMERIC(15, 2),
    orders           INTEGER,
    avg_order_value  NUMERIC(10, 2),
    unique_customers INTEGER,
    prev_revenue     NUMERIC(15, 2),
    mom_growth_pct   NUMERIC(8, 4)
);

CREATE TABLE IF NOT EXISTS analytics_hourly_revenue (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    hour            INTEGER UNIQUE,
    revenue         NUMERIC(15, 2),
    orders          INTEGER,
    avg_order_value NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_dow_revenue (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    dow_num  INTEGER UNIQUE,
    day_name VARCHAR(20),
    revenue  NUMERIC(15, 2),
    orders   INTEGER
);

CREATE TABLE IF NOT EXISTS analytics_categories (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    category          VARCHAR(100) UNIQUE NOT NULL,
    revenue           NUMERIC(15, 2),
    orders            INTEGER,
    avg_order_value   NUMERIC(10, 2),
    unique_customers  INTEGER,
    items_sold        INTEGER,
    avg_discount      NUMERIC(8, 2),
    revenue_share_pct NUMERIC(6, 4)
);

CREATE TABLE IF NOT EXISTS analytics_top_products (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id       VARCHAR(20) NOT NULL,
    name             VARCHAR(255),
    category         VARCHAR(100),
    brand            VARCHAR(100),
    price            NUMERIC(10, 2),
    rating_avg       NUMERIC(3, 1),
    revenue          NUMERIC(15, 2),
    orders           INTEGER,
    units_sold       INTEGER,
    avg_sale_price   NUMERIC(10, 2),
    avg_discount     NUMERIC(8, 2),
    unique_buyers    INTEGER,
    revenue_per_unit NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_product_trends (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id         VARCHAR(20),
    recent_revenue     NUMERIC(15, 2),
    recent_orders      INTEGER,
    prev_revenue       NUMERIC(15, 2),
    prev_orders        INTEGER,
    revenue_growth_pct NUMERIC(10, 4),
    order_growth_pct   NUMERIC(10, 4)
);

CREATE TABLE IF NOT EXISTS analytics_devices (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    device           VARCHAR(50) UNIQUE,
    revenue          NUMERIC(15, 2),
    orders           INTEGER,
    avg_order_value  NUMERIC(10, 2),
    unique_customers INTEGER
);

CREATE TABLE IF NOT EXISTS analytics_regions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    region            VARCHAR(100) UNIQUE,
    revenue           NUMERIC(15, 2),
    orders            INTEGER,
    avg_order_value   NUMERIC(10, 2),
    unique_customers  INTEGER,
    revenue_share_pct NUMERIC(6, 4)
);

CREATE TABLE IF NOT EXISTS analytics_funnel (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    stage                VARCHAR(50),
    count                BIGINT,
    conversion_from_prev NUMERIC(8, 4),
    stage_order          INTEGER
);

CREATE TABLE IF NOT EXISTS analytics_clv_tiers (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    clv_tier       VARCHAR(20),
    customer_count INTEGER,
    avg_clv        NUMERIC(12, 2),
    total_spend    NUMERIC(15, 2),
    avg_purchases  NUMERIC(8, 2)
);

CREATE TABLE IF NOT EXISTS analytics_payments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_method  VARCHAR(50),
    revenue         NUMERIC(15, 2),
    orders          INTEGER,
    avg_order_value NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_referrers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    referrer        VARCHAR(100),
    revenue         NUMERIC(15, 2),
    orders          INTEGER,
    avg_order_value NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS analytics_discount_impact (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    has_discount        VARCHAR(5),
    orders              INTEGER,
    revenue             NUMERIC(15, 2),
    avg_order_value     NUMERIC(10, 2),
    avg_discount_amount NUMERIC(10, 2)
);

CREATE TABLE IF NOT EXISTS data_quality_reports (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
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
    quality_score       NUMERIC(6, 2),
    processed_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    job_name         VARCHAR(100) NOT NULL,
    run_at           DATETIME DEFAULT CURRENT_TIMESTAMP,
    details          TEXT,
    status           VARCHAR(20) NOT NULL DEFAULT 'running',
    total_records    BIGINT,
    duration_seconds NUMERIC(10, 2),
    error_message    TEXT
);

CREATE TABLE IF NOT EXISTS ecommerce_transactions (
    transaction_id  VARCHAR(20) PRIMARY KEY,
    user_id         VARCHAR(20),
    session_id      VARCHAR(20),
    timestamp       DATETIME,
    event_date      DATE,
    year            INT,
    month           INT,
    day             INT,
    hour            INT,
    product_id      VARCHAR(20),
    category        VARCHAR(100),
    quantity        INT,
    unit_price      NUMERIC(10, 2),
    total_price     NUMERIC(10, 2),
    discount_amount NUMERIC(10, 2),
    final_price     NUMERIC(10, 2),
    payment_method  VARCHAR(50),
    device          VARCHAR(20),
    region          VARCHAR(100),
    referrer        VARCHAR(100),
    status          VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS system_config (
    key         VARCHAR(100) PRIMARY KEY,
    value       TEXT NOT NULL,
    description VARCHAR(500),
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
"""

def init_sqlite_db(db_path: str):
    """Initializes SQLite database schema and seed accounts."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute("PRAGMA synchronous=NORMAL;")
    cur.executescript(SCHEMA_SQL)

    # Seed admin & analyst users
    # Password: Admin@BigData2024
    admin_hash = bcrypt.hashpw(b"Admin@BigData2024", bcrypt.gensalt(12)).decode()
    
    cur.execute("""
        INSERT INTO users (id, user_id, username, email, hashed_password, role, is_active)
        VALUES ('00000000-0000-0000-0000-000000000000', 'U0000000', 'admin', 'admin@bigdata.local', ?, 'admin', 1)
        ON CONFLICT (email) DO NOTHING;
    """, (admin_hash,))
    
    cur.execute("""
        INSERT INTO users (id, user_id, username, email, hashed_password, role, is_active)
        VALUES ('00000000-0000-0000-0000-000000000001', 'U0000001', 'analyst', 'analyst@bigdata.local', ?, 'analyst', 1)
        ON CONFLICT (email) DO NOTHING;
    """, (admin_hash,))

    # Seed default system configs
    configs = [
        ('als_model_version', 'als_v1', 'Active ALS model version'),
        ('kmeans_model_version', 'kmeans_v1', 'Active K-Means model version'),
        ('recommendation_top_k', '10', 'Default number of recommendations'),
        ('trending_window_minutes', '10', 'Trending products sliding window (minutes)'),
        ('cache_ttl_seconds', '3600', 'Default cache TTL in seconds'),
        ('pipeline_last_run', 'never', 'Timestamp of last full pipeline run')
    ]
    for k, v, d in configs:
        cur.execute("""
            INSERT INTO system_config (key, value, description)
            VALUES (?, ?, ?)
            ON CONFLICT (key) DO NOTHING;
        """, (k, v, d))

    conn.commit()
    conn.close()
    try:
        print(f"  [OK] SQLite database initialized at {db_path}")
    except Exception:
        pass

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_file = os.path.join(base_dir, "database", "ecommerce.db")
    init_sqlite_db(db_file)
