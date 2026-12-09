#!/usr/bin/env python3
"""
K-Means Customer Segmentation Job
===================================
Clusters customers using K-Means (Spark MLlib) on behavioural features
built by feature_engineering_job.py.

Pipeline:
  customer_features (scaled)  →  K-Means  →  cluster assignment  →
  cluster characterization  →  interpretable segment labels  →
  PostgreSQL + HDFS

Evaluation:
  - Silhouette Score (how well-separated clusters are)
  - Within-cluster sum of squared distances
  - Cluster statistics (mean of each feature per cluster)

Segment labels are derived from cluster statistics, NOT hardcoded.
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
from pyspark.sql.types import DoubleType
from pyspark.ml.clustering import KMeans, KMeansModel
from pyspark.ml.evaluation import ClusteringEvaluator
from pyspark.ml.feature import VectorAssembler, StandardScaler

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties
from utils.hdfs_utils import curated_path, model_path, write_parquet

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("segmentation_job")

KMEANS_K        = int(os.getenv("KMEANS_K",        "6"))
KMEANS_MAX_ITER = int(os.getenv("KMEANS_MAX_ITER", "50"))
KMEANS_SEED     = int(os.getenv("KMEANS_SEED",     "42"))

FEATURE_COLS = [
    "total_spend",
    "purchase_frequency",
    "avg_order_value",
    "recency_days",
    "category_diversity",
    "num_sessions",
    "num_views",
    "num_carts",
    "avg_rating_given",
    "return_rate",
]


def elbow_method(spark: SparkSession, df: DataFrame, k_range: range) -> dict:
    """
    Run K-Means for k in k_range, recording WSSSE (elbow method).
    Used to determine optimal k; results logged for viva demonstration.
    """
    logger.info("Running elbow method analysis...")
    wssse_results = {}

    for k in k_range:
        km = KMeans(
            k=k, maxIter=20, seed=KMEANS_SEED,
            featuresCol="features_scaled", predictionCol="cluster"
        )
        m = km.fit(df)
        wssse = m.summary.trainingCost
        wssse_results[k] = round(wssse, 4)
        logger.info(f"  k={k}: WSSSE={wssse:.4f}")

    return wssse_results


def train_kmeans(df: DataFrame) -> tuple:
    """Train K-Means with the configured k, return (model, duration)."""
    logger.info(f"Training K-Means: k={KMEANS_K}, maxIter={KMEANS_MAX_ITER}")

    km = KMeans(
        k=KMEANS_K,
        maxIter=KMEANS_MAX_ITER,
        seed=KMEANS_SEED,
        featuresCol="features_scaled",
        predictionCol="cluster",
        distanceMeasure="euclidean",
    )

    t0 = time.time()
    model = km.fit(df)
    duration = time.time() - t0
    logger.info(f"  K-Means training complete in {duration:.2f}s")
    logger.info(f"  WSSSE: {model.summary.trainingCost:.4f}")

    return model, duration


def evaluate_clustering(model: KMeansModel, clustered_df: DataFrame) -> dict:
    """
    Compute silhouette score and cluster size distribution.
    The silhouette score measures how similar an object is to its own cluster
    compared to other clusters. Range: [-1, 1], higher is better.
    """
    logger.info("Evaluating clustering quality...")

    evaluator = ClusteringEvaluator(
        predictionCol="cluster",
        featuresCol="features_scaled",
        metricName="silhouette",
        distanceMeasure="squaredEuclidean",
    )
    silhouette = evaluator.evaluate(clustered_df)
    logger.info(f"  Silhouette Score: {silhouette:.4f}")

    # Cluster size distribution
    cluster_sizes = (
        clustered_df
        .groupBy("cluster")
        .count()
        .orderBy("cluster")
        .collect()
    )
    sizes = {row["cluster"]: row["count"] for row in cluster_sizes}

    return {
        "silhouette_score": round(silhouette, 4),
        "wssse":            round(model.summary.trainingCost, 4),
        "cluster_sizes":    sizes,
        "k":                KMEANS_K,
    }


def characterize_clusters(clustered_df: DataFrame) -> DataFrame:
    """
    Compute per-cluster statistics for each raw feature.
    These statistics are used to derive meaningful segment labels.
    """
    logger.info("Characterizing clusters...")

    agg_exprs = []
    for col in FEATURE_COLS:
        if col in clustered_df.columns:
            agg_exprs.extend([
                F.avg(col).alias(f"avg_{col}"),
                F.stddev(col).alias(f"std_{col}"),
                F.percentile_approx(col, 0.5).alias(f"median_{col}"),
            ])

    agg_exprs.append(F.count("user_id").alias("cluster_size"))
    agg_exprs.append(F.sum("total_spend").alias("total_cluster_spend"))

    cluster_stats = (
        clustered_df
        .groupBy("cluster")
        .agg(*agg_exprs)
        .orderBy("cluster")
    )
    return cluster_stats


def derive_segment_labels(cluster_stats: DataFrame) -> dict:
    """
    Derive human-readable segment labels from measured cluster statistics.
    Labels are NOT hardcoded — they are derived from relative rankings.

    Strategy:
      1. Collect cluster stats to driver (small — only KMEANS_K rows)
      2. Rank clusters on key dimensions
      3. Assign label based on combination of ranks

    This approach means labels will differ across different datasets,
    which is the correct behaviour for an adaptive segmentation system.
    """
    logger.info("Deriving segment labels from cluster statistics...")

    rows = cluster_stats.collect()
    n = len(rows)

    # Extract key metrics for labelling
    metrics = {}
    for row in rows:
        cluster_id = row["cluster"]
        metrics[cluster_id] = {
            "avg_spend":        float(row.get("avg_total_spend",        0) or 0),
            "avg_frequency":    float(row.get("avg_purchase_frequency", 0) or 0),
            "avg_recency":      float(row.get("avg_recency_days",       999) or 999),
            "avg_sessions":     float(row.get("avg_num_sessions",       0) or 0),
            "avg_aov":          float(row.get("avg_avg_order_value",    0) or 0),
            "cluster_size":     int(row.get("cluster_size",             0) or 0),
        }

    # Rank each cluster on spend and frequency (1 = highest)
    sorted_by_spend = sorted(metrics.keys(), key=lambda c: metrics[c]["avg_spend"],     reverse=True)
    sorted_by_freq  = sorted(metrics.keys(), key=lambda c: metrics[c]["avg_frequency"], reverse=True)
    sorted_by_rec   = sorted(metrics.keys(), key=lambda c: metrics[c]["avg_recency"],   reverse=False)  # lower = more recent

    spend_rank   = {c: i for i, c in enumerate(sorted_by_spend)}
    freq_rank    = {c: i for i, c in enumerate(sorted_by_freq)}
    recency_rank = {c: i for i, c in enumerate(sorted_by_rec)}

    labels = {}
    descriptions = {}
    colors = {}

    label_pool = [
        ("Champions",          "High spend, high frequency, recent activity",              "#22c55e"),
        ("Loyal Customers",    "Regular buyers with consistent spend",                     "#3b82f6"),
        ("High-Value Potentials","High average order value, growing engagement",           "#8b5cf6"),
        ("At-Risk Customers",  "Previously active but declining recent engagement",        "#f59e0b"),
        ("Occasional Shoppers","Infrequent buyers with moderate spend",                    "#ec4899"),
        ("New / Dormant",      "Low engagement and spend, likely new or inactive",         "#6b7280"),
    ]

    # Simple composite rank: sum of spend + frequency + recency ranks
    composite = {
        c: spend_rank[c] + freq_rank[c] + recency_rank[c]
        for c in metrics.keys()
    }
    sorted_composite = sorted(composite.keys(), key=lambda c: composite[c])

    for rank_pos, cluster_id in enumerate(sorted_composite):
        label_idx = min(rank_pos, len(label_pool) - 1)
        label, desc, color = label_pool[label_idx]
        labels[cluster_id]       = label
        descriptions[cluster_id] = desc
        colors[cluster_id]       = color

        m = metrics[cluster_id]
        logger.info(
            f"  Cluster {cluster_id} → '{label}': "
            f"spend={m['avg_spend']:.2f}, freq={m['avg_frequency']:.2f}, "
            f"recency={m['avg_recency']:.0f}d, size={m['cluster_size']:,}"
        )

    return {"labels": labels, "descriptions": descriptions, "colors": colors, "metrics": metrics}


def build_segment_summary(
    clustered_df: DataFrame,
    cluster_stats: DataFrame,
    label_info: dict,
) -> DataFrame:
    """
    Build a final segment summary table for the serving layer:
    one row per cluster with all KPIs + derived label.
    """
    labels       = label_info["labels"]
    descriptions = label_info["descriptions"]
    colors       = label_info["colors"]

    # Broadcast label lookups
    label_map  = F.create_map(*[x for pair in [(F.lit(k), F.lit(v)) for k, v in labels.items()] for x in pair])
    desc_map   = F.create_map(*[x for pair in [(F.lit(k), F.lit(v)) for k, v in descriptions.items()] for x in pair])
    color_map  = F.create_map(*[x for pair in [(F.lit(k), F.lit(v)) for k, v in colors.items()] for x in pair])

    segment_summary = (
        cluster_stats
        .withColumn("segment_name",  label_map[F.col("cluster")])
        .withColumn("description",   desc_map[F.col("cluster")])
        .withColumn("color",         color_map[F.col("cluster")])
        .withColumn("generated_at",  F.current_timestamp())
    )
    return segment_summary


def main():
    spark = get_spark_session("ECommerce-Segmentation")
    job_start = time.time()
    logger.info("=== K-MEANS SEGMENTATION JOB STARTED ===")

    # Load customer features (already scaled in feature engineering)
    customer_features = spark.read.parquet(curated_path("customer_features"))
    n_customers = customer_features.count()
    logger.info(f"  Customers to segment: {n_customers:,}")

    # ── Elbow method (k=2..8 to find elbow) ──
    # Run on a sample to keep it fast during demo
    sample_frac = min(1.0, 100_000 / max(n_customers, 1))
    sample_df = customer_features.sample(fraction=sample_frac, seed=42).cache()

    wssse_results = elbow_method(spark, sample_df, range(2, 9))

    # ── Train final K-Means ───────────────────
    model, train_duration = train_kmeans(customer_features)

    # Assign clusters
    clustered_df = model.transform(customer_features)
    clustered_df.cache()

    # ── Evaluate ─────────────────────────────
    eval_metrics = evaluate_clustering(model, clustered_df)
    logger.info(f"  Silhouette: {eval_metrics['silhouette_score']}")

    # ── Characterize clusters ─────────────────
    cluster_stats = characterize_clusters(clustered_df)
    cluster_stats.cache()

    # ── Derive labels ─────────────────────────
    label_info = derive_segment_labels(cluster_stats)

    # ── Build segment summary ─────────────────
    segment_summary = build_segment_summary(clustered_df, cluster_stats, label_info)

    # ── Save outputs ──────────────────────────
    # Customer → cluster assignments
    assignments = (
        clustered_df
        .select("user_id", "cluster", "total_spend", "purchase_frequency",
                "avg_order_value", "recency_days", "category_diversity",
                "num_sessions", "num_views", "num_carts",
                "avg_rating_given", "return_rate")
    )

    # Add label to assignments
    label_map_expr = F.create_map(*[
        x for pair in [(F.lit(k), F.lit(v)) for k, v in label_info["labels"].items()]
        for x in pair
    ])
    assignments = assignments.withColumn("segment_name", label_map_expr[F.col("cluster")])

    write_parquet(assignments,     curated_path("customer_segments") + "/assignments", mode="overwrite")
    write_parquet(segment_summary, curated_path("customer_segments") + "/summary",     mode="overwrite")

    # PostgreSQL serving layer
    try:
        assignments.write.mode("overwrite").jdbc(
            get_jdbc_url(), "customer_segments", properties=get_jdbc_properties()
        )
        segment_summary.write.mode("overwrite").jdbc(
            get_jdbc_url(), "segment_summary", properties=get_jdbc_properties()
        )
        logger.info("Segments written to PostgreSQL")
    except Exception as e:
        logger.warning(f"PostgreSQL write: {e}")

    # Save model
    model.write().overwrite().save(model_path("kmeans"))
    logger.info(f"Model saved to {model_path('kmeans')}")

    # Persist model metadata
    total_elapsed = time.time() - job_start
    model_meta = [{
        "model_id":             "kmeans_v1",
        "model_type":           "KMeans",
        "training_timestamp":   datetime.now().isoformat(),
        "dataset_version":      "latest",
        "k":                    KMEANS_K,
        "max_iter":             KMEANS_MAX_ITER,
        "silhouette_score":     eval_metrics["silhouette_score"],
        "wssse":                eval_metrics["wssse"],
        "training_records":     n_customers,
        "training_duration_s":  round(train_duration, 2),
        "elbow_results":        json.dumps(wssse_results),
        "cluster_sizes":        json.dumps({str(k): v for k, v in eval_metrics["cluster_sizes"].items()}),
        "segment_labels":       json.dumps(label_info["labels"]),
        "model_path":           model_path("kmeans"),
        "status":               "active",
    }]

    try:
        meta_df = spark.createDataFrame(model_meta)
        meta_df.write.mode("append").jdbc(
            get_jdbc_url(), "ml_models", properties=get_jdbc_properties()
        )

        runs_df = spark.createDataFrame([(
            "segmentation_job",
            datetime.now().isoformat(),
            json.dumps(eval_metrics),
            "completed",
            n_customers,
            round(total_elapsed, 2),
        )], ["job_name", "run_at", "details", "status", "total_records", "duration_seconds"])
        runs_df.write.mode("append").jdbc(
            get_jdbc_url(), "pipeline_runs", properties=get_jdbc_properties()
        )
    except Exception as e:
        logger.warning(f"Metadata write: {e}")

    sample_df.unpersist()
    clustered_df.unpersist()
    cluster_stats.unpersist()

    logger.info(f"""
╔══════════════════════════════════════════════════════╗
║   SEGMENTATION JOB COMPLETE                          ║
╠══════════════════════════════════════════════════════╣
║  Customers:       {n_customers:>10,}                       ║
║  Clusters:        {KMEANS_K:>10}                       ║
║  Silhouette:      {eval_metrics['silhouette_score']:>10.4f}                       ║
║  Training time:   {train_duration:>10.2f}s                      ║
║  Total time:      {total_elapsed:>10.2f}s                      ║
╚══════════════════════════════════════════════════════╝
    """)
    spark.stop()


if __name__ == "__main__":
    main()
