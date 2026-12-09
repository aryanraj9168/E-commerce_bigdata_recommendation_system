"""
Spark ML Engine Package
=======================
Advanced Recommendation & Customer Segmentation System on Apache Spark MLlib.
"""
from bigdata.ml_engine.config import (
    SparkConfig, ETLConfig, ALSHyperparameters,
    KMeansHyperparameters, HybridReRankerConfig,
    RAW_INTERACTIONS_SCHEMA, BEHAVIORAL_FEATURES_SCHEMA, FEATURE_COLS
)
from bigdata.ml_engine.etl import (
    get_spark_session, ingest_raw_data,
    clean_and_preprocess_interactions, clean_and_preprocess_features,
    temporal_train_val_test_split, persist_dataset_with_manifest
)
from bigdata.ml_engine.als import ALSTrainer
from bigdata.ml_engine.kmeans import CustomerSegmentationTrainer
from bigdata.ml_engine.evaluate import (
    SegmentAwareReRanker, RecommendationEvaluator,
    log_experiment_to_mlflow, AB_SCORING_SCHEMA
)

__all__ = [
    "SparkConfig", "ETLConfig", "ALSHyperparameters", "KMeansHyperparameters",
    "HybridReRankerConfig", "RAW_INTERACTIONS_SCHEMA", "BEHAVIORAL_FEATURES_SCHEMA",
    "FEATURE_COLS", "get_spark_session", "ingest_raw_data",
    "clean_and_preprocess_interactions", "clean_and_preprocess_features",
    "temporal_train_val_test_split", "persist_dataset_with_manifest",
    "ALSTrainer", "CustomerSegmentationTrainer", "SegmentAwareReRanker",
    "RecommendationEvaluator", "log_experiment_to_mlflow", "AB_SCORING_SCHEMA"
]
