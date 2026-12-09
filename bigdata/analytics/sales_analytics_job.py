#!/usr/bin/env python3
"""
Spark Sales Analytics Job
===========================
Reads from HDFS cleaned layer and computes comprehensive business analytics
using Spark SQL, window functions, and aggregations.

Metrics computed:
  Overview KPIs:       total revenue, orders, customers, AOV, conversion rate,
                       cart abandonment rate, repeat purchase rate
  Revenue analytics:   by date, hour, day-of-week, category, region, device
  Product analytics:   top products, product trends, revenue per product
  Customer analytics:  CLV approximation, top customers, geo distribution
  Trend analysis:      daily/weekly/monthly revenue trends, MoM growth
  Seasonal patterns:   hourly heatmaps, day-of-week patterns

Output:
  PostgreSQL analytics_* tables (serving layer)
  HDFS /ecommerce/curated/sales_analytics/ (archive)
"""

import os
import sys
import json
import time
import logging
from datetime import datetime

sys.path.insert(0, "/bigdata")

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, LongType
from pyspark.sql.window import Window

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import cleaned_path, curated_path, write_parquet

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("sales_analytics_job")


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def write_to_postgres(df: DataFrame, table: str):
    """Write a Spark DataFrame to a PostgreSQL table (overwrite)."""
    try:
        df.write.mode("overwrite").jdbc(
            get_jdbc_url(), table, properties=get_jdbc_properties()
        )
        logger.info(f"  ✓ Written {table} to PostgreSQL ({df.count()} rows)")
    except Exception as e:
        logger.error(f"  ✗ Failed to write {table}: {e}")


def write_analytics(df: DataFrame, name: str, pg_table: str = None):
    """Write analytics result to both HDFS curated layer and PostgreSQL."""
    hdfs_dest = f"{curated_path('sales_analytics')}/{name}"
    write_parquet(df, hdfs_dest, mode="overwrite")
    if pg_table:
        write_to_postgres(df, pg_table)


# ─────────────────────────────────────────────
# KPI OVERVIEW
# ─────────────────────────────────────────────
def compute_overview_kpis(spark: SparkSession, txn: DataFrame, events: DataFrame) -> DataFrame:
    """
    Compute top-level executive KPIs:
      - Total Revenue (completed transactions)
      - Total Orders
      - Unique Customers (bought at least once)
      - Average Order Value
      - Total Events
      - Conversion Rate = purchases / total_sessions
      - Cart Abandonment Rate = users who added to cart but did NOT purchase
      - Repeat Purchase Rate = users with > 1 purchase / total buyers
    """
    logger.info("Computing overview KPIs...")

    # Revenue / Orders
    revenue_kpis = txn.filter(F.col("status") == "completed").agg(
        F.sum("final_price").alias("total_revenue"),
        F.count("transaction_id").alias("total_orders"),
        F.countDistinct("user_id").alias("unique_customers"),
        F.avg("final_price").alias("avg_order_value"),
        F.sum("quantity").alias("total_items_sold"),
        F.countDistinct("product_id").alias("unique_products_sold"),
    )

    # Total events
    total_events = events.agg(F.count("event_id").alias("total_events")).collect()[0][0]
    total_sessions = events.select("session_id").distinct().count()
    total_purchases_events = events.filter(F.col("event_type") == "purchase").count()

    # Cart abandonment: sessions with cart_add but no purchase
    cart_sessions = events.filter(F.col("event_type") == "cart_add").select("session_id").distinct()
    purchase_sessions = events.filter(F.col("event_type") == "purchase").select("session_id").distinct()
    abandoned = cart_sessions.subtract(purchase_sessions).count()
    total_cart = cart_sessions.count()
    cart_abandonment_rate = abandoned / max(total_cart, 1)

    # Repeat purchase rate
    user_purchase_counts = (
        txn.filter(F.col("status") == "completed")
        .groupBy("user_id")
        .agg(F.count("transaction_id").alias("purchase_count"))
    )
    repeat_buyers = user_purchase_counts.filter(F.col("purchase_count") > 1).count()
    total_buyers  = user_purchase_counts.count()
    repeat_purchase_rate = repeat_buyers / max(total_buyers, 1)

    # Assemble
    kpis_row = revenue_kpis.collect()[0]
    total_revenue = float(kpis_row["total_revenue"] or 0)
    total_orders  = int(kpis_row["total_orders"] or 0)
    aov           = float(kpis_row["avg_order_value"] or 0)
    conversion_rate = total_purchases_events / max(total_sessions, 1)

    kpis_data = [{
        "metric_name":  "total_revenue",
        "metric_value": round(total_revenue, 2),
        "metric_unit":  "USD",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "total_orders",
        "metric_value": float(total_orders),
        "metric_unit":  "count",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "unique_customers",
        "metric_value": float(kpis_row["unique_customers"] or 0),
        "metric_unit":  "count",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "avg_order_value",
        "metric_value": round(aov, 2),
        "metric_unit":  "USD",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "total_events",
        "metric_value": float(total_events),
        "metric_unit":  "count",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "conversion_rate",
        "metric_value": round(conversion_rate * 100, 4),
        "metric_unit":  "percent",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "cart_abandonment_rate",
        "metric_value": round(cart_abandonment_rate * 100, 4),
        "metric_unit":  "percent",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "repeat_purchase_rate",
        "metric_value": round(repeat_purchase_rate * 100, 4),
        "metric_unit":  "percent",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "total_sessions",
        "metric_value": float(total_sessions),
        "metric_unit":  "count",
        "computed_at":  datetime.now().isoformat(),
    }, {
        "metric_name":  "total_items_sold",
        "metric_value": float(kpis_row["total_items_sold"] or 0),
        "metric_unit":  "count",
        "computed_at":  datetime.now().isoformat(),
    }]

    kpis_df = spark.createDataFrame(kpis_data)
    logger.info(f"  KPIs computed: {len(kpis_data)} metrics")
    return kpis_df


