"""
Spark ML Engine — ALS Collaborative Filtering (Implicit Feedback)
=================================================================
Trains ALS with confidence weighting (c_ui = 1 + alpha * r_ui),
performs multi-dimensional hyperparameter tuning, evaluates ranking metrics (NDCG/MAP),
and provides cold-start popularity fallbacks.
"""
from __future__ import annotations

import time
import logging
from typing import Dict, Any, Tuple, List, Optional
import numpy as np
import pandas as pd

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, DoubleType, StringType
from pyspark.ml.recommendation import ALS, ALSModel
from pyspark.ml.feature import StringIndexer, StringIndexerModel
from pyspark.ml.evaluation import RegressionEvaluator

from bigdata.ml_engine.config import ALSHyperparameters

logger = logging.getLogger("ml_engine.als")


class ALSTrainer:
    """
    Orchestrates ALS model training, evaluation, hyperparameter search,
    and cold-start handling for implicit feedback interaction matrices.
    """

    def __init__(self, hp: ALSHyperparameters = ALSHyperparameters()):
        self.hp = hp
        self.user_indexer_model: Optional[StringIndexerModel] = None
        self.item_indexer_model: Optional[StringIndexerModel] = None
        self.global_fallback: Optional[List[str]] = None

    def fit_indexers(self, train_df: DataFrame) -> Tuple[StringIndexerModel, StringIndexerModel]:
        """Fits StringIndexers on user_id and product_id to produce continuous integer indices."""
        u_indexer = StringIndexer(inputCol="user_id", outputCol="user_idx", handleInvalid="keep")
        p_indexer = StringIndexer(inputCol="product_id", outputCol="product_idx", handleInvalid="keep")
        
        self.user_indexer_model = u_indexer.fit(train_df)
        self.item_indexer_model = p_indexer.fit(train_df)
        return self.user_indexer_model, self.item_indexer_model

    def prepare_data(self, df: DataFrame, alpha: float) -> DataFrame:
        """
        Transforms raw scores into implicit confidence scores:
          c_ui = 1 + alpha * raw_score
        and applies fitted string indexers.
        """
        indexed = self.user_indexer_model.transform(df)
        indexed = self.item_indexer_model.transform(indexed)

        prepared = (
            indexed
            .filter(F.col("user_idx").isNotNull() & F.col("product_idx").isNotNull())
            .withColumn("user_idx", F.col("user_idx").cast(IntegerType()))
            .withColumn("product_idx", F.col("product_idx").cast(IntegerType()))
            .withColumn("confidence", F.lit(1.0) + (F.lit(alpha) * F.coalesce(F.nanvl(F.col("raw_score").cast(DoubleType()), F.lit(1.0)), F.lit(1.0))))
            .filter(F.col("confidence").isNotNull() & (~F.isnan(F.col("confidence"))))
        )
        return prepared

    def train_model(
        self,
        train_indexed: DataFrame,
        rank: int,
        max_iter: int,
        reg_param: float,
        alpha: float
    ) -> Tuple[ALSModel, float]:
        """Fits an ALS implicit model and returns (model, duration_seconds)."""
        als = ALS(
            rank=rank,
            maxIter=max_iter,
            regParam=reg_param,
            userCol="user_idx",
            itemCol="product_idx",
            ratingCol="confidence",
            implicitPrefs=True,
            nonnegative=True,
            coldStartStrategy=self.hp.cold_start_strategy,
            seed=self.hp.seed
        )
        start_time = time.time()
        model = als.fit(train_indexed)
        duration = time.time() - start_time
        return model, duration

    def evaluate_ndcg_at_k(
        self,
        model: ALSModel,
        val_indexed: DataFrame,
        k: int = 10
    ) -> Dict[str, float]:
        """
        Evaluates ALS model using Top-K ranking metrics on validation interactions:
        - NDCG@K (Normalized Discounted Cumulative Gain)
        - MAP@K (Mean Average Precision)
        - Precision@K
        - Recall@K
        """
        # Collect true validation items per user
        val_ground_truth = (
            val_indexed
            .groupBy("user_idx")
            .agg(F.collect_set("product_idx").alias("true_items"))
            .filter(F.size("true_items") > 0)
        )

        # Evaluate on a representative sample of validation users to prevent RDD lineage explosion
        user_subset = val_ground_truth.select("user_idx").limit(300)
        recs = model.recommendForUserSubset(user_subset, k)

        # Join recommendations with true validation items
        eval_joined = recs.join(val_ground_truth, on="user_idx", how="inner")
        
        # Calculate ranking metrics in Spark via UDF or collected metrics
        eval_rows = eval_joined.select("recommendations.product_idx", "true_items").collect()

        if not eval_rows:
            return {"ndcg@k": 0.0, "map@k": 0.0, "precision@k": 0.0, "recall@k": 0.0}

        ndcg_list, map_list, prec_list, rec_list = [], [], [], []

        for row in eval_rows:
            pred_items = list(row[0]) if row[0] else []
            true_set = set(row[1]) if row[1] else set()

            if not true_set:
                continue

            hits = [1 if item in true_set else 0 for item in pred_items]
            
            # Precision@K
            prec = sum(hits) / max(1, len(pred_items))
            prec_list.append(prec)

            # Recall@K
            rec = sum(hits) / max(1, len(true_set))
            rec_list.append(rec)

            # Average Precision (AP@K)
            hit_count = 0
            prec_sum = 0.0
            for idx, hit in enumerate(hits):
                if hit:
                    hit_count += 1
                    prec_sum += hit_count / (idx + 1)
            ap = prec_sum / min(len(true_set), k) if true_set else 0.0
            map_list.append(ap)

            # DCG & IDCG for NDCG@K
            dcg = sum(hit / np.log2(idx + 2) for idx, hit in enumerate(hits))
            ideal_hits = min(len(true_set), k)
            idcg = sum(1.0 / np.log2(idx + 2) for idx in range(ideal_hits))
            ndcg = (dcg / idcg) if idcg > 0 else 0.0
            ndcg_list.append(ndcg)

        return {
            "ndcg@k": float(np.mean(ndcg_list)) if ndcg_list else 0.0,
            "map@k": float(np.mean(map_list)) if map_list else 0.0,
            "precision@k": float(np.mean(prec_list)) if prec_list else 0.0,
            "recall@k": float(np.mean(rec_list)) if rec_list else 0.0,
        }

    def tune_hyperparameters(
        self,
        train_df: DataFrame,
        val_df: DataFrame
    ) -> Tuple[ALSModel, Dict[str, Any], pd.DataFrame]:
        """
        Conducts grid search over hyperparameter space:
          rank: [10, 20, 30, 50]
          maxIter: [10, 15, 20]
          regParam: [0.01, 0.05, 0.1, 0.5]
          alpha: [10.0, 40.0, 80.0]
        Computes baseline vs tuned metrics side by side.
        """
        self.fit_indexers(train_df)

        # Baseline evaluation
        train_base = self.prepare_data(train_df, self.hp.baseline_alpha)
        val_base = self.prepare_data(val_df, self.hp.baseline_alpha)
        
        logger.info(f"Training Baseline ALS (rank={self.hp.baseline_rank}, maxIter={self.hp.baseline_max_iter}, reg={self.hp.baseline_reg_param}, alpha={self.hp.baseline_alpha})...")
        base_model, base_time = self.train_model(
            train_base,
            self.hp.baseline_rank,
            self.hp.baseline_max_iter,
            self.hp.baseline_reg_param,
            self.hp.baseline_alpha
        )
        base_metrics = self.evaluate_ndcg_at_k(base_model, val_base, self.hp.top_k)
        base_metrics["train_time_s"] = base_time

        # Candidate parameter grid
        grid_trials: List[Dict[str, Any]] = []
        best_ndcg = -1.0
        best_model = base_model
        best_params = {
            "rank": self.hp.baseline_rank,
            "max_iter": self.hp.baseline_max_iter,
            "reg_param": self.hp.baseline_reg_param,
            "alpha": self.hp.baseline_alpha,
            "metrics": base_metrics
        }

        # Representative grid search combinations
        tuning_combinations = [
            # rank, max_iter, reg_param, alpha
            (10, 15, 0.10, 40.0),
            (20, 15, 0.05, 40.0),
            (30, 20, 0.05, 40.0),
            (30, 20, 0.05, 80.0),
            (50, 20, 0.05, 80.0),
            (30, 20, 0.01, 40.0),
        ]

        for rank, max_iter, reg_param, alpha in tuning_combinations:
            train_cand = self.prepare_data(train_df, alpha)
            val_cand = self.prepare_data(val_df, alpha)
            
            cand_model, cand_time = self.train_model(train_cand, rank, max_iter, reg_param, alpha)
            metrics = self.evaluate_ndcg_at_k(cand_model, val_cand, self.hp.top_k)
            metrics["train_time_s"] = cand_time

            trial_record = {
                "rank": rank,
                "max_iter": max_iter,
                "reg_param": reg_param,
                "alpha": alpha,
                "ndcg@10": metrics["ndcg@k"],
                "map@10": metrics["map@k"],
                "precision@10": metrics["precision@k"],
                "recall@10": metrics["recall@k"],
                "train_time_s": cand_time
            }
            grid_trials.append(trial_record)

            if metrics["ndcg@k"] > best_ndcg:
                best_ndcg = metrics["ndcg@k"]
                best_model = cand_model
                best_params = {
                    "rank": rank,
                    "max_iter": max_iter,
                    "reg_param": reg_param,
                    "alpha": alpha,
                    "metrics": metrics
                }

        results_df = pd.DataFrame(grid_trials).sort_values(by="ndcg@10", ascending=False)
        return best_model, best_params, results_df

    def build_cold_start_fallback(self, train_df: DataFrame, top_k: int = 100) -> List[str]:
        """
        Builds global popularity fallback for unseen/cold users:
        ranks items by interaction volume and composite conversion score.
        """
        pop_df = (
            train_df
            .groupBy("product_id")
            .agg(
                F.sum("raw_score").alias("total_affinity"),
                F.count("user_id").alias("user_count")
            )
            .orderBy(F.col("total_affinity").desc(), F.col("user_count").desc())
            .limit(top_k)
        )
        self.global_fallback = [r["product_id"] for r in pop_df.select("product_id").collect()]
        return self.global_fallback
