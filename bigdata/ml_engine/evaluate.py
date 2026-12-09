"""
Spark ML Engine — Evaluation Harness, Segment-Aware Re-Ranking & MLflow Tracking
================================================================================
Comprehensive offline evaluation: Top-K metrics (NDCG, MAP, Precision, Recall,
Coverage, Diversity), Segment-Aware re-ranking integration, A/B scoring schema,
and MLflow experiment tracking.
"""
from __future__ import annotations

import os
import json
import time
import datetime
import logging
from typing import Dict, Any, Tuple, List, Optional
import numpy as np
import pandas as pd

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType,
    IntegerType, TimestampType
)
from pyspark.ml.recommendation import ALSModel

from bigdata.ml_engine.config import (
    HybridReRankerConfig, MLFLOW_TRACKING_DIR
)

logger = logging.getLogger("ml_engine.evaluate")

# A/B Testing Scoring Table Schema
AB_SCORING_SCHEMA = StructType([
    StructField("user_id", StringType(), False),
    StructField("product_id", StringType(), False),
    StructField("rank", IntegerType(), False),
    StructField("score", DoubleType(), False),
    StructField("model_variant", StringType(), False),
    StructField("model_version", StringType(), False),
    StructField("generated_at", TimestampType(), False),
])


class SegmentAwareReRanker:
    """
    Blends ALS collaborative filtering latent scores with customer segment affinity
    to produce segment-personalized recommendations and handle cold starts.
    """

    def __init__(self, cfg: HybridReRankerConfig = HybridReRankerConfig()):
        self.cfg = cfg
        self.cluster_affinity_map: Dict[int, Dict[str, float]] = {}
        self.cluster_top_items: Dict[int, List[str]] = {}

    def fit_cluster_affinities(
        self,
        interactions_df: DataFrame,
        user_clusters_df: DataFrame,
        top_k_fallback: int = 20
    ):
        """
        Learns the item affinity distribution for each customer segment:
        Affinity(cluster, item) = sum(interaction_scores from users in cluster) / total_cluster_activity
        """
        joined = (
            interactions_df
            .join(user_clusters_df.select("user_id", "cluster_id"), on="user_id", how="inner")
        )

        cluster_item_scores = (
            joined
            .groupBy("cluster_id", "product_id")
            .agg(F.sum("raw_score").alias("cluster_item_sum"))
        )

        # Normalize per cluster to [0, 1]
        pdf = cluster_item_scores.toPandas()
        for cid, group in pdf.groupby("cluster_id"):
            max_score = group["cluster_item_sum"].max()
            affinities = {}
            for _, row in group.iterrows():
                affinities[row["product_id"]] = float(row["cluster_item_sum"] / max_score) if max_score > 0 else 0.0
            self.cluster_affinity_map[int(cid)] = affinities

            # Top items for cold start within this cluster
            top_items = group.sort_values(by="cluster_item_sum", ascending=False)["product_id"].head(top_k_fallback).tolist()
            self.cluster_top_items[int(cid)] = top_items

    def re_rank(
        self,
        user_id: str,
        cluster_id: int,
        als_candidates: List[Tuple[str, float]],
        top_k: int = 10
    ) -> List[Tuple[str, float]]:
        """
        Re-ranks candidate items using linear score fusion:
          Score = beta * ALS_Score + (1 - beta) * Cluster_Affinity
        Falls back to cluster top sellers if user has no ALS candidates.
        """
        if not als_candidates:
            # Cold-start fallback for this specific cluster
            fallback = self.cluster_top_items.get(cluster_id, [])
            if not fallback:
                for k_cid, items in self.cluster_top_items.items():
                    if items:
                        fallback = items
                        break
            return [(item_id, round(1.0 / (idx + 1), 4)) for idx, item_id in enumerate(fallback[:top_k])]

        cluster_aff = self.cluster_affinity_map.get(cluster_id, {})
        re_ranked = []

        max_als = max([score for _, score in als_candidates]) if als_candidates else 1.0
        max_als = max_als if max_als > 0 else 1.0

        for item_id, als_score in als_candidates:
            norm_als = als_score / max_als
            norm_aff = cluster_aff.get(item_id, 0.1)
            hybrid_score = (self.cfg.als_weight * norm_als) + (self.cfg.segment_affinity_weight * norm_aff)
            re_ranked.append((item_id, float(hybrid_score)))

        re_ranked.sort(key=lambda x: x[1], reverse=True)
        return re_ranked[:top_k]


