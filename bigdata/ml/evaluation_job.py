#!/usr/bin/env python3
"""
Model Evaluation Job
=====================
Loads the trained ALS model and runs a comprehensive offline evaluation
over the full test set, computing all ranking metrics and saving results.

Designed to be run independently from recommendation_job.py to support
model refreshes and A/B comparisons.
"""

import os
import sys
import json
import math
import logging
from datetime import datetime

sys.path.insert(0, "/bigdata")

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType
from pyspark.sql.window import Window
from pyspark.ml.recommendation import ALSModel
from pyspark.ml.evaluation import RegressionEvaluator

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import curated_path, model_path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("evaluation_job")

K_VALUES = [5, 10, 20]


def load_model_and_data(spark: SparkSession):
    model   = ALSModel.load(model_path("als"))
    interactions = spark.read.parquet(f"{curated_path('interaction_matrix')}/data")
    _, test_df = interactions.randomSplit([0.8, 0.2], seed=42)
    return model, interactions, test_df


def compute_all_metrics(model: ALSModel, test_df: DataFrame, k: int) -> dict:
    """Full evaluation at a given K."""
    # RMSE
    predictions = model.transform(test_df)
    clean_preds = predictions.filter(F.col("prediction").isNotNull() & ~F.isnan("prediction"))

    rmse = RegressionEvaluator(
        metricName="rmse",
        labelCol="composite_score",
        predictionCol="prediction"
    ).evaluate(clean_preds)

    # Relevant items per user (score >= threshold)
    relevant = (
        test_df
        .filter(F.col("composite_score") >= 3.0)
        .groupBy("user_idx")
        .agg(
            F.collect_set("product_idx").alias("relevant_items"),
            F.count("product_idx").alias("n_relevant"),
        )
    )

    # Top-K recs for test users
    test_users = test_df.select("user_idx").distinct()
    recs = model.recommendForUserSubset(test_users, k)

    recs_flat = (
        recs
        .select("user_idx", F.posexplode("recommendations").alias("rank_0", "rec"))
        .select(
            "user_idx",
            (F.col("rank_0") + 1).alias("rank"),
            F.col("rec.product_idx").alias("pred_product_idx"),
            F.col("rec.rating").alias("pred_score"),
        )
    )

    eval_df = (
        recs_flat
        .join(relevant, "user_idx", "left")
        .withColumn("relevant_items", F.coalesce(F.col("relevant_items"), F.array()))
        .withColumn("n_relevant",     F.coalesce(F.col("n_relevant"),     F.lit(0)))
        .withColumn(
            "is_hit",
            F.array_contains(F.col("relevant_items"), F.col("pred_product_idx")).cast(IntegerType())
        )
        .cache()
    )

    # Precision@K
    precision = (
        eval_df.groupBy("user_idx")
        .agg((F.sum("is_hit").cast(DoubleType()) / k).alias("p"))
        .agg(F.avg("p")).collect()[0][0]
    )

    # Recall@K
    recall = (
        eval_df.groupBy("user_idx", "n_relevant")
        .agg(F.sum("is_hit").alias("hits"))
        .withColumn("r",
            F.when(F.col("n_relevant") > 0,
                F.col("hits").cast(DoubleType()) / F.col("n_relevant")
            ).otherwise(0.0)
        )
        .agg(F.avg("r")).collect()[0][0]
    )

    # F1@K
    p_val = float(precision or 0)
    r_val = float(recall or 0)
    f1 = 2 * p_val * r_val / max(p_val + r_val, 1e-9)

    # Cumulative hits with running position
    w_running = Window.partitionBy("user_idx").orderBy("rank").rowsBetween(Window.unboundedPreceding, 0)
    eval_with_cumhits = eval_df.withColumn("cumhits", F.sum("is_hit").over(w_running))

    # MAP@K
    map_df = (
        eval_with_cumhits
        .withColumn("prec_at_rank",
            F.when(F.col("is_hit") == 1,
                F.col("cumhits").cast(DoubleType()) / F.col("rank")
            ).otherwise(0.0)
        )
        .groupBy("user_idx", "n_relevant")
        .agg(F.sum("prec_at_rank").alias("sum_prec"))
        .withColumn("denom", F.least(F.col("n_relevant"), F.lit(k)).cast(DoubleType()))
        .withColumn("ap", F.when(F.col("denom") > 0, F.col("sum_prec") / F.col("denom")).otherwise(0.0))
        .agg(F.avg("ap")).collect()[0][0]
    )

    # NDCG@K
    ideal_dcg = sum(1.0 / math.log2(r + 2) for r in range(k))
    ndcg_df = (
        eval_df
        .withColumn("dg", F.col("is_hit").cast(DoubleType()) / F.log2(F.col("rank").cast(DoubleType()) + F.lit(1.0)))
        .groupBy("user_idx")
        .agg(F.sum("dg").alias("dcg"))
        .withColumn("ndcg", F.col("dcg") / F.lit(ideal_dcg))
        .agg(F.avg("ndcg")).collect()[0][0]
    )

    eval_df.unpersist()

    return {
        "k":              k,
        "rmse":           round(rmse, 4),
        f"precision@{k}": round(float(precision or 0), 4),
        f"recall@{k}":    round(float(recall    or 0), 4),
        f"f1@{k}":        round(f1,              4),
        f"map@{k}":       round(float(map_df     or 0), 4),
        f"ndcg@{k}":      round(float(ndcg_df    or 0), 4),
    }


def main():
    spark = get_spark_session("ECommerce-Evaluation")
    logger.info("=== EVALUATION JOB STARTED ===")

    model, interactions, test_df = load_model_and_data(spark)
    test_df.cache()
    all_metrics = {}

    for k in K_VALUES:
        logger.info(f"Evaluating at K={k}...")
        m = compute_all_metrics(model, test_df, k)
        all_metrics.update(m)
        logger.info(f"  K={k}: Precision={m[f'precision@{k}']}, "
                    f"Recall={m[f'recall@{k}']}, MAP={m[f'map@{k}']}, NDCG={m[f'ndcg@{k}']}")

    test_df.unpersist()

    # Save to PostgreSQL
    eval_rows = [{"k": k, **{key: val for key, val in all_metrics.items() if str(k) in key or key == "rmse"}}
                 for k in K_VALUES]
    eval_df = spark.createDataFrame(eval_rows)
    try:
        eval_df.write.mode("overwrite").jdbc(
            get_jdbc_url(), "ml_evaluation_results", properties=get_jdbc_properties()
        )
        logger.info("Evaluation results saved to PostgreSQL")
    except Exception as e:
        logger.warning(f"PostgreSQL write: {e}")

    logger.info("=== EVALUATION COMPLETE ===")
    logger.info(json.dumps(all_metrics, indent=2))
    spark.stop()


if __name__ == "__main__":
    main()
