#!/usr/bin/env python3
"""
Spark Feature Engineering Job
================================
Reads from HDFS cleaned layer and engineers features required by:
  - ALS Collaborative Filtering (interaction matrix with weights)
  - K-Means Customer Segmentation (behavioural feature vectors)

Output:
  HDFS /ecommerce/curated/interaction_matrix/
  HDFS /ecommerce/curated/customer_features/
  HDFS /ecommerce/curated/product_features/
"""

import os
import sys
import time
import logging
from datetime import datetime

sys.path.insert(0, "/bigdata")

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, DoubleType
from pyspark.sql.window import Window
from pyspark.ml.feature import VectorAssembler, StandardScaler, StringIndexer

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import cleaned_path, curated_path, write_parquet

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("feature_engineering_job")

# Interaction weights matching the data generator schema
INTERACTION_WEIGHTS = {
    "view":        1.0,
    "click":       2.0,
    "search":      1.5,
    "wishlist":    3.0,
    "cart_add":    4.0,
    "cart_remove": 1.0,
    "purchase":    5.0,
    "review":      4.5,
}


def build_interaction_matrix(spark: SparkSession) -> DataFrame:
    """
    Build the user-item interaction matrix for ALS.

    For each (user_id, product_id) pair, aggregate interaction strength:
      interaction_strength = sum(event_count × event_weight)

    We also include explicit ratings from the reviews table.
    ALS will use these as implicit feedback when alpha is set.
    """
    logger.info("Building interaction matrix...")

    events = spark.read.parquet(cleaned_path("events"))
    reviews = spark.read.parquet(cleaned_path("reviews"))

    # Create weight mapping using a map expression
    weight_map = F.create_map(*[
        x for pair in [(F.lit(k), F.lit(v)) for k, v in INTERACTION_WEIGHTS.items()]
        for x in pair
    ])

    # Weighted event counts per (user, product)
    event_interactions = (
        events
        .filter(F.col("user_id").isNotNull() & F.col("product_id").isNotNull())
        .withColumn("event_weight", weight_map[F.col("event_type")])
        .withColumn("event_weight", F.coalesce(F.col("event_weight"), F.lit(1.0)))
        .groupBy("user_id", "product_id")
        .agg(
            F.count("event_id").alias("event_count"),
            F.sum("event_weight").alias("implicit_score"),
            F.max(F.when(F.col("event_type") == "purchase", 1).otherwise(0)).alias("has_purchased"),
            F.max(F.when(F.col("event_type") == "cart_add", 1).otherwise(0)).alias("added_to_cart"),
            F.max(F.when(F.col("event_type") == "wishlist", 1).otherwise(0)).alias("wishlisted"),
        )
    )

    # Explicit ratings from reviews (scale 1–5)
    review_scores = (
        reviews
        .filter(F.col("user_id").isNotNull() & F.col("product_id").isNotNull())
        .groupBy("user_id", "product_id")
        .agg(F.avg("rating").alias("explicit_rating"))
    )

    # Join interactions with ratings
    interaction_matrix = (
        event_interactions
        .join(review_scores, ["user_id", "product_id"], "left")
        # Composite score: blend implicit behaviour and explicit rating
        .withColumn(
            "composite_score",
            F.col("implicit_score") +
            F.when(
                F.col("explicit_rating").isNotNull(),
                (F.col("explicit_rating") - 3.0) * 2.0   # center around 0, scale
            ).otherwise(0.0)
        )
        .withColumn(
            "composite_score",
            F.greatest(F.col("composite_score"), F.lit(0.01))  # ALS requires positive
        )
    )

    # Add integer indices for ALS (requires integer user_id and item_id)
    user_indexer    = StringIndexer(inputCol="user_id",    outputCol="user_idx")
    product_indexer = StringIndexer(inputCol="product_id", outputCol="product_idx")

    interaction_matrix = user_indexer.fit(interaction_matrix).transform(interaction_matrix)
    interaction_matrix = product_indexer.fit(interaction_matrix).transform(interaction_matrix)

    interaction_matrix = (
        interaction_matrix
        .withColumn("user_idx",    F.col("user_idx").cast(IntegerType()))
        .withColumn("product_idx", F.col("product_idx").cast(IntegerType()))
    )

    count = interaction_matrix.count()
    unique_users = interaction_matrix.select("user_id").distinct().count()
    unique_products = interaction_matrix.select("product_id").distinct().count()

    logger.info(f"""
  Interaction Matrix:
    Interactions: {count:,}
    Unique Users: {unique_users:,}
    Unique Items: {unique_products:,}
    Matrix density: {count/(unique_users*unique_products)*100:.4f}%
    """)

    # Persist index mappings for later lookup
    user_map = (
        interaction_matrix
        .select("user_id", "user_idx")
        .distinct()
    )
    product_map = (
        interaction_matrix
        .select("product_id", "product_idx")
        .distinct()
    )

    write_parquet(user_map,    f"{curated_path('interaction_matrix')}/user_index",    mode="overwrite")
    write_parquet(product_map, f"{curated_path('interaction_matrix')}/product_index", mode="overwrite")
    write_parquet(interaction_matrix, curated_path("interaction_matrix") + "/data", mode="overwrite")

    return interaction_matrix