class RecommendationEvaluator:
    """
    Offline evaluation harness measuring Top-K recommendation ranking metrics,
    catalog coverage, and novelty across test holdouts.
    """

    @staticmethod
    def evaluate_test_holdout(
        recommendations: Dict[str, List[str]],
        test_ground_truth: Dict[str, List[str]],
        catalog_items: List[str],
        k: int = 10
    ) -> Dict[str, float]:
        """
        Computes comprehensive evaluation metrics:
        - NDCG@K
        - MAP@K
        - Precision@K
        - Recall@K
        - Catalog Coverage (% of total catalog items recommended)
        - Gini Diversity Index (equality of item recommendation frequency)
        """
        ndcg_list, map_list, prec_list, rec_list = [], [], [], []
        all_recommended_items = []

        for user_id, pred_items in recommendations.items():
            true_items = set(test_ground_truth.get(user_id, []))
            if not true_items:
                continue

            top_preds = pred_items[:k]
            all_recommended_items.extend(top_preds)
            hits = [1 if item in true_items else 0 for item in top_preds]

            # Precision & Recall
            prec = sum(hits) / max(1, len(top_preds))
            rec = sum(hits) / max(1, len(true_items))
            prec_list.append(prec)
            rec_list.append(rec)

            # AP
            hit_count = 0
            prec_sum = 0.0
            for idx, h in enumerate(hits):
                if h:
                    hit_count += 1
                    prec_sum += hit_count / (idx + 1)
            map_list.append(prec_sum / min(len(true_items), k))

            # NDCG
            dcg = sum(h / np.log2(idx + 2) for idx, h in enumerate(hits))
            idcg = sum(1.0 / np.log2(idx + 2) for idx in range(min(len(true_items), k)))
            ndcg_list.append((dcg / idcg) if idcg > 0 else 0.0)

        # Catalog Coverage
        unique_recs = set(all_recommended_items)
        coverage = len(unique_recs) / max(1, len(catalog_items))

        # Gini Diversity Index
        item_counts = pd.Series(all_recommended_items).value_counts().values
        if len(item_counts) > 0:
            n = len(item_counts)
            sorted_counts = np.sort(item_counts)
            index = np.arange(1, n + 1)
            gini = ((2 * np.sum(index * sorted_counts)) / (n * np.sum(sorted_counts))) - ((n + 1) / n)
            diversity = float(1.0 - gini)  # Higher is more evenly distributed
        else:
            diversity = 0.0

        return {
            "ndcg@10": float(np.mean(ndcg_list)) if ndcg_list else 0.0,
            "map@10": float(np.mean(map_list)) if map_list else 0.0,
            "precision@10": float(np.mean(prec_list)) if prec_list else 0.0,
            "recall@10": float(np.mean(rec_list)) if rec_list else 0.0,
            "catalog_coverage": float(coverage),
            "diversity_index": float(diversity),
        }


def log_experiment_to_mlflow(
    experiment_name: str,
    run_name: str,
    params: Dict[str, Any],
    metrics: Dict[str, float],
    artifacts: Optional[Dict[str, pd.DataFrame]] = None
):
    """Logs parameters, evaluation metrics, and tabular artifacts to MLflow."""
    try:
        import mlflow
        os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
        os.environ["MLFLOW_TRACKING_URI"] = f"file:///{MLFLOW_TRACKING_DIR.replace(os.sep, '/')}"
        mlflow.set_experiment(experiment_name)

        with mlflow.start_run(run_name=run_name):
            for k, v in params.items():
                if isinstance(v, (int, float, str, bool)):
                    mlflow.log_param(k, v)
            for k, v in metrics.items():
                if isinstance(v, (int, float)):
                    mlflow.log_metric(k, float(v))

            if artifacts:
                for art_name, art_df in artifacts.items():
                    art_path = os.path.join(MLFLOW_TRACKING_DIR, f"{art_name}.csv")
                    art_df.to_csv(art_path, index=False)
                    mlflow.log_artifact(art_path)
        logger.info(f"Successfully logged experiment run '{run_name}' to MLflow.")
    except Exception as e:
        logger.warning(f"MLflow logging bypassed: {e}")
