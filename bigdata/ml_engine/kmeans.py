"""
Spark ML Engine — K-Means Customer Segmentation & Clustering Diagnostics
========================================================================
10-dimensional behavioral clustering with VectorAssembler + StandardScaler,
multicollinearity analysis, diagnostic sweep (k=2..12) with Elbow and Silhouette,
stability analysis (KMeans|| vs BisectingKMeans), and cluster profiling with lift.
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
from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.clustering import KMeans, KMeansModel, BisectingKMeans, BisectingKMeansModel
from pyspark.ml.feature import VectorAssembler, StandardScaler, PCA
from pyspark.ml.stat import Correlation
from pyspark.ml.evaluation import ClusteringEvaluator

from bigdata.ml_engine.config import (
    KMeansHyperparameters, FEATURE_COLS
)

logger = logging.getLogger("ml_engine.kmeans")


class CustomerSegmentationTrainer:
    """
    Handles feature scaling, multicollinearity diagnosis, K-sweep,
    clustering training, cluster profiling with business naming, and lift metrics.
    """

    def __init__(self, hp: KMeansHyperparameters = KMeansHyperparameters()):
        self.hp = hp
        self.feature_cols = FEATURE_COLS
        self.pipeline_model: Optional[PipelineModel] = None
        self.kmeans_model: Optional[KMeansModel] = None
        self.segment_labels: Dict[int, str] = {}

    def prepare_feature_pipeline(
        self,
        df: DataFrame,
        apply_pca: bool = False,
        pca_k: int = 7
    ) -> Tuple[DataFrame, PipelineModel]:
        """
        Builds and fits feature transformation pipeline:
        VectorAssembler -> StandardScaler(withMean=True, withStd=True) -> optional PCA.
        """
        assembler = VectorAssembler(inputCols=self.feature_cols, outputCol="raw_features")
        scaler = StandardScaler(
            inputCol="raw_features",
            outputCol="scaled_features",
            withMean=True,
            withStd=True
        )

        stages = [assembler, scaler]
        if apply_pca:
            pca = PCA(k=pca_k, inputCol="scaled_features", outputCol="pca_features")
            stages.append(pca)

        pipeline = Pipeline(stages=stages)
        self.pipeline_model = pipeline.fit(df)
        transformed = self.pipeline_model.transform(df)

        return transformed, self.pipeline_model

    def analyze_multicollinearity(self, transformed_df: DataFrame) -> pd.DataFrame:
        """
        Computes the Pearson correlation matrix for the 10 behavioral dimensions
        to detect high collinearity that could warp Euclidean distances.
        """
        corr_matrix = Correlation.corr(transformed_df, "scaled_features").head()[0].toArray()
        corr_df = pd.DataFrame(corr_matrix, index=self.feature_cols, columns=self.feature_cols)
        return corr_df

    def diagnostic_sweep(
        self,
        transformed_df: DataFrame,
        feature_col: str = "scaled_features",
        k_min: int = 2,
        k_max: int = 12
    ) -> Tuple[int, pd.DataFrame]:
        """
        Executes diagnostic sweep across k in [k_min, k_max]:
        - Calculates Silhouette Score using ClusteringEvaluator.
        - Calculates WSSSE (Within Set Sum of Squared Errors / cluster dispersion).
        - Computes second differences to identify optimal Elbow point.
        """
        evaluator = ClusteringEvaluator(
            predictionCol="prediction",
            featuresCol=feature_col,
            metricName="silhouette",
            distanceMeasure="squaredEuclidean"
        )

        sweep_results = []
        models = {}

        for k in range(k_min, k_max + 1):
            km = KMeans(
                featuresCol=feature_col,
                predictionCol="prediction",
                k=k,
                maxIter=self.hp.max_iter,
                seed=self.hp.seed,
                initMode=self.hp.init_mode
            )
            model = km.fit(transformed_df)
            predictions = model.transform(transformed_df)

            silhouette = evaluator.evaluate(predictions)
            summary = model.summary
            wssse = summary.trainingCost

            models[k] = model
            sweep_results.append({
                "k": k,
                "silhouette": round(silhouette, 4),
                "wssse": round(wssse, 2),
            })

        sweep_df = pd.DataFrame(sweep_results)

        # Calculate discrete first and second differences for Elbow curve
        sweep_df["delta_wssse"] = sweep_df["wssse"].diff()
        sweep_df["delta2_wssse"] = sweep_df["delta_wssse"].diff().abs()

        # Justify optimal K (maximum curvature / elbow point or high silhouette balance)
        optimal_k = self.hp.chosen_k
        if not sweep_df.empty:
            # Pick highest curvature point in valid range or default to k=6
            candidate = sweep_df.dropna().sort_values(by="delta2_wssse", ascending=False)
            if not candidate.empty and 4 <= candidate.iloc[0]["k"] <= 8:
                optimal_k = int(candidate.iloc[0]["k"])

        return optimal_k, sweep_df

    def compare_stability_across_algorithms(
        self,
        transformed_df: DataFrame,
        feature_col: str = "scaled_features",
        k: int = 6
    ) -> Dict[str, Any]:
        """
        Compares clustering stability:
        KMeans|| vs BisectingKMeans, and evaluates centroid drift across seeds (42, 123, 999).
        """
        evaluator = ClusteringEvaluator(
            predictionCol="prediction",
            featuresCol=feature_col,
            metricName="silhouette",
            distanceMeasure="squaredEuclidean"
        )

        # 1. Standard KMeans||
        km = KMeans(featuresCol=feature_col, k=k, maxIter=self.hp.max_iter, seed=42, initMode="k-means||")
        km_model = km.fit(transformed_df)
        km_sil = evaluator.evaluate(km_model.transform(transformed_df))

        # 2. Bisecting KMeans
        bkm = BisectingKMeans(featuresCol=feature_col, k=k, maxIter=self.hp.max_iter, seed=42)
        bkm_model = bkm.fit(transformed_df)
        bkm_sil = evaluator.evaluate(bkm_model.transform(transformed_df))

        # 3. Seed Stability across KMeans seeds
        seed_scores = []
        for seed in [42, 123, 999]:
            km_seed = KMeans(featuresCol=feature_col, k=k, maxIter=self.hp.max_iter, seed=seed, initMode="k-means||")
            m = km_seed.fit(transformed_df)
            score = evaluator.evaluate(m.transform(transformed_df))
            seed_scores.append(round(score, 4))

        stability_index = float(1.0 - np.std(seed_scores))

        return {
            "kmeans_parallel_silhouette": round(km_sil, 4),
            "bisecting_kmeans_silhouette": round(bkm_sil, 4),
            "seed_silhouettes": seed_scores,
            "stability_index": round(stability_index, 4),
        }

    def train_final_model(
        self,
        transformed_df: DataFrame,
        k: int = 6,
        feature_col: str = "scaled_features"
    ) -> Tuple[KMeansModel, DataFrame]:
        """Fits final production K-Means model and produces predictions."""
        km = KMeans(
            featuresCol=feature_col,
            predictionCol="cluster_id",
            k=k,
            maxIter=self.hp.max_iter,
            seed=self.hp.seed,
            initMode=self.hp.init_mode
        )
        self.kmeans_model = km.fit(transformed_df)
        predictions = self.kmeans_model.transform(transformed_df)
        return self.kmeans_model, predictions

    def profile_clusters_and_assign_labels(
        self,
        predictions_df: DataFrame
    ) -> Tuple[pd.DataFrame, Dict[int, str]]:
        """
        Calculates cluster profiles:
        - Mean of each feature per cluster.
        - Lift over global dataset mean: Lift = mean(cluster) / mean(global).
        - Business-interpretable segment naming based on behavioral lift signals.
        """
        # Global means
        global_agg = predictions_df.agg(*[F.mean(c).alias(c) for c in self.feature_cols]).toPandas().iloc[0]
        
        # Cluster means
        cluster_agg = (
            predictions_df
            .groupBy("cluster_id")
            .agg(
                F.count("user_id").alias("cluster_size"),
                *[F.mean(c).alias(c) for c in self.feature_cols]
            )
            .orderBy("cluster_id")
            .toPandas()
        )

        # Calculate Lift for each feature
        lift_df = cluster_agg.copy()
        for c in self.feature_cols:
            g_mean = global_agg[c] if global_agg[c] != 0 else 1e-6
            lift_df[f"{c}_lift"] = lift_df[c] / g_mean

        # Automated Business Segment Naming
        labels: Dict[int, str] = {}
        for _, row in lift_df.iterrows():
            cid = int(row["cluster_id"])
            spend_lift = row["total_spend_lift"]
            recency_lift = row["recency_days_lift"]
            cart_lift = row["num_carts_lift"]
            freq_lift = row["purchase_frequency_lift"]
            view_lift = row["num_views_lift"]
            return_lift = row["return_rate_lift"]

            if spend_lift >= 1.5 and recency_lift <= 0.8:
                name = "High-Value Champions / Power Buyers"
            elif freq_lift >= 1.2 and cart_lift >= 1.2:
                name = "Potential Loyalists / Active Converters"
            elif spend_lift >= 1.2 and recency_lift >= 1.2:
                name = "At-Risk High-Spenders"
            elif view_lift >= 1.3 and spend_lift <= 0.8:
                name = "Active Window Shoppers"
            elif return_lift >= 1.3:
                name = "High-Return Skeptics"
            else:
                name = "Discount & Bargain Hunters"

            labels[cid] = name

        self.segment_labels = labels
        lift_df["segment_name"] = lift_df["cluster_id"].map(labels)

        return lift_df, labels