# ─────────────────────────────────────────────
# REVENUE TIME SERIES
# ─────────────────────────────────────────────
def compute_daily_revenue(txn: DataFrame) -> DataFrame:
    """Daily revenue with 7-day and 30-day rolling averages."""
    logger.info("Computing daily revenue trend...")

    daily = (
        txn.filter(F.col("status") == "completed")
        .groupBy("year", "month", "day", "event_date")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
            F.countDistinct("user_id").alias("unique_customers"),
            F.sum("quantity").alias("items_sold"),
        )
        .withColumn("date", F.to_date(F.col("event_date")))
        .orderBy("date")
    )

    # 7-day rolling average using window
    w7  = Window.orderBy("date").rowsBetween(-6, 0)
    w30 = Window.orderBy("date").rowsBetween(-29, 0)

    daily = (
        daily
        .withColumn("revenue_7d_avg",  F.avg("revenue").over(w7))
        .withColumn("revenue_30d_avg", F.avg("revenue").over(w30))
        .withColumn("orders_7d_avg",   F.avg("orders").over(w7))
    )

    return daily


def compute_monthly_revenue(txn: DataFrame) -> DataFrame:
    """Monthly revenue with month-over-month growth."""
    logger.info("Computing monthly revenue...")

    monthly = (
        txn.filter(F.col("status") == "completed")
        .groupBy("year", "month")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
            F.countDistinct("user_id").alias("unique_customers"),
        )
        .orderBy("year", "month")
    )

    # Month-over-month revenue growth
    w_lag = Window.orderBy("year", "month")
    monthly = (
        monthly
        .withColumn("prev_revenue", F.lag("revenue", 1).over(w_lag))
        .withColumn(
            "mom_growth_pct",
            F.when(
                F.col("prev_revenue").isNotNull() & (F.col("prev_revenue") > 0),
                ((F.col("revenue") - F.col("prev_revenue")) / F.col("prev_revenue")) * 100
            ).otherwise(None)
        )
        .withColumn("period_label",
            F.concat(F.col("year"), F.lit("-"), F.lpad(F.col("month").cast("string"), 2, "0"))
        )
    )
    return monthly


def compute_hourly_revenue(txn: DataFrame) -> DataFrame:
    """Revenue and orders by hour of day (aggregated across all days)."""
    logger.info("Computing hourly revenue pattern...")
    return (
        txn.filter(F.col("status") == "completed")
        .groupBy("hour")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
        )
        .orderBy("hour")
    )


