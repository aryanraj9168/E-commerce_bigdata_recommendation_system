#!/usr/bin/env python3
"""
Spark Ingestion Job
====================
Reads raw CSV/JSON data from the local filesystem (or object storage),
validates schemas, and writes partitioned Parquet files to HDFS raw layer.

This is the first stage of the batch pipeline:
  Local/Shared FS  →  HDFS /ecommerce/raw/  (partitioned Parquet)

Usage (from spark-master container):
    spark-submit \
        --master spark://spark-master:7077 \
        --executor-memory 2g \
        /bigdata/spark/ingestion_job.py
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "/bigdata")

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField,
    StringType, IntegerType, LongType, DoubleType, TimestampType, BooleanType
)

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import raw_path, write_parquet

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ingestion_job")

# ─────────────────────────────────────────────
# SCHEMAS
# ─────────────────────────────────────────────
USER_SCHEMA = StructType([
    StructField("user_id",              StringType(),  True),
    StructField("username",             StringType(),  True),
    StructField("email",                StringType(),  True),
    StructField("age",                  IntegerType(), True),
    StructField("gender",               StringType(),  True),
    StructField("location",             StringType(),  True),
    StructField("country",              StringType(),  True),
    StructField("region",               StringType(),  True),
    StructField("signup_date",          StringType(),  True),
    StructField("account_type",         StringType(),  True),
    StructField("is_premium",           IntegerType(), True),
    StructField("preferred_categories", StringType(),  True),
    StructField("device_preference",    StringType(),  True),
    StructField("total_purchases",      IntegerType(), True),
    StructField("total_spend",          DoubleType(),  True),
    StructField("created_at",           StringType(),  True),
    StructField("updated_at",           StringType(),  True),
])

PRODUCT_SCHEMA = StructType([
    StructField("product_id",     StringType(),  True),
    StructField("name",           StringType(),  True),
    StructField("description",    StringType(),  True),
    StructField("category",       StringType(),  True),
    StructField("subcategory",    StringType(),  True),
    StructField("brand",          StringType(),  True),
    StructField("price",          DoubleType(),  True),
    StructField("original_price", DoubleType(),  True),
    StructField("discount_pct",   DoubleType(),  True),
    StructField("stock_quantity", IntegerType(), True),
    StructField("rating_avg",     DoubleType(),  True),
    StructField("rating_count",   IntegerType(), True),
    StructField("is_active",      IntegerType(), True),
    StructField("created_at",     StringType(),  True),
    StructField("updated_at",     StringType(),  True),
])

EVENT_SCHEMA = StructType([
    StructField("event_id",          StringType(),  True),
    StructField("event_type",        StringType(),  True),
    StructField("user_id",           StringType(),  True),
    StructField("product_id",        StringType(),  True),
    StructField("session_id",        StringType(),  True),
    StructField("timestamp",         StringType(),  True),
    StructField("event_date",        StringType(),  True),
    StructField("year",              IntegerType(), True),
    StructField("month",             IntegerType(), True),
    StructField("day",               IntegerType(), True),
    StructField("hour",              IntegerType(), True),
    StructField("device",            StringType(),  True),
    StructField("region",            StringType(),  True),
    StructField("referrer",          StringType(),  True),
    StructField("page_url",          StringType(),  True),
    StructField("search_query",      StringType(),  True),
    StructField("duration_seconds",  IntegerType(), True),
    StructField("interaction_score", DoubleType(),  True),
    StructField("category",          StringType(),  True),
])

TRANSACTION_SCHEMA = StructType([
    StructField("transaction_id",  StringType(),  True),
    StructField("user_id",         StringType(),  True),
    StructField("session_id",      StringType(),  True),
    StructField("timestamp",       StringType(),  True),
    StructField("event_date",      StringType(),  True),
    StructField("year",            IntegerType(), True),
    StructField("month",           IntegerType(), True),
    StructField("day",             IntegerType(), True),
    StructField("hour",            IntegerType(), True),
    StructField("product_id",      StringType(),  True),
    StructField("category",        StringType(),  True),
    StructField("quantity",        IntegerType(), True),
    StructField("unit_price",      DoubleType(),  True),
    StructField("total_price",     DoubleType(),  True),
    StructField("discount_amount", DoubleType(),  True),
    StructField("final_price",     DoubleType(),  True),
    StructField("payment_method",  StringType(),  True),
    StructField("device",          StringType(),  True),
    StructField("region",          StringType(),  True),
    StructField("referrer",        StringType(),  True),
    StructField("status",          StringType(),  True),
])

REVIEW_SCHEMA = StructType([
    StructField("review_id",            StringType(),  True),
    StructField("user_id",              StringType(),  True),
    StructField("product_id",           StringType(),  True),
    StructField("transaction_id",       StringType(),  True),
    StructField("rating",               IntegerType(), True),
    StructField("review_text",          StringType(),  True),
    StructField("sentiment",            StringType(),  True),
    StructField("helpful_votes",        IntegerType(), True),
    StructField("timestamp",            StringType(),  True),
    StructField("year",                 IntegerType(), True),
    StructField("month",                IntegerType(), True),
    StructField("is_verified_purchase", IntegerType(), True),
])


# ─────────────────────────────────────────────
# INGESTION FUNCTIONS
# ─────────────────────────────────────────────
def ingest_csv(spark: SparkSession, local_path: str, schema: StructType, name: str) -> DataFrame:
    """Read CSV with schema enforcement, returning a Spark DataFrame."""
    logger.info(f"Reading {name} from {local_path}")
    if not Path(local_path).exists():
        logger.warning(f"  ⚠ Path not found: {local_path}")
        return None

    df = (
        spark.read
        .option("header", "true")
        .option("inferSchema", "false")
        .option("mode", "PERMISSIVE")          # keep corrupt rows for quality analysis
        .option("columnNameOfCorruptRecord", "_corrupt_record")
        .schema(schema)
        .csv(local_path)
    )

    count = df.count()
    logger.info(f"  Loaded {count:,} records from {name}")
    return df


def add_ingestion_metadata(df: DataFrame, source: str) -> DataFrame:
    """Add ingestion audit columns to every DataFrame."""
    return df.withColumns({
        "_ingestion_timestamp": F.current_timestamp(),
        "_source_file":         F.lit(source),
        "_pipeline_version":    F.lit("1.0.0"),
    })


def log_ingestion_stats(name: str, df: DataFrame, hdfs_path: str, elapsed: float):
    """Print ingestion summary."""
    count = df.count()
    logger.info(f"""
  ┌─ Ingestion Complete: {name} ──────────────────────
  │  Records:     {count:>12,}
  │  HDFS Path:   {hdfs_path}
  │  Duration:    {elapsed:.2f}s
  └────────────────────────────────────────────────────
    """)


# ─────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────
def run_ingestion(spark: SparkSession, raw_data_dir: str):
    job_start = time.time()
    ingestion_summary = []

    # ── 1. USERS ──────────────────────────────
    t0 = time.time()
    users_path = os.path.join(raw_data_dir, "users", "users.csv")
    users_df = ingest_csv(spark, users_path, USER_SCHEMA, "users")
    if users_df is not None:
        users_df = add_ingestion_metadata(users_df, "users/users.csv")
        hdfs_dest = raw_path("users")
        write_parquet(users_df, hdfs_dest, mode="overwrite")
        elapsed = time.time() - t0
        log_ingestion_stats("users", users_df, hdfs_dest, elapsed)
        ingestion_summary.append({"entity": "users", "records": users_df.count(), "elapsed": elapsed})

    # ── 2. PRODUCTS ───────────────────────────
    t0 = time.time()
    products_path = os.path.join(raw_data_dir, "products", "products.csv")
    products_df = ingest_csv(spark, products_path, PRODUCT_SCHEMA, "products")
    if products_df is not None:
        products_df = add_ingestion_metadata(products_df, "products/products.csv")
        hdfs_dest = raw_path("products")
        write_parquet(products_df, hdfs_dest, mode="overwrite")
        elapsed = time.time() - t0
        log_ingestion_stats("products", products_df, hdfs_dest, elapsed)
        ingestion_summary.append({"entity": "products", "records": products_df.count(), "elapsed": elapsed})

    # ── 3. EVENTS (partitioned by year/month/event_type) ───
    t0 = time.time()
    events_path = os.path.join(raw_data_dir, "events", "events.csv")
    events_df = ingest_csv(spark, events_path, EVENT_SCHEMA, "events")
    if events_df is not None:
        events_df = add_ingestion_metadata(events_df, "events/events.csv")
        hdfs_dest = raw_path("events")
        # Partition by year, month, event_type for efficient downstream reads
        write_parquet(
            events_df, hdfs_dest,
            mode="overwrite",
            partition_by=["year", "month", "event_type"]
        )
        elapsed = time.time() - t0
        log_ingestion_stats("events", events_df, hdfs_dest, elapsed)
        ingestion_summary.append({"entity": "events", "records": events_df.count(), "elapsed": elapsed})

    # ── 4. TRANSACTIONS (partitioned by year/month/category) ───
    t0 = time.time()
    txn_path = os.path.join(raw_data_dir, "transactions", "transactions.csv")
    txn_df = ingest_csv(spark, txn_path, TRANSACTION_SCHEMA, "transactions")
    if txn_df is not None:
        txn_df = add_ingestion_metadata(txn_df, "transactions/transactions.csv")
        hdfs_dest = raw_path("transactions")
        write_parquet(
            txn_df, hdfs_dest,
            mode="overwrite",
            partition_by=["year", "month"]
        )
        elapsed = time.time() - t0
        log_ingestion_stats("transactions", txn_df, hdfs_dest, elapsed)
        ingestion_summary.append({"entity": "transactions", "records": txn_df.count(), "elapsed": elapsed})

    # ── 5. REVIEWS ────────────────────────────
    t0 = time.time()
    reviews_path = os.path.join(raw_data_dir, "reviews", "reviews.csv")
    reviews_df = ingest_csv(spark, reviews_path, REVIEW_SCHEMA, "reviews")
    if reviews_df is not None:
        reviews_df = add_ingestion_metadata(reviews_df, "reviews/reviews.csv")
        hdfs_dest = raw_path("reviews")
        write_parquet(reviews_df, hdfs_dest, mode="overwrite", partition_by=["year", "month"])
        elapsed = time.time() - t0
        log_ingestion_stats("reviews", reviews_df, hdfs_dest, elapsed)
        ingestion_summary.append({"entity": "reviews", "records": reviews_df.count(), "elapsed": elapsed})

    total_elapsed = time.time() - job_start
    total_records = sum(s["records"] for s in ingestion_summary)

    # ── Write job metadata to PostgreSQL ──────
    try:
        meta_rows = [(
            "ingestion_job",
            datetime.now().isoformat(),
            json.dumps(ingestion_summary),
            "completed",
            total_records,
            round(total_elapsed, 2),
        )]
        meta_df = spark.createDataFrame(
            meta_rows,
            ["job_name", "run_at", "details", "status", "total_records", "duration_seconds"]
        )
        meta_df.write.mode("append").jdbc(
            get_jdbc_url(), "pipeline_runs", properties=get_jdbc_properties()
        )
        logger.info("Pipeline metadata written to PostgreSQL")
    except Exception as e:
        logger.warning(f"Could not write metadata to PostgreSQL: {e}")

    logger.info(f"""
╔══════════════════════════════════════════════════════╗
║   INGESTION JOB COMPLETE                             ║
╠══════════════════════════════════════════════════════╣
║  Total Records: {total_records:>12,}                        ║
║  Total Time:    {total_elapsed:>10.2f}s                        ║
╚══════════════════════════════════════════════════════╝
    """)
    return ingestion_summary


def main():
    spark = get_spark_session("ECommerce-Ingestion")
    raw_data_dir = os.getenv("DATA_OUTPUT_DIR", "/data/raw")
    logger.info(f"Starting ingestion from: {raw_data_dir}")
    run_ingestion(spark, raw_data_dir)
    spark.stop()


if __name__ == "__main__":
    main()
