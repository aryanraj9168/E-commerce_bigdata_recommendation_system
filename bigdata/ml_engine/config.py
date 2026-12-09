"""
Spark ML Engine — Central Configuration & Schemas
=================================================
Centralized definitions for schemas, hyperparameters, paths, and feature sets
for the E-Commerce Recommendation & Customer Segmentation System.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType,
    IntegerType, LongType, TimestampType
)

# ── Base Directories ─────────────────────────────────────────────────────────
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")
CURATED_DIR = os.path.join(DATA_DIR, "curated")
MODELS_DIR = os.path.join(ROOT_DIR, "models")
DB_PATH = os.path.join(ROOT_DIR, "database", "ecommerce.db")
MLFLOW_TRACKING_DIR = os.path.join(ROOT_DIR, "mlruns")

# Ensure required directories exist
for path in [DATA_DIR, CURATED_DIR, MODELS_DIR, MLFLOW_TRACKING_DIR]:
    os.makedirs(path, exist_ok=True)


# ── Schemas ──────────────────────────────────────────────────────────────────
# 1. Raw Interaction Schema (user_id, item_id, event_type, dwell, rating, timestamp, session)
RAW_INTERACTIONS_SCHEMA = StructType([
    StructField("user_id", StringType(), False),
    StructField("product_id", StringType(), False),
    StructField("event_type", StringType(), False),
    StructField("dwell_time_seconds", DoubleType(), True),
    StructField("rating", DoubleType(), True),
    StructField("timestamp", TimestampType(), False),
    StructField("session_id", StringType(), True),
])

# 2. Behavioral Features Schema (10 behavioral dimensions for K-Means)
BEHAVIORAL_FEATURES_SCHEMA = StructType([
    StructField("user_id", StringType(), False),
    StructField("total_spend", DoubleType(), False),
    StructField("purchase_frequency", DoubleType(), False),
    StructField("avg_order_value", DoubleType(), False),
    StructField("recency_days", DoubleType(), False),
    StructField("category_diversity", DoubleType(), False),
    StructField("num_sessions", DoubleType(), False),
    StructField("num_views", DoubleType(), False),
    StructField("num_carts", DoubleType(), False),
    StructField("avg_rating_given", DoubleType(), False),
    StructField("return_rate", DoubleType(), False),
])

FEATURE_COLS: List[str] = [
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

# Domain event interaction weights
INTERACTION_WEIGHTS: Dict[str, float] = {
    "view": 1.0,
    "click": 1.5,
    "search": 1.2,
    "cart_add": 3.5,
    "wishlist": 3.0,
    "cart_remove": 0.5,
    "purchase": 6.0,
    "review": 4.5,
}


# ── Configuration Classes ───────────────────────────────────────────────────
@dataclass
class SparkConfig:
    app_name: str = "ECommerce_MLEngine"
    master: str = os.getenv("SPARK_MASTER_URL", "local[*]")
    driver_memory: str = os.getenv("SPARK_DRIVER_MEMORY", "4g")
    shuffle_partitions: str = os.getenv("SPARK_SQL_SHUFFLE_PARTITIONS", "8")
    checkpoint_dir: str = os.path.join(DATA_DIR, "checkpoints")


@dataclass
class ETLConfig:
    outlier_iqr_multiplier: float = 1.5
    temporal_train_ratio: float = 0.70
    temporal_val_ratio: float = 0.15
    temporal_test_ratio: float = 0.15
    min_interactions_per_user: int = 2
    min_interactions_per_item: int = 2
    dataset_version: str = "v1.2.0"


@dataclass
class ALSHyperparameters:
    # Baseline configuration (scaffold defaults)
    baseline_rank: int = 20
    baseline_max_iter: int = 15
    baseline_reg_param: float = 0.10
    baseline_alpha: float = 40.0
    
    # Grid search space for tuning
    tuning_ranks: List[int] = field(default_factory=lambda: [10, 20, 30, 50])
    tuning_max_iters: List[int] = field(default_factory=lambda: [10, 15, 20])
    tuning_reg_params: List[float] = field(default_factory=lambda: [0.01, 0.05, 0.1, 0.5])
    tuning_alphas: List[float] = field(default_factory=lambda: [10.0, 40.0, 80.0])
    
    top_k: int = 10
    cold_start_strategy: str = "drop"
    implicit_prefs: bool = True
    nonnegative: bool = True
    seed: int = 42


@dataclass
class KMeansHyperparameters:
    k_range: Tuple[int, int] = (2, 12)
    chosen_k: int = 6
    max_iter: int = 30
    seed: int = 42
    init_mode: str = "k-means||"
    apply_pca: bool = False
    pca_k: int = 7
    distance_measure: str = "euclidean"


@dataclass
class HybridReRankerConfig:
    als_weight: float = 0.75
    segment_affinity_weight: float = 0.25
    cold_start_limit: int = 10