def compute_dow_revenue(txn: DataFrame) -> DataFrame:
    """Revenue and orders by day-of-week."""
    logger.info("Computing day-of-week revenue pattern...")
    dow_map = F.create_map(
        F.lit(1), F.lit("Sunday"),
        F.lit(2), F.lit("Monday"),
        F.lit(3), F.lit("Tuesday"),
        F.lit(4), F.lit("Wednesday"),
        F.lit(5), F.lit("Thursday"),
        F.lit(6), F.lit("Friday"),
        F.lit(7), F.lit("Saturday"),
    )
    return (
        txn.filter(F.col("status") == "completed")
        .withColumn("ts_dt", F.to_timestamp("timestamp", "yyyy-MM-dd'T'HH:mm:ss"))
        .withColumn("dow_num", F.dayofweek("ts_dt"))
        .withColumn("day_name", dow_map[F.col("dow_num")])
        .groupBy("dow_num", "day_name")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
        )
        .orderBy("dow_num")
    )


# ─────────────────────────────────────────────
# CATEGORY ANALYTICS
# ─────────────────────────────────────────────
def compute_category_analytics(txn: DataFrame) -> DataFrame:
    """Revenue, orders, AOV, and growth per category."""
    logger.info("Computing category analytics...")

    category_stats = (
        txn.filter(F.col("status") == "completed")
        .groupBy("category")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
            F.countDistinct("user_id").alias("unique_customers"),
            F.sum("quantity").alias("items_sold"),
            F.avg("discount_amount").alias("avg_discount"),
        )
    )

    # Add revenue share (percentage of total revenue)
    total_rev_val = txn.filter(F.col("status") == "completed").agg(F.sum("final_price")).collect()[0][0] or 1.0
    category_stats = (
        category_stats
        .withColumn("revenue_share_pct", (F.col("revenue") / F.lit(total_rev_val)) * 100)
        .orderBy(F.col("revenue").desc())
    )
    return category_stats


# ─────────────────────────────────────────────
# PRODUCT ANALYTICS
# ─────────────────────────────────────────────
def compute_top_products(spark: SparkSession, txn: DataFrame, products: DataFrame) -> DataFrame:
    """Top products by revenue, with product metadata joined."""
    logger.info("Computing top products...")

    product_revenue = (
        txn.filter(F.col("status") == "completed")
        .groupBy("product_id")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.sum("quantity").alias("units_sold"),
            F.avg("final_price").alias("avg_sale_price"),
            F.avg("discount_amount").alias("avg_discount"),
            F.countDistinct("user_id").alias("unique_buyers"),
        )
    )

    # Join product metadata — broadcast the small products table
    top_products = (
        product_revenue
        .join(F.broadcast(products.select("product_id", "name", "category", "price", "brand", "rating_avg")),
              "product_id", "left")
        .withColumn("revenue_per_unit", F.col("revenue") / F.greatest(F.col("units_sold"), F.lit(1)))
        .orderBy(F.col("revenue").desc())
        .limit(500)
    )
    return top_products


def compute_product_trends(txn: DataFrame) -> DataFrame:
    """
    Product-level trend: compare revenue in most recent 30 days
    vs the 30 days before that. Products with highest growth are 'trending'.
    """
    logger.info("Computing product trends...")

    max_date = txn.agg(F.max("event_date")).collect()[0][0]
    if not max_date:
        return txn.limit(0)

    # Use Spark SQL for clarity
    txn.createOrReplaceTempView("transactions_tmp")

    query = f"""
    WITH recent AS (
        SELECT product_id, SUM(final_price) AS recent_revenue, COUNT(*) AS recent_orders
        FROM transactions_tmp
        WHERE status = 'completed'
          AND event_date >= date_sub('{max_date}', 30)
        GROUP BY product_id
    ),
    previous AS (
        SELECT product_id, SUM(final_price) AS prev_revenue, COUNT(*) AS prev_orders
        FROM transactions_tmp
        WHERE status = 'completed'
          AND event_date >= date_sub('{max_date}', 60)
          AND event_date < date_sub('{max_date}', 30)
        GROUP BY product_id
    )
    SELECT
        r.product_id,
        r.recent_revenue,
        r.recent_orders,
        COALESCE(p.prev_revenue, 0) AS prev_revenue,
        COALESCE(p.prev_orders, 0)  AS prev_orders,
        CASE
            WHEN COALESCE(p.prev_revenue, 0) > 0
            THEN ((r.recent_revenue - p.prev_revenue) / p.prev_revenue) * 100
            ELSE 100.0
        END AS revenue_growth_pct,
        CASE
            WHEN COALESCE(p.prev_orders, 0) > 0
            THEN ((r.recent_orders - p.prev_orders) / CAST(p.prev_orders AS DOUBLE)) * 100
            ELSE 100.0
        END AS order_growth_pct
    FROM recent r
    LEFT JOIN previous p ON r.product_id = p.product_id
    ORDER BY revenue_growth_pct DESC
    """

    return txn.sparkSession.sql(query)


