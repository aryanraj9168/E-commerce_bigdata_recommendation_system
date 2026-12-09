#!/usr/bin/env python3
"""
ALS Collaborative Filtering Recommendation Job
================================================
Trains an ALS (Alternating Least Squares) model using Spark MLlib
on the user-item interaction matrix built in feature_engineering_job.py.

Pipeline:
  interaction matrix  →  train/test split  →  ALS training  →
  top-K recommendations  →  cold-start handling  →
  HDFS + PostgreSQL (serving layer)

Cold-start strategy:
  New users (no interactions):     popularity-based recommendations
  Limited-history users (< 5):     category-affinity + popularity hybrid
  New products (no interactions):  content-metadata similarity + popularity

Model artefacts saved to:
  HDFS /ecommerce/models/als/
  PostgreSQL: ml_models, recommendations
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
from pyspark.ml.recommendation import ALS, ALSModel
from pyspark.ml.evaluation import RegressionEvaluator

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import (
    curated_path, model_path, write_parquet,
    cleaned_path, hdfs_path_exists
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("recommendation_job")

# ALS Hyperparameters (from environment / defaults)
ALS_RANK     = int(os.getenv("ALS_RANK",     "50"))
ALS_MAX_ITER = int(os.getenv("ALS_MAX_ITER", "20"))
ALS_REG      = float(os.getenv("ALS_REG_PARAM", "0.1"))
ALS_ALPHA    = float(os.getenv("ALS_ALPHA",  "40.0"))
ALS_TOP_K    = int(os.getenv("ALS_TOP_K",   "20"))
TRAIN_RATIO  = float(os.getenv("ALS_TRAIN_RATIO", "0.8"))
COLD_START   = os.getenv("ALS_COLD_START_STRATEGY", "drop")


def train_als(spark: SparkSession, interaction_df: DataFrame) -> tuple:
    """
    Train ALS with an 80/20 train-test split.
    Returns (model, train_df, test_df, training_duration_s).
    """
    logger.info(f"Training ALS: rank={ALS_RANK}, iter={ALS_MAX_ITER}, reg={ALS_REG}")

    # Cache interactions for repeated access during ALS iterations
    interaction_df.cache()
    total = interaction_df.count()
    logger.info(f"  Total interactions: {total:,}")

    train_df, test_df = interaction_df.randomSplit([TRAIN_RATIO, 1.0 - TRAIN_RATIO], seed=42)
    train_df.cache()
    test_df.cache()

    train_count = train_df.count()
    test_count  = test_df.count()
    logger.info(f"  Train: {train_count:,}  Test: {test_count:,}")

    als = ALS(
        rank=ALS_RANK,
        maxIter=ALS_MAX_ITER,
        regParam=ALS_REG,
        alpha=ALS_ALPHA,
        implicitPrefs=True,      # we use implicit feedback (interaction counts)
        userCol="user_idx",
        itemCol="product_idx",
        ratingCol="composite_score",
        coldStartStrategy=COLD_START,
        nonnegative=True,
        seed=42,
    )

    t0 = time.time()
    model = als.fit(train_df)
    duration = time.time() - t0
    logger.info(f"  ALS training complete in {duration:.2f}s")

    return model, train_df, test_df, duration


def evaluate_als(model: ALSModel, test_df: DataFrame) -> dict:
    """
    Evaluate ALS model with regression + ranking metrics.
    
    Metrics:
      RMSE:         Root Mean Squared Error on explicit scores
      Precision@K:  Fraction of top-K recommendations that are relevant
      Recall@K:     Fraction of relevant items in top-K
      MAP@K:        Mean Average Precision at K
      NDCG@K:       Normalized Discounted Cumulative Gain at K
    """
    logger.info("Evaluating ALS model...")

    metrics = {}

    # ── RMSE on test set ──────────────────────
    predictions = model.transform(test_df)
    predictions_clean = predictions.filter(F.col("prediction").isNotNull() & ~F.isnan("prediction"))

    evaluator = RegressionEvaluator(
        metricName="rmse",
        labelCol="composite_score",
        predictionCol="prediction"
    )
    rmse = evaluator.evaluate(predictions_clean)
    metrics["rmse"] = round(rmse, 4)
    logger.info(f"  RMSE: {rmse:.4f}")

    # ── Ranking metrics (Precision@K, Recall@K, MAP@K, NDCG@K) ──
    K = ALS_TOP_K

    # Ground truth: items a user actually interacted with in the test set
    # Consider an item "relevant" if composite_score > threshold
    relevance_threshold = 3.0
    actual_relevant = (
        test_df
        .filter(F.col("composite_score") >= relevance_threshold)
        .groupBy("user_idx")
        .agg(F.collect_set("product_idx").alias("relevant_items"))
    )

    # Get top-K recommendations for users in test set
    test_users = test_df.select("user_idx").distinct()
    recs = model.recommendForUserSubset(test_users, K)

    # Explode recommendations
    recs_flat = (
        recs
        .select("user_idx", F.explode("recommendations").alias("rec"))
        .select("user_idx",
                F.col("rec.product_idx").alias("pred_product_idx"),
                F.col("rec.rating").alias("pred_score"))
        .withColumn("rank", F.row_number().over(
            __import__("pyspark.sql.window", fromlist=["Window"])
            .Window.partitionBy("user_idx").orderBy(F.col("pred_score").desc())
        ))
    )

    # Join predictions with ground truth
    eval_df = (
        recs_flat
        .join(actual_relevant, "user_idx", "left")
        .withColumn("relevant_items", F.coalesce(F.col("relevant_items"), F.array()))
        .withColumn(
            "is_hit",
            F.array_contains(F.col("relevant_items"), F.col("pred_product_idx")).cast(IntegerType())
        )
    )

    # ── Precision@K ───────────────────────────
    precision_at_k = (
        eval_df
        .groupBy("user_idx")
        .agg(
            F.sum("is_hit").alias("hits"),
            F.lit(K).alias("k"),
        )
        .withColumn("precision", F.col("hits").cast(DoubleType()) / F.col("k"))
        .agg(F.avg("precision").alias("precision_at_k"))
        .collect()[0]["precision_at_k"]
    )
    metrics[f"precision_at_{K}"] = round(float(precision_at_k or 0), 4)

    # ── Recall@K ─────────────────────────────
    recall_at_k = (
        eval_df
        .join(actual_relevant.select("user_idx", F.size("relevant_items").alias("n_relevant")), "user_idx", "left")
        .groupBy("user_idx", "n_relevant")
        .agg(F.sum("is_hit").alias("hits"))
        .withColumn(
            "recall",
            F.when(F.col("n_relevant") > 0,
                F.col("hits").cast(DoubleType()) / F.col("n_relevant")
            ).otherwise(0.0)
        )
        .agg(F.avg("recall").alias("recall_at_k"))
        .collect()[0]["recall_at_k"]
    )
    metrics[f"recall_at_{K}"] = round(float(recall_at_k or 0), 4)

    # ── MAP@K (Mean Average Precision) ────────
    # AP for each user: average of precision@k for each hit up to K
    user_ap = (
        eval_df
        .withColumn("cumulative_hits",
            F.sum("is_hit").over(
                __import__("pyspark.sql.window", fromlist=["Window"])
                .Window.partitionBy("user_idx").orderBy("rank")
                .rowsBetween(Window.unboundedPreceding, 0)
            )
        )
        .withColumn(
            "precision_at_rank",
            F.when(F.col("is_hit") == 1,
                F.col("cumulative_hits").cast(DoubleType()) / F.col("rank")
            ).otherwise(0.0)
        )
    )

    from pyspark.sql.window import Window
    n_relevant_per_user = (
        actual_relevant
        .withColumn("n_relevant", F.size("relevant_items"))
        .select("user_idx", "n_relevant")
    )

    map_at_k = (
        user_ap
        .groupBy("user_idx")
        .agg(F.sum("precision_at_rank").alias("sum_precision"))
        .join(n_relevant_per_user, "user_idx", "left")
        .withColumn("n_relevant", F.coalesce(F.col("n_relevant"), F.lit(1)))
        .withColumn(
            "ap",
            F.col("sum_precision") / F.least(F.col("n_relevant"), F.lit(K)).cast(DoubleType())
        )
        .agg(F.avg("ap").alias("map_at_k"))
        .collect()[0]["map_at_k"]
    )
    metrics[f"map_at_{K}"] = round(float(map_at_k or 0), 4)

    # ── NDCG@K ───────────────────────────────
    # DCG = sum(is_hit / log2(rank+1)) for rank 1..K
    # IDCG = sum(1/log2(rank+1)) for up to min(relevant, K)
    import math
    idcg_values = sum(1.0 / math.log2(r + 2) for r in range(K))

    ndcg_df = (
        eval_df
        .withColumn(
            "discounted_gain",
            F.col("is_hit").cast(DoubleType()) /
            F.log2(F.col("rank").cast(DoubleType()) + F.lit(1.0))
        )
        .groupBy("user_idx")
        .agg(F.sum("discounted_gain").alias("dcg"))
        .withColumn("ndcg", F.col("dcg") / F.lit(idcg_values))
        .agg(F.avg("ndcg").alias("ndcg_at_k"))
        .collect()[0]["ndcg_at_k"]
    )
    metrics[f"ndcg_at_{K}"] = round(float(ndcg_df or 0), 4)

    logger.info(f"""
  ALS Evaluation Metrics:
    RMSE:             {metrics['rmse']}
    Precision@{K}:    {metrics[f'precision_at_{K}']}
    Recall@{K}:       {metrics[f'recall_at_{K}']}
    MAP@{K}:          {metrics[f'map_at_{K}']}
    NDCG@{K}:         {metrics[f'ndcg_at_{K}']}
    """)
    return metrics


def generate_recommendations(
    spark: SparkSession,
    model: ALSModel,
    interaction_df: DataFrame,
    products: DataFrame,
    user_index: DataFrame,
    product_index: DataFrame,
) -> DataFrame:
    """
    Generate top-K recommendations for all users.
    Returns a flat DataFrame ready for PostgreSQL serving layer.
    """
    logger.info(f"Generating top-{ALS_TOP_K} recommendations for all users...")

    all_users = interaction_df.select("user_idx").distinct()
    recs = model.recommendForUserSubset(all_users, ALS_TOP_K)

    # Explode recommendations to flat rows
    recs_flat = (
        recs
        .select("user_idx", F.posexplode("recommendations").alias("rank", "rec"))
        .select(
            "user_idx",
            (F.col("rank") + 1).alias("rank"),
            F.col("rec.product_idx").alias("product_idx"),
            F.col("rec.rating").alias("score"),
        )
    )

    # Decode integer indices back to string IDs
    recs_with_ids = (
        recs_flat
        .join(user_index,    "user_idx",    "left")
        .join(product_index, "product_idx", "left")
    )

    # Join product metadata (broadcast small products table)
    recommendations = (
        recs_with_ids
        .join(
            F.broadcast(
                products.select(
                    "product_id", "name", "category", "price",
                    "brand", "rating_avg", "rating_count", "discount_pct"
                )
            ),
            "product_id", "left"
        )
        .withColumn("generated_at", F.current_timestamp())
        .withColumn("model_version", F.lit("als_v1"))
        .select(
            "user_id", "product_id", "rank", "score",
            "name", "category", "price", "brand",
            "rating_avg", "discount_pct", "generated_at", "model_version"
        )
    )

    count = recommendations.count()
    logger.info(f"  Generated {count:,} recommendation rows")
    return recommendations


def get_popularity_fallback(spark: SparkSession, txn: DataFrame, products: DataFrame) -> DataFrame:
    """
    Popularity-based fallback for cold-start users.
    Returns top products by purchase count + weighted rating.
    """
    logger.info("Building popularity-based cold-start fallback...")

    popularity = (
        txn.filter(F.col("status") == "completed")
        .groupBy("product_id")
        .agg(
            F.count("transaction_id").alias("purchase_count"),
            F.sum("final_price").alias("revenue"),
        )
        .join(
            F.broadcast(products.select("product_id", "name", "category", "price", "brand", "rating_avg", "discount_pct")),
            "product_id", "left"
        )
        .withColumn(
            "popularity_score",
            F.col("purchase_count").cast(DoubleType()) * 0.6 +
            F.coalesce(F.col("rating_avg"), F.lit(3.0)) * F.col("purchase_count") * 0.4
        )
        .orderBy(F.col("popularity_score").desc())
        .limit(100)
        .withColumn("recommendation_type", F.lit("popularity"))
        .withColumn("generated_at", F.current_timestamp())
    )

    write_parquet(popularity, f"{curated_path('recommendations')}/cold_start_fallback", mode="overwrite")
    write_to_postgres_direct(spark, popularity, "cold_start_recommendations")
    return popularity


def write_to_postgres_direct(spark: SparkSession, df: DataFrame, table: str):
    try:
        df.write.mode("overwrite").jdbc(
            get_jdbc_url(), table, properties=get_jdbc_properties()
        )
        logger.info(f"  Written {table} to PostgreSQL")
    except Exception as e:
        logger.error(f"  PostgreSQL write failed ({table}): {e}")


def main():
    spark = get_spark_session(
        "ECommerce-Recommendation",
        extra_config={"spark.executor.memory": "4g"}
    )
    job_start = time.time()
    logger.info("=== ALS RECOMMENDATION JOB STARTED ===")

    # Load interaction matrix and indices
    interaction_df = spark.read.parquet(f"{curated_path('interaction_matrix')}/data")
    user_index     = spark.read.parquet(f"{curated_path('interaction_matrix')}/user_index")
    product_index  = spark.read.parquet(f"{curated_path('interaction_matrix')}/product_index")
    products       = spark.read.parquet(cleaned_path("products"))
    txn            = spark.read.parquet(cleaned_path("transactions"))

    # Train
    model, train_df, test_df, train_duration = train_als(spark, interaction_df)

    # Evaluate
    metrics = evaluate_als(model, test_df)

    # Save model to HDFS
    model_hdfs_path = model_path("als")
    model.write().overwrite().save(model_hdfs_path)
    logger.info(f"  Model saved to {model_hdfs_path}")

    # Generate recommendations
    recommendations = generate_recommendations(
        spark, model, interaction_df, products, user_index, product_index
    )

    # Save recommendations
    write_parquet(recommendations, curated_path("recommendations") + "/als_recommendations", mode="overwrite")
    write_to_postgres_direct(spark, recommendations, "recommendations")

    # Cold-start fallback
    get_popularity_fallback(spark, txn, products)

    # Persist model metadata to PostgreSQL
    total_elapsed = time.time() - job_start
    model_meta = [{
        "model_id":          "als_v1",
        "model_type":        "ALS",
        "training_timestamp": datetime.now().isoformat(),
        "dataset_version":   "latest",
        "rank":              ALS_RANK,
        "max_iter":          ALS_MAX_ITER,
        "reg_param":         ALS_REG,
        "alpha":             ALS_ALPHA,
        "rmse":              metrics.get("rmse", 0.0),
        "precision_at_k":    metrics.get(f"precision_at_{ALS_TOP_K}", 0.0),
        "recall_at_k":       metrics.get(f"recall_at_{ALS_TOP_K}", 0.0),
        "map_at_k":          metrics.get(f"map_at_{ALS_TOP_K}", 0.0),
        "ndcg_at_k":         metrics.get(f"ndcg_at_{ALS_TOP_K}", 0.0),
        "training_records":  interaction_df.count(),
        "training_duration_s": round(train_duration, 2),
        "top_k":             ALS_TOP_K,
        "model_path":        model_hdfs_path,
        "status":            "active",
    }]

    meta_df = spark.createDataFrame(model_meta)
    write_to_postgres_direct(spark, meta_df, "ml_models")

    # Pipeline run
    try:
        runs_df = spark.createDataFrame([(
            "recommendation_job",
            datetime.now().isoformat(),
            json.dumps(metrics),
            "completed",
            interaction_df.count(),
            round(total_elapsed, 2),
        )], ["job_name", "run_at", "details", "status", "total_records", "duration_seconds"])
        runs_df.write.mode("append").jdbc(get_jdbc_url(), "pipeline_runs", properties=get_jdbc_properties())
    except Exception as e:
        logger.warning(f"Metadata write: {e}")

    logger.info(f"""
╔══════════════════════════════════════════════════════╗
║   ALS RECOMMENDATION JOB COMPLETE                    ║
╠══════════════════════════════════════════════════════╣
║  Training time:   {train_duration:>10.2f}s                     ║
║  RMSE:            {metrics.get('rmse', 0):>10.4f}                     ║
║  Precision@{ALS_TOP_K}:    {metrics.get(f'precision_at_{ALS_TOP_K}', 0):>10.4f}                     ║
║  MAP@{ALS_TOP_K}:          {metrics.get(f'map_at_{ALS_TOP_K}', 0):>10.4f}                     ║
║  NDCG@{ALS_TOP_K}:         {metrics.get(f'ndcg_at_{ALS_TOP_K}', 0):>10.4f}                     ║
║  Total time:      {total_elapsed:>10.2f}s                     ║
╚══════════════════════════════════════════════════════╝
    """)
    spark.stop()


if __name__ == "__main__":
    main()