def build_customer_features(spark: SparkSession) -> DataFrame:
    """
    Build the customer feature vector for K-Means segmentation.

    Features:
      - total_spend            (Monetary / RFM value)
      - purchase_frequency     (Frequency)
      - recency_days           (Recency — days since last purchase)
      - avg_order_value        (AOV)
      - num_sessions           (Engagement breadth)
      - num_views              (Browse depth)
      - num_carts              (Purchase intent signals)
      - num_purchases          (Conversion)
      - avg_rating_given       (Quality sensitivity)
      - category_diversity     (Breadth of interests)
      - return_rate            (Refund behaviour)
    """
    logger.info("Building customer feature vectors...")

    events       = spark.read.parquet(cleaned_path("events"))
    transactions = spark.read.parquet(cleaned_path("transactions"))
    reviews      = spark.read.parquet(cleaned_path("reviews"))

    # Reference date for recency calculation
    ref_date = transactions.agg(F.max("timestamp")).collect()[0][0]
    if ref_date is None:
        ref_date = datetime.now()

    # ── Spend & Frequency features ──────────────────
    txn_features = (
        transactions
        .filter(F.col("status") == "completed")
        .groupBy("user_id")
        .agg(
            F.sum("final_price").alias("total_spend"),
            F.count("transaction_id").alias("purchase_frequency"),
            F.avg("final_price").alias("avg_order_value"),
            F.max("timestamp").alias("last_purchase_ts"),
            F.countDistinct("product_id").alias("unique_products_bought"),
            F.countDistinct("category").alias("category_diversity"),
        )
        .withColumn(
            "recency_days",
            F.datediff(F.to_timestamp(F.lit(str(ref_date))), F.to_timestamp(F.col("last_purchase_ts")))
        )
        .withColumn("recency_days", F.when(F.col("recency_days") < 0, 0).otherwise(F.col("recency_days")))
    )

    # ── Return rate ──────────────────────────────────
    refund_features = (
        transactions
        .filter(F.col("status") == "refunded")
        .groupBy("user_id")
        .agg(F.count("transaction_id").alias("refund_count"))
    )

    txn_with_refunds = (
        txn_features
        .join(refund_features, "user_id", "left")
        .withColumn("refund_count", F.coalesce(F.col("refund_count"), F.lit(0)))
        .withColumn(
            "return_rate",
            F.when(
                F.col("purchase_frequency") > 0,
                F.col("refund_count").cast(DoubleType()) / F.col("purchase_frequency")
            ).otherwise(0.0)
        )
    )

    # ── Engagement features from events ─────────────
    engagement = (
        events
        .groupBy("user_id")
        .agg(
            F.countDistinct("session_id").alias("num_sessions"),
            F.count(F.when(F.col("event_type") == "view",     True)).alias("num_views"),
            F.count(F.when(F.col("event_type") == "click",    True)).alias("num_clicks"),
            F.count(F.when(F.col("event_type") == "cart_add", True)).alias("num_carts"),
            F.count(F.when(F.col("event_type") == "search",   True)).alias("num_searches"),
            F.count(F.when(F.col("event_type") == "wishlist", True)).alias("num_wishlists"),
            F.avg("duration_seconds").alias("avg_session_duration"),
        )
    )

    # ── Rating behaviour ─────────────────────────────
    rating_features = (
        reviews
        .groupBy("user_id")
        .agg(
            F.avg("rating").alias("avg_rating_given"),
            F.count("review_id").alias("num_reviews"),
        )
    )

    # ── Join all ─────────────────────────────────────
    customer_features = (
        txn_with_refunds
        .join(engagement,      "user_id", "left")
        .join(rating_features, "user_id", "left")
        .fillna({
            "total_spend":         0.0,
            "purchase_frequency":  0,
            "avg_order_value":     0.0,
            "recency_days":        365,
            "category_diversity":  0,
            "num_sessions":        0,
            "num_views":           0,
            "num_clicks":          0,
            "num_carts":           0,
            "num_searches":        0,
            "num_wishlists":       0,
            "avg_session_duration":0.0,
            "avg_rating_given":    3.0,
            "num_reviews":         0,
            "return_rate":         0.0,
        })
    )

    # ── Assemble and scale feature vector ───────────
    feature_cols = [
        "total_spend", "purchase_frequency", "avg_order_value",
        "recency_days", "category_diversity",
        "num_sessions", "num_views", "num_carts",
        "avg_rating_given", "return_rate",
    ]

    assembler = VectorAssembler(inputCols=feature_cols, outputCol="features_raw")
    scaler    = StandardScaler(
        inputCol="features_raw", outputCol="features_scaled",
        withStd=True, withMean=True
    )

    customer_features = assembler.transform(customer_features)
    scaler_model      = scaler.fit(customer_features)
    customer_features = scaler_model.transform(customer_features)

    count = customer_features.count()
    logger.info(f"  Customer features: {count:,} users with {len(feature_cols)} features each")

    write_parquet(customer_features, curated_path("customer_features"), mode="overwrite")
    return customer_features