# ─────────────────────────────────────────────
# DEVICE / REGION ANALYTICS
# ─────────────────────────────────────────────
def compute_device_analytics(txn: DataFrame) -> DataFrame:
    logger.info("Computing device analytics...")
    return (
        txn.filter(F.col("status") == "completed")
        .groupBy("device")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
            F.countDistinct("user_id").alias("unique_customers"),
        )
        .orderBy(F.col("revenue").desc())
    )


def compute_region_analytics(txn: DataFrame) -> DataFrame:
    logger.info("Computing region analytics...")
    total_rev_val = txn.filter(F.col("status") == "completed").agg(F.sum("final_price")).collect()[0][0] or 1.0
    return (
        txn.filter(F.col("status") == "completed")
        .groupBy("region")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
            F.countDistinct("user_id").alias("unique_customers"),
        )
        .withColumn("revenue_share_pct", (F.col("revenue") / F.lit(total_rev_val)) * 100)
        .orderBy(F.col("revenue").desc())
    )


def compute_payment_analytics(txn: DataFrame) -> DataFrame:
    logger.info("Computing payment method analytics...")
    return (
        txn.filter(F.col("status") == "completed")
        .groupBy("payment_method")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
        )
        .orderBy(F.col("orders").desc())
    )


# ─────────────────────────────────────────────
# CUSTOMER LIFETIME VALUE
# ─────────────────────────────────────────────
def compute_customer_ltv(spark: SparkSession, txn: DataFrame) -> DataFrame:
    """
    Approximate Customer Lifetime Value using the simplified BG/NBD-inspired formula:
      CLV ≈ (avg_order_value × purchase_frequency) × estimated_lifespan_months / 12
    
    We estimate lifespan from first and last purchase dates.
    This is an approximation; a full probabilistic CLV model requires additional data.
    """
    logger.info("Computing Customer Lifetime Value...")

    clv = (
        txn.filter(F.col("status") == "completed")
        .groupBy("user_id")
        .agg(
            F.sum("final_price").alias("total_spend"),
            F.count("transaction_id").alias("purchase_count"),
            F.avg("final_price").alias("avg_order_value"),
            F.min("event_date").alias("first_purchase_date"),
            F.max("event_date").alias("last_purchase_date"),
            F.countDistinct("category").alias("category_diversity"),
        )
        .withColumn(
            "customer_lifespan_days",
            F.datediff(
                F.to_date(F.col("last_purchase_date")),
                F.to_date(F.col("first_purchase_date"))
            ) + 1
        )
        .withColumn(
            "purchase_frequency_per_month",
            F.when(
                F.col("customer_lifespan_days") > 0,
                F.col("purchase_count").cast(DoubleType()) /
                (F.col("customer_lifespan_days") / 30.0)
            ).otherwise(F.col("purchase_count").cast(DoubleType()))
        )
        .withColumn(
            "estimated_clv",
            F.col("avg_order_value") *
            F.col("purchase_frequency_per_month") *
            F.lit(12.0)   # annualised
        )
        .withColumn("clv_tier",
            F.when(F.col("estimated_clv") >= 5000, "Platinum")
             .when(F.col("estimated_clv") >= 2000, "Gold")
             .when(F.col("estimated_clv") >= 500,  "Silver")
             .otherwise("Bronze")
        )
    )

    # CLV distribution by tier
    clv_summary = (
        clv
        .groupBy("clv_tier")
        .agg(
            F.count("user_id").alias("customer_count"),
            F.avg("estimated_clv").alias("avg_clv"),
            F.sum("total_spend").alias("total_spend"),
            F.avg("purchase_count").alias("avg_purchases"),
        )
        .orderBy(F.col("avg_clv").desc())
    )

    write_parquet(clv, f"{curated_path('sales_analytics')}/customer_ltv", mode="overwrite")
    write_to_postgres(clv_summary, "analytics_clv_tiers")

    return clv


