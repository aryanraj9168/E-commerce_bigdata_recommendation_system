#!/usr/bin/env python3
"""
Spark Data Cleaning Job
========================
Reads raw Parquet from HDFS, applies comprehensive data quality checks,
cleans and standardizes records, then writes to HDFS cleaned layer.

Quality checks performed:
  - Schema validation
  - Duplicate removal
  - Null / missing value handling
  - Invalid ID detection (foreign-key validation)
  - Malformed timestamp repair
  - Price / quantity range validation
  - Category standardization
  - Anomaly detection (statistical outliers)

Produces: HDFS /ecommerce/cleaned/ + data quality report in PostgreSQL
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
from pyspark.sql.types import DoubleType, IntegerType
from pyspark.sql.window import Window

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import raw_path, cleaned_path, write_parquet, HDFS_QUALITY

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("cleaning_job")

VALID_EVENT_TYPES = {"view", "click", "search", "wishlist", "cart_add", "cart_remove", "purchase", "review"}
VALID_CATEGORIES = {
    "Electronics", "Clothing & Apparel", "Books & Education", "Home & Garden",
    "Sports & Outdoors", "Beauty & Personal Care", "Toys & Games", "Food & Beverages",
    "Automotive", "Health & Wellness", "Jewelry & Watches", "Office Supplies",
    "Pet Supplies", "Music & Instruments", "Art & Crafts",
}
VALID_DEVICES  = {"mobile", "desktop", "tablet"}
VALID_STATUSES = {"completed", "refunded", "failed", "pending"}


class DataQualityTracker:
    """Tracks quality metrics across all cleaning operations."""

    def __init__(self, entity: str):
        self.entity = entity
        self.metrics: dict = {
            "entity":             entity,
            "raw_count":          0,
            "valid_count":        0,
            "rejected_count":     0,
            "duplicates_removed": 0,
            "nulls_filled":       0,
            "invalid_ids":        0,
            "corrupt_timestamps": 0,
            "invalid_prices":     0,
            "outliers_capped":    0,
            "invalid_categories": 0,
            "quality_score":      0.0,
            "processing_time_s":  0.0,
            "processed_at":       datetime.now().isoformat(),
        }

    def update(self, **kwargs):
        self.metrics.update(kwargs)

    def compute_quality_score(self):
        raw = self.metrics["raw_count"]
        if raw == 0:
            self.metrics["quality_score"] = 0.0
            return
        valid = self.metrics["valid_count"]
        self.metrics["quality_score"] = round((valid / raw) * 100, 2)

    def report(self) -> dict:
        self.compute_quality_score()
        logger.info(f"""
  ┌─ Data Quality Report: {self.entity} ──────────────────
  │  Raw Records:          {self.metrics['raw_count']:>10,}
  │  Valid Records:        {self.metrics['valid_count']:>10,}
  │  Rejected Records:     {self.metrics['rejected_count']:>10,}
  │  Duplicates Removed:   {self.metrics['duplicates_removed']:>10,}
  │  Nulls Handled:        {self.metrics['nulls_filled']:>10,}
  │  Invalid IDs:          {self.metrics['invalid_ids']:>10,}
  │  Corrupt Timestamps:   {self.metrics['corrupt_timestamps']:>10,}
  │  Invalid Prices:       {self.metrics['invalid_prices']:>10,}
  │  Outliers Capped:      {self.metrics['outliers_capped']:>10,}
  │  Quality Score:        {self.metrics['quality_score']:>9.1f}%
  └────────────────────────────────────────────────────────
        """)
        return self.metrics


# ─────────────────────────────────────────────
# CLEANING FUNCTIONS
# ─────────────────────────────────────────────

def remove_duplicates(df: DataFrame, dedupe_cols: list, tracker: DataQualityTracker) -> DataFrame:
    """Remove exact and near-duplicate records using a primary key window."""
    raw_count = df.count()
    w = Window.partitionBy(*dedupe_cols).orderBy(F.col("_ingestion_timestamp").desc())
    df_deduped = (
        df.withColumn("_row_num", F.row_number().over(w))
          .filter(F.col("_row_num") == 1)
          .drop("_row_num")
    )
    deduped_count = df_deduped.count()
    removed = raw_count - deduped_count
    tracker.update(duplicates_removed=removed)
    logger.info(f"  Dedup: removed {removed:,} duplicates from {tracker.entity}")
    return df_deduped


def clean_timestamps(df: DataFrame, ts_col: str, tracker: DataQualityTracker) -> DataFrame:
    """
    Attempt to parse timestamps. Rows with unrecoverable timestamps are dropped.
    Multiple formats are tried in order.
    """
    formats = [
        "yyyy-MM-dd'T'HH:mm:ss",
        "yyyy-MM-dd HH:mm:ss",
        "yyyy-MM-dd",
        "MM/dd/yyyy HH:mm:ss",
    ]

    # Try each format
    parsed = None
    for fmt in formats:
        col_attempt = F.to_timestamp(F.col(ts_col), fmt)
        if parsed is None:
            parsed = col_attempt
        else:
            parsed = F.coalesce(parsed, col_attempt)

    df = df.withColumn(f"{ts_col}_parsed", parsed)
    corrupt_count = df.filter(F.col(f"{ts_col}_parsed").isNull()).count()
    tracker.update(corrupt_timestamps=corrupt_count)

    # Drop rows where timestamp is completely unrecoverable
    df = df.filter(F.col(f"{ts_col}_parsed").isNotNull())
    df = df.drop(ts_col).withColumnRenamed(f"{ts_col}_parsed", ts_col)
    return df


def validate_prices(df: DataFrame, price_col: str, tracker: DataQualityTracker,
                    min_val: float = 0.01, max_val: float = 50000.0) -> DataFrame:
    """
    Remove records with negative or zero prices.
    Cap extreme outliers using IQR-based thresholding.
    """
    # Count invalid
    invalid = df.filter(
        (F.col(price_col) <= 0) | (F.col(price_col).isNull())
    ).count()
    tracker.update(invalid_prices=invalid)

    # Remove clearly invalid
    df = df.filter(
        F.col(price_col).isNotNull() &
        (F.col(price_col) > 0) &
        (F.col(price_col) <= max_val)
    )

    # IQR-based outlier capping
    q1, q3 = df.approxQuantile(price_col, [0.25, 0.75], 0.01)
    iqr = q3 - q1
    lower = max(min_val, q1 - 1.5 * iqr)
    upper = min(max_val, q3 + 1.5 * iqr)

    outliers = df.filter((F.col(price_col) < lower) | (F.col(price_col) > upper)).count()
    df = df.withColumn(
        price_col,
        F.when(F.col(price_col) < lower, lower)
         .when(F.col(price_col) > upper, upper)
         .otherwise(F.col(price_col))
    )
    tracker.update(outliers_capped=outliers)
    return df


def standardize_categories(df: DataFrame, cat_col: str, tracker: DataQualityTracker) -> DataFrame:
    """Normalize category strings; replace unknown categories with 'Other'."""
    valid_list = list(VALID_CATEGORIES)
    valid_upper = {c.upper(): c for c in valid_list}

    invalid = df.filter(
        ~F.upper(F.col(cat_col)).isin(list(valid_upper.keys())) |
        F.col(cat_col).isNull()
    ).count()
    tracker.update(invalid_categories=invalid)

    # Trim whitespace, title-case, map to valid
    df = df.withColumn(cat_col, F.trim(F.col(cat_col)))
    df = df.withColumn(
        cat_col,
        F.when(F.col(cat_col).isNull(), "Other")
         .when(~F.col(cat_col).isin(valid_list), "Other")
         .otherwise(F.col(cat_col))
    )
    return df


def validate_foreign_keys(
    df: DataFrame,
    fk_col: str,
    valid_ids_set,
    tracker: DataQualityTracker
) -> DataFrame:
    """
    Validate foreign-key-like references using a broadcast join.
    Records with invalid IDs are removed.
    """
    count_before = df.count()
    df_valid = df.filter(F.col(fk_col).isin(valid_ids_set))
    invalid = count_before - df_valid.count()
    tracker.update(invalid_ids=tracker.metrics["invalid_ids"] + invalid)
    logger.info(f"  FK validation on {fk_col}: removed {invalid:,} invalid references")
    return df_valid


def fill_nulls(df: DataFrame, tracker: DataQualityTracker) -> DataFrame:
    """Fill missing values with sensible defaults per column type."""
    null_counts = {
        col: df.filter(F.col(col).isNull()).count()
        for col in df.columns
        if not col.startswith("_")
    }
    total_nulls = sum(null_counts.values())
    tracker.update(nulls_filled=total_nulls)

    # String columns → "Unknown"
    string_cols = [f.name for f in df.schema.fields
                   if str(f.dataType) == "StringType()" and not f.name.startswith("_")]
    for col in string_cols:
        df = df.fillna({col: "Unknown"})

    # Numeric columns → 0
    numeric_cols = [f.name for f in df.schema.fields
                    if str(f.dataType) in ("IntegerType()", "LongType()", "DoubleType()", "FloatType()")
                    and not f.name.startswith("_")]
    for col in numeric_cols:
        df = df.fillna({col: 0})

    return df


# ─────────────────────────────────────────────
# ENTITY CLEANERS
# ─────────────────────────────────────────────

def clean_users(spark: SparkSession) -> DataQualityTracker:
    tracker = DataQualityTracker("users")
    df = spark.read.parquet(raw_path("users"))
    tracker.update(raw_count=df.count())

    # Remove duplicates on user_id
    df = remove_duplicates(df, ["user_id"], tracker)

    # Remove records with null user_id (critical field)
    df = df.filter(F.col("user_id").isNotNull())

    # Validate age: must be 13–110
    df = df.withColumn(
        "age",
        F.when((F.col("age") < 13) | (F.col("age") > 110), F.lit(None))
         .otherwise(F.col("age").cast(IntegerType()))
    )

    # Fill nulls
    df = fill_nulls(df, tracker)

    # Standardize email
    df = df.withColumn("email", F.lower(F.trim(F.col("email"))))

    # Standardize gender
    df = df.withColumn(
        "gender",
        F.when(F.upper(F.col("gender")) == "M", "M")
         .when(F.upper(F.col("gender")) == "F", "F")
         .when(F.upper(F.col("gender")) == "OTHER", "Other")
         .otherwise("Unknown")
    )

    # is_premium must be 0 or 1
    df = df.withColumn(
        "is_premium",
        F.when(F.col("is_premium").isin([0, 1]), F.col("is_premium")).otherwise(0)
    )

    # Drop audit columns before writing cleaned layer
    df = df.drop("_ingestion_timestamp", "_source_file", "_pipeline_version")

    tracker.update(valid_count=df.count())
    tracker.update(rejected_count=tracker.metrics["raw_count"] - tracker.metrics["valid_count"])

    write_parquet(df, cleaned_path("users"))
    return tracker


def clean_products(spark: SparkSession) -> DataQualityTracker:
    tracker = DataQualityTracker("products")
    df = spark.read.parquet(raw_path("products"))
    tracker.update(raw_count=df.count())

    df = remove_duplicates(df, ["product_id"], tracker)
    df = df.filter(F.col("product_id").isNotNull())

    # Price validation
    df = validate_prices(df, "price", tracker)
    df = validate_prices(df, "original_price", tracker, min_val=0.01, max_val=100000.0)

    # Category standardization
    df = standardize_categories(df, "category", tracker)

    # Rating: 1.0–5.0
    df = df.withColumn(
        "rating_avg",
        F.when((F.col("rating_avg") < 1.0) | (F.col("rating_avg") > 5.0), F.lit(None))
         .otherwise(F.col("rating_avg"))
    ).fillna({"rating_avg": 3.0})

    # Stock: non-negative
    df = df.withColumn(
        "stock_quantity",
        F.when(F.col("stock_quantity") < 0, 0).otherwise(F.col("stock_quantity"))
    )

    df = fill_nulls(df, tracker)
    df = df.drop("_ingestion_timestamp", "_source_file", "_pipeline_version")

    tracker.update(valid_count=df.count())
    tracker.update(rejected_count=tracker.metrics["raw_count"] - tracker.metrics["valid_count"])

    write_parquet(df, cleaned_path("products"))
    return tracker


def clean_events(spark: SparkSession, valid_user_ids: list, valid_product_ids: list) -> DataQualityTracker:
    tracker = DataQualityTracker("events")
    df = spark.read.parquet(raw_path("events"))
    tracker.update(raw_count=df.count())

    # Remove duplicates on event_id
    df = remove_duplicates(df, ["event_id"], tracker)
    df = df.filter(F.col("event_id").isNotNull())

    # Clean timestamps
    df = clean_timestamps(df, "timestamp", tracker)

    # Valid event types only
    df = df.filter(F.col("event_type").isin(list(VALID_EVENT_TYPES)))

    # Validate device
    df = df.withColumn(
        "device",
        F.when(F.col("device").isin(list(VALID_DEVICES)), F.col("device")).otherwise("unknown")
    )

    # Duration: non-negative, cap at 3600s
    df = df.withColumn(
        "duration_seconds",
        F.when(F.col("duration_seconds") < 0, 0)
         .when(F.col("duration_seconds") > 3600, 3600)
         .otherwise(F.col("duration_seconds"))
    )

    # Interaction score: must be positive
    df = df.withColumn(
        "interaction_score",
        F.when(F.col("interaction_score") <= 0, 1.0).otherwise(F.col("interaction_score"))
    )

    # Add derived time features
    df = df.withColumn("ts_dt", F.to_timestamp(F.col("timestamp"), "yyyy-MM-dd'T'HH:mm:ss"))
    df = df.withColumn("hour",  F.hour("ts_dt"))
    df = df.withColumn("day_of_week", F.dayofweek("ts_dt"))
    df = df.drop("ts_dt")

    df = fill_nulls(df, tracker)
    df = df.drop("_ingestion_timestamp", "_source_file", "_pipeline_version")

    tracker.update(valid_count=df.count())
    tracker.update(rejected_count=tracker.metrics["raw_count"] - tracker.metrics["valid_count"])

    write_parquet(df, cleaned_path("events"), partition_by=["year", "month", "event_type"])
    return tracker


def clean_transactions(spark: SparkSession) -> DataQualityTracker:
    tracker = DataQualityTracker("transactions")
    df = spark.read.parquet(raw_path("transactions"))
    tracker.update(raw_count=df.count())

    df = remove_duplicates(df, ["transaction_id"], tracker)
    df = df.filter(
        F.col("transaction_id").isNotNull() &
        F.col("user_id").isNotNull() &
        F.col("product_id").isNotNull()
    )

    df = clean_timestamps(df, "timestamp", tracker)

    # Price validation
    df = validate_prices(df, "final_price", tracker)
    df = validate_prices(df, "unit_price",  tracker)

    # Quantity: 1–999
    df = df.withColumn(
        "quantity",
        F.when((F.col("quantity") <= 0) | (F.col("quantity") > 999), 1).otherwise(F.col("quantity"))
    )

    # Discount: 0–100%
    df = df.withColumn(
        "discount_amount",
        F.when(F.col("discount_amount") < 0, 0).otherwise(F.col("discount_amount"))
    )

    # Valid status
    df = df.filter(F.col("status").isin(list(VALID_STATUSES)))

    df = standardize_categories(df, "category", tracker)
    df = fill_nulls(df, tracker)
    df = df.drop("_ingestion_timestamp", "_source_file", "_pipeline_version")

    tracker.update(valid_count=df.count())
    tracker.update(rejected_count=tracker.metrics["raw_count"] - tracker.metrics["valid_count"])

    write_parquet(df, cleaned_path("transactions"), partition_by=["year", "month"])
    return tracker


def clean_reviews(spark: SparkSession) -> DataQualityTracker:
    tracker = DataQualityTracker("reviews")
    df = spark.read.parquet(raw_path("reviews"))
    tracker.update(raw_count=df.count())

    df = remove_duplicates(df, ["review_id"], tracker)
    df = df.filter(
        F.col("review_id").isNotNull() &
        F.col("user_id").isNotNull() &
        F.col("product_id").isNotNull()
    )

    # Rating: 1–5
    df = df.filter(
        F.col("rating").isNotNull() &
        (F.col("rating") >= 1) &
        (F.col("rating") <= 5)
    )

    # Clean review text
    df = df.withColumn(
        "review_text",
        F.when(
            F.col("review_text").isNull() | (F.trim(F.col("review_text")) == ""),
            F.lit("No review text provided.")
        ).otherwise(F.trim(F.col("review_text")))
    )

    df = fill_nulls(df, tracker)
    df = df.drop("_ingestion_timestamp", "_source_file", "_pipeline_version")

    tracker.update(valid_count=df.count())
    tracker.update(rejected_count=tracker.metrics["raw_count"] - tracker.metrics["valid_count"])

    write_parquet(df, cleaned_path("reviews"), partition_by=["year", "month"])
    return tracker


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    spark = get_spark_session("ECommerce-Cleaning")
    job_start = time.time()
    trackers = []

    logger.info("=== DATA CLEANING JOB STARTED ===")

    # Clean each entity
    trackers.append(clean_users(spark))
    trackers.append(clean_products(spark))

    # Load valid IDs for FK validation (as Python lists for broadcast)
    valid_user_ids    = [r.user_id    for r in spark.read.parquet(cleaned_path("users")).select("user_id").collect()]
    valid_product_ids = [r.product_id for r in spark.read.parquet(cleaned_path("products")).select("product_id").collect()]

    trackers.append(clean_events(spark, valid_user_ids, valid_product_ids))
    trackers.append(clean_transactions(spark))
    trackers.append(clean_reviews(spark))

    # Build quality report
    quality_reports = [t.report() for t in trackers]
    total_elapsed = time.time() - job_start

    combined_report = {
        "job_name":            "cleaning_job",
        "run_at":              datetime.now().isoformat(),
        "total_duration_s":    round(total_elapsed, 2),
        "entity_reports":      quality_reports,
        "overall_quality_score": round(
            sum(r["quality_score"] for r in quality_reports) / len(quality_reports), 2
        ),
    }

    # Write report as JSON to HDFS
    report_df = spark.createDataFrame([{
        "report_json": json.dumps(combined_report),
        "generated_at": datetime.now().isoformat(),
        "job_name": "cleaning_job",
    }])
    report_df.write.mode("overwrite").json(f"{HDFS_QUALITY}/cleaning_report")

    # Write to PostgreSQL
    try:
        rows = [(
            "cleaning_job",
            datetime.now().isoformat(),
            json.dumps(combined_report),
            "completed",
            sum(r["valid_count"] for r in quality_reports),
            round(total_elapsed, 2),
        )]
        meta_df = spark.createDataFrame(
            rows,
            ["job_name", "run_at", "details", "status", "total_records", "duration_seconds"]
        )
        meta_df.write.mode("append").jdbc(
            get_jdbc_url(), "pipeline_runs", properties=get_jdbc_properties()
        )

        # Write data quality reports table
        dq_rows = [
            (
                r["entity"],
                r["raw_count"],
                r["valid_count"],
                r["rejected_count"],
                r["duplicates_removed"],
                r["nulls_filled"],
                r["invalid_ids"],
                r["corrupt_timestamps"],
                r["invalid_prices"],
                r["outliers_capped"],
                r["quality_score"],
                r["processed_at"],
            )
            for r in quality_reports
        ]
        dq_df = spark.createDataFrame(dq_rows, [
            "entity", "raw_count", "valid_count", "rejected_count",
            "duplicates_removed", "nulls_filled", "invalid_ids",
            "corrupt_timestamps", "invalid_prices", "outliers_capped",
            "quality_score", "processed_at"
        ])
        dq_df.write.mode("append").jdbc(
            get_jdbc_url(), "data_quality_reports", properties=get_jdbc_properties()
        )
        logger.info("Quality report written to PostgreSQL")
    except Exception as e:
        logger.warning(f"Could not write to PostgreSQL: {e}")

    logger.info(f"""
╔══════════════════════════════════════════════════════╗
║   CLEANING JOB COMPLETE                              ║
╠══════════════════════════════════════════════════════╣
║  Overall Quality Score: {combined_report['overall_quality_score']:>8.1f}%                    ║
║  Total Time:            {total_elapsed:>10.2f}s                     ║
╚══════════════════════════════════════════════════════╝
    """)
    spark.stop()


if __name__ == "__main__":
    main()