def build_product_features(spark: SparkSession) -> DataFrame:
    """
    Build product feature summary for content-based cold-start fallback
    and product analytics.
    """
    logger.info("Building product features...")

    products     = spark.read.parquet(cleaned_path("products"))
    events       = spark.read.parquet(cleaned_path("events"))
    transactions = spark.read.parquet(cleaned_path("transactions"))
    reviews      = spark.read.parquet(cleaned_path("reviews"))

    # Event counts per product
    event_counts = (
        events
        .groupBy("product_id")
        .agg(
            F.count(F.when(F.col("event_type") == "view",     True)).alias("view_count"),
            F.count(F.when(F.col("event_type") == "click",    True)).alias("click_count"),
            F.count(F.when(F.col("event_type") == "cart_add", True)).alias("cart_count"),
            F.count(F.when(F.col("event_type") == "purchase", True)).alias("purchase_event_count"),
            F.countDistinct("user_id").alias("unique_users"),
        )
    )

    # Transaction aggregates per product
    txn_agg = (
        transactions
        .filter(F.col("status") == "completed")
        .groupBy("product_id")
        .agg(
            F.sum("final_price").alias("total_revenue"),
            F.count("transaction_id").alias("total_orders"),
            F.avg("final_price").alias("avg_sale_price"),
            F.sum("quantity").alias("total_quantity_sold"),
        )
    )

    # Review aggregates
    review_agg = (
        reviews
        .groupBy("product_id")
        .agg(
            F.avg("rating").alias("review_avg_rating"),
            F.count("review_id").alias("review_count"),
        )
    )

    product_features = (
        products
        .join(event_counts, "product_id", "left")
        .join(txn_agg,      "product_id", "left")
        .join(review_agg,   "product_id", "left")
        .withColumn(
            "conversion_rate",
            F.when(
                F.col("view_count") > 0,
                F.col("total_orders").cast(DoubleType()) / F.col("view_count")
            ).otherwise(0.0)
        )
        .withColumn(
            "popularity_score",
            F.coalesce(F.col("view_count"), F.lit(0)) * 1.0 +
            F.coalesce(F.col("cart_count"), F.lit(0)) * 3.0 +
            F.coalesce(F.col("total_orders"), F.lit(0)) * 5.0
        )
        .fillna({
            "view_count": 0, "click_count": 0, "cart_count": 0,
            "purchase_event_count": 0, "unique_users": 0,
            "total_revenue": 0.0, "total_orders": 0,
            "avg_sale_price": 0.0, "total_quantity_sold": 0,
            "review_avg_rating": 3.0, "review_count": 0,
            "conversion_rate": 0.0, "popularity_score": 0.0,
        })
    )

    write_parquet(product_features, curated_path("product_analytics"), mode="overwrite")
    return product_features


def main():
    spark = get_spark_session("ECommerce-FeatureEngineering")
    t0 = time.time()

    logger.info("=== FEATURE ENGINEERING JOB STARTED ===")

    interaction_matrix = build_interaction_matrix(spark)
    customer_features  = build_customer_features(spark)
    product_features   = build_product_features(spark)

    elapsed = time.time() - t0
    logger.info(f"=== FEATURE ENGINEERING COMPLETE in {elapsed:.2f}s ===")

    # Write job metadata
    try:
        rows = [(
            "feature_engineering_job",
            datetime.now().isoformat(),
            "{}",
            "completed",
            interaction_matrix.count() + customer_features.count(),
            round(elapsed, 2),
        )]
        meta_df = spark.createDataFrame(
            rows,
            ["job_name", "run_at", "details", "status", "total_records", "duration_seconds"]
        )
        meta_df.write.mode("append").jdbc(
            get_jdbc_url(), "pipeline_runs", properties=get_jdbc_properties()
        )
    except Exception as e:
        logger.warning(f"Metadata write failed: {e}")

    spark.stop()


if __name__ == "__main__":
    main()