# ─────────────────────────────────────────────
# REVIEW / RATING ANALYTICS
# ─────────────────────────────────────────────
def compute_review_analytics(spark: SparkSession, reviews: DataFrame, products: DataFrame) -> DataFrame:
    logger.info("Computing review analytics...")

    product_ratings = (
        reviews
        .groupBy("product_id")
        .agg(
            F.avg("rating").alias("avg_rating"),
            F.count("review_id").alias("review_count"),
            F.count(F.when(F.col("sentiment") == "positive", True)).alias("positive_reviews"),
            F.count(F.when(F.col("sentiment") == "negative", True)).alias("negative_reviews"),
            F.count(F.when(F.col("sentiment") == "neutral",  True)).alias("neutral_reviews"),
        )
        .join(
            F.broadcast(products.select("product_id", "name", "category")),
            "product_id", "left"
        )
        .withColumn(
            "positive_rate",
            F.col("positive_reviews").cast(DoubleType()) / F.greatest(F.col("review_count"), F.lit(1))
        )
        .orderBy(F.col("review_count").desc())
        .limit(1000)
    )
    return product_ratings


# ─────────────────────────────────────────────
# FUNNEL ANALYSIS
# ─────────────────────────────────────────────
def compute_funnel(spark: SparkSession, events: DataFrame) -> DataFrame:
    """
    Purchase funnel: view → click → cart_add → purchase
    Shows drop-off at each stage per session.
    """
    logger.info("Computing purchase funnel...")

    funnel = events.groupBy().agg(
        F.count(F.when(F.col("event_type") == "view",     True)).alias("views"),
        F.count(F.when(F.col("event_type") == "click",    True)).alias("clicks"),
        F.count(F.when(F.col("event_type") == "search",   True)).alias("searches"),
        F.count(F.when(F.col("event_type") == "cart_add", True)).alias("cart_adds"),
        F.count(F.when(F.col("event_type") == "purchase", True)).alias("purchases"),
    ).collect()[0]

    views     = int(funnel["views"] or 1)
    clicks    = int(funnel["clicks"] or 0)
    searches  = int(funnel["searches"] or 0)
    cart_adds = int(funnel["cart_adds"] or 0)
    purchases = int(funnel["purchases"] or 0)

    funnel_data = [
        {"stage": "View",     "count": views,     "conversion_from_prev": 100.0,                       "stage_order": 1},
        {"stage": "Click",    "count": clicks,    "conversion_from_prev": round(clicks/views*100, 2),   "stage_order": 2},
        {"stage": "Search",   "count": searches,  "conversion_from_prev": round(searches/views*100, 2), "stage_order": 3},
        {"stage": "Cart Add", "count": cart_adds, "conversion_from_prev": round(cart_adds/max(clicks,1)*100, 2), "stage_order": 4},
        {"stage": "Purchase", "count": purchases, "conversion_from_prev": round(purchases/max(cart_adds,1)*100, 2), "stage_order": 5},
    ]
    return spark.createDataFrame(funnel_data)


# ─────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────
def main():
    spark = get_spark_session("ECommerce-Analytics")
    job_start = time.time()

    logger.info("=== SALES ANALYTICS JOB STARTED ===")

    # Load cleaned data
    logger.info("Loading cleaned datasets...")
    txn      = spark.read.parquet(cleaned_path("transactions")).cache()
    events   = spark.read.parquet(cleaned_path("events")).cache()
    products = spark.read.parquet(cleaned_path("products")).cache()
    reviews  = spark.read.parquet(cleaned_path("reviews")).cache()

    txn_count      = txn.count()
    events_count   = events.count()
    products_count = products.count()
    logger.info(f"  Transactions: {txn_count:,}  Events: {events_count:,}  Products: {products_count:,}")

    # ── KPI Overview ──────────────────────────
    kpis_df = compute_overview_kpis(spark, txn, events)
    write_analytics(kpis_df, "overview_kpis", "analytics_kpis")

    # ── Revenue Time Series ───────────────────
    daily_df   = compute_daily_revenue(txn)
    write_analytics(daily_df, "daily_revenue", "analytics_daily_revenue")

    monthly_df = compute_monthly_revenue(txn)
    write_analytics(monthly_df, "monthly_revenue", "analytics_monthly_revenue")

    hourly_df  = compute_hourly_revenue(txn)
    write_analytics(hourly_df, "hourly_revenue", "analytics_hourly_revenue")

    dow_df     = compute_dow_revenue(txn)
    write_analytics(dow_df, "dow_revenue", "analytics_dow_revenue")

    # ── Category ─────────────────────────────
    cat_df = compute_category_analytics(txn)
    write_analytics(cat_df, "category_analytics", "analytics_categories")

    # ── Products ─────────────────────────────
    top_products_df = compute_top_products(spark, txn, products)
    write_analytics(top_products_df, "top_products", "analytics_top_products")

    product_trends_df = compute_product_trends(txn)
    write_analytics(product_trends_df, "product_trends", "analytics_product_trends")

    # ── Device & Region ───────────────────────
    device_df = compute_device_analytics(txn)
    write_analytics(device_df, "device_analytics", "analytics_devices")

    region_df = compute_region_analytics(txn)
    write_analytics(region_df, "region_analytics", "analytics_regions")

    payment_df = compute_payment_analytics(txn)
    write_analytics(payment_df, "payment_analytics", "analytics_payments")

    # ── CLV ───────────────────────────────────
    clv_df = compute_customer_ltv(spark, txn)

    # ── Reviews ──────────────────────────────
    reviews_df = compute_review_analytics(spark, reviews, products)
    write_analytics(reviews_df, "review_analytics", "analytics_reviews")

    # ── Funnel ───────────────────────────────
    funnel_df = compute_funnel(spark, events)
    write_analytics(funnel_df, "funnel", "analytics_funnel")

    # ── Referrer Analytics ────────────────────
    referrer_df = (
        txn.filter(F.col("status") == "completed")
        .groupBy("referrer")
        .agg(
            F.sum("final_price").alias("revenue"),
            F.count("transaction_id").alias("orders"),
            F.avg("final_price").alias("avg_order_value"),
        )
        .orderBy(F.col("revenue").desc())
    )
    write_analytics(referrer_df, "referrer_analytics", "analytics_referrers")

    # ── Discount Impact ───────────────────────
    discount_df = (
        txn.filter(F.col("status") == "completed")
        .withColumn("has_discount", F.when(F.col("discount_amount") > 0, "Yes").otherwise("No"))
        .groupBy("has_discount")
        .agg(
            F.count("transaction_id").alias("orders"),
            F.sum("final_price").alias("revenue"),
            F.avg("final_price").alias("avg_order_value"),
            F.avg("discount_amount").alias("avg_discount_amount"),
        )
    )
    write_analytics(discount_df, "discount_impact", "analytics_discount_impact")

    # Uncache
    txn.unpersist()
    events.unpersist()
    products.unpersist()
    reviews.unpersist()

    total_elapsed = time.time() - job_start

    # Write job metadata
    try:
        rows = [(
            "sales_analytics_job",
            datetime.now().isoformat(),
            json.dumps({"analytics_tables": 14}),
            "completed",
            txn_count + events_count,
            round(total_elapsed, 2),
        )]
        meta_df = spark.createDataFrame(
            rows,
            ["job_name", "run_at", "details", "status", "total_records", "duration_seconds"]
        )
        meta_df.write.mode("append").jdbc(
            get_jdbc_url(), "pipeline_runs", properties=get_jdbc_properties()
        )
    except Exception as e:
        logger.warning(f"Metadata write: {e}")

    logger.info(f"""
╔══════════════════════════════════════════════════════╗
║   ANALYTICS JOB COMPLETE                             ║
╠══════════════════════════════════════════════════════╣
║  Transactions processed: {txn_count:>10,}               ║
║  Events processed:       {events_count:>10,}               ║
║  Analytics tables:       {14:>10}               ║
║  Total time:             {total_elapsed:>10.2f}s              ║
╚══════════════════════════════════════════════════════╝
    """)
    spark.stop()


if __name__ == "__main__":
    main()
