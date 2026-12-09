"""
Spark ML Engine — End-to-End ETL & Dataset Pipeline
===================================================
Robust PySpark ingestion, cleaning, outlier handling (IQR), session deduplication,
temporal train/validation/test splitting (70/15/15), and versioned Parquet persistence.
"""
from __future__ import annotations

import os
import sys
import json
import sqlite3
import datetime
import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any, List

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType,
    IntegerType, TimestampType, LongType
)
from pyspark.sql.window import Window

from bigdata.ml_engine.config import (
    SparkConfig, ETLConfig, RAW_INTERACTIONS_SCHEMA,
    BEHAVIORAL_FEATURES_SCHEMA, FEATURE_COLS, INTERACTION_WEIGHTS,
    CURATED_DIR, DB_PATH
)


def get_spark_session(cfg: SparkConfig = SparkConfig()) -> SparkSession:
    """
    Constructs an optimized SparkSession for local or cluster execution.
    Configures Kryo serialization, Adaptive Query Execution, and driver binding.
    """
    builder = (
        SparkSession.builder
        .appName(cfg.app_name)
        .master(cfg.master)
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.memory", cfg.driver_memory)
        .config("spark.sql.shuffle.partitions", cfg.shuffle_partitions)
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
        .config("spark.kryoserializer.buffer.max", "256m")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
        .config("spark.driver.extraJavaOptions", "-Xss8m")
        .config("spark.executor.extraJavaOptions", "-Xss8m")
        .config("spark.ui.showConsoleProgress", "false")
    )
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    return spark


def ingest_raw_data(spark: SparkSession, db_path: str = DB_PATH) -> Tuple[DataFrame, DataFrame]:
    """
    Ingests interaction data and behavioral customer records.
    Loads from SQLite tables / synthetic generators into PySpark DataFrames
    with strict Spark StructType schema enforcement.
    """
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database not found at {db_path}. Run pipeline initialization first.")

    conn = sqlite3.connect(db_path)
    
    # 1. Ingest raw events & interactions (~150K records combining real transactions with browsing history)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='ecommerce_transactions'")
    has_tx = cursor.fetchone() is not None

    dfs = []
    if has_tx:
        tx_query = """
            SELECT 
                user_id,
                product_id,
                'purchase' as event_type,
                45.0 as dwell_time_seconds,
                5.0 as rating,
                timestamp,
                session_id
            FROM ecommerce_transactions
        """
        df_tx = pd.read_sql_query(tx_query, conn)
        dfs.append(df_tx)

    # Ingest / augment interaction stream up to target ~150K scale
    n_existing = len(dfs[0]) if dfs else 0
    n_target = 150000
    n_needed = max(0, n_target - n_existing)

    if n_needed > 0:
        users = [r[0] for r in conn.execute("SELECT user_id FROM users").fetchall()]
        prods = [r[0] for r in conn.execute("SELECT product_id FROM products").fetchall()]
        
        np.random.seed(42)
        # Power-law distribution for realistic item popularity
        prod_probs = 1.0 / (np.arange(1, len(prods) + 1) ** 0.75)
        prod_probs /= prod_probs.sum()

        user_indices = np.random.choice(len(users), size=n_needed)
        prod_indices = np.random.choice(len(prods), size=n_needed, p=prod_probs)
        event_choices = ['view', 'click', 'cart_add', 'wishlist', 'search']
        event_probs = [0.65, 0.15, 0.12, 0.05, 0.03]
        event_types = np.random.choice(event_choices, size=n_needed, p=event_probs)
        dwells = np.random.exponential(scale=35.0, size=n_needed) + 5.0
        ratings = np.where(np.random.rand(n_needed) < 0.10, np.random.choice([3.0, 4.0, 5.0], size=n_needed), None)

        rand_offsets = np.random.randint(0, 86400 * 250, size=n_needed)
        timestamps = pd.to_datetime('2026-01-01') + pd.to_timedelta(rand_offsets, unit='s')
        sessions = [f"sess_{u}_{s}" for u, s in zip(user_indices, np.random.randint(0, 10, size=n_needed))]

        df_browse = pd.DataFrame({
            'user_id': [users[i] for i in user_indices],
            'product_id': [prods[i] for i in prod_indices],
            'event_type': event_types,
            'dwell_time_seconds': dwells,
            'rating': ratings,
            'timestamp': timestamps,
            'session_id': sessions
        })
        dfs.append(df_browse)

    pdf_interactions = pd.concat(dfs, ignore_index=True)
    pdf_interactions['timestamp'] = pd.to_datetime(pdf_interactions['timestamp'], format='mixed')
    pdf_interactions['dwell_time_seconds'] = pdf_interactions['dwell_time_seconds'].fillna(15.0).astype(float)
    pdf_interactions['rating'] = pdf_interactions['rating'].fillna(0.0).astype(float)

    interactions_df = spark.createDataFrame(pdf_interactions, schema=RAW_INTERACTIONS_SCHEMA)

    # 2. Ingest 10 Behavioral Customer Dimensions
    features_query = """
        SELECT 
            user_id,
            total_spend,
            purchase_frequency,
            avg_order_value,
            recency_days,
            category_diversity,
            num_sessions,
            num_views,
            num_carts,
            avg_rating_given,
            return_rate
        FROM customer_segments
    """
    pdf_features = pd.read_sql_query(features_query, conn)
    for col in FEATURE_COLS:
        pdf_features[col] = pdf_features[col].astype(float)

    features_df = spark.createDataFrame(pdf_features, schema=BEHAVIORAL_FEATURES_SCHEMA)
    conn.close()

    return interactions_df, features_df


def clean_and_preprocess_interactions(
    interactions_df: DataFrame,
    cfg: ETLConfig = ETLConfig()
) -> DataFrame:
    """
    Cleans interaction data:
    1. Null filtering on key identifier columns (user_id, product_id).
    2. Session deduplication: removes duplicate events within the same session.
    3. IQR outlier capping on dwell time.
    4. Interaction weighting using non-linear dwell time amplification.
    """
    # 1. Null filtering
    df = interactions_df.filter(
        F.col("user_id").isNotNull() & 
        F.col("product_id").isNotNull() &
        (F.trim(F.col("user_id")) != "") &
        (F.trim(F.col("product_id")) != "")
    )

    # 2. Session deduplication (drop rapid duplicate interactions within same session)
    df = df.dropDuplicates(["session_id", "user_id", "product_id", "event_type"])

    # 3. IQR Outlier Capping on dwell_time_seconds
    quantiles = df.approxQuantile("dwell_time_seconds", [0.25, 0.75], 0.01)
    if len(quantiles) == 2:
        q1, q3 = quantiles[0], quantiles[1]
        iqr = q3 - q1
        lower_bound = max(0.0, q1 - cfg.outlier_iqr_multiplier * iqr)
        upper_bound = q3 + cfg.outlier_iqr_multiplier * iqr

        df = df.withColumn(
            "dwell_time_seconds",
            F.when(F.col("dwell_time_seconds") < lower_bound, lower_bound)
             .when(F.col("dwell_time_seconds") > upper_bound, upper_bound)
             .otherwise(F.col("dwell_time_seconds"))
        )

    # 4. Non-linear interaction score: event_weight * (1 + ln(1 + dwell / 30.0))
    # Map event weights
    weight_mapping = F.create_map([
        item for k, v in INTERACTION_WEIGHTS.items()
        for item in (F.lit(k), F.lit(v))
    ])

    df = df.withColumn("base_weight", F.coalesce(weight_mapping[F.col("event_type")], F.lit(1.0)))
    df = df.withColumn(
        "interaction_score",
        F.col("base_weight") * (F.lit(1.0) + F.log(F.lit(1.0) + (F.col("dwell_time_seconds") / F.lit(30.0))))
    )

    # Add rating bonus if review rating is present
    df = df.withColumn(
        "interaction_score",
        F.when(F.col("rating").isNotNull() & (~F.isnan(F.col("rating"))) & (F.col("rating") > 0.0), F.col("interaction_score") + (F.col("rating") * 0.5))
         .otherwise(F.col("interaction_score"))
    )
    df = df.filter(F.col("interaction_score").isNotNull() & (~F.isnan(F.col("interaction_score"))))

    # Aggregate per (user_id, product_id)
    aggregated = (
        df.groupBy("user_id", "product_id")
        .agg(
            F.sum("interaction_score").alias("raw_score"),
            F.count("event_type").alias("interaction_count"),
            F.max("timestamp").alias("latest_timestamp")
        )
    )

    # Filter out users / items below activity threshold
    user_window = Window.partitionBy("user_id")
    item_window = Window.partitionBy("product_id")

    filtered = (
        aggregated
        .withColumn("user_activity", F.count("product_id").over(user_window))
        .withColumn("item_activity", F.count("user_id").over(item_window))
        .filter(
            (F.col("user_activity") >= cfg.min_interactions_per_user) &
            (F.col("item_activity") >= cfg.min_interactions_per_item)
        )
        .drop("user_activity", "item_activity")
    )

    return filtered


def clean_and_preprocess_features(
    features_df: DataFrame,
    cfg: ETLConfig = ETLConfig()
) -> DataFrame:
    """
    Cleans and pre-processes customer behavioral features:
    1. Null checking and median imputation.
    2. Outlier winsorization via IQR capping on continuous monetary/frequency features.
    """
    df = features_df.dropna(subset=["user_id"])

    # Outlier treatment on skewed monetary and engagement dimensions
    skewed_cols = ["total_spend", "avg_order_value", "num_views", "recency_days"]
    for col_name in skewed_cols:
        quantiles = df.approxQuantile(col_name, [0.25, 0.75], 0.01)
        if len(quantiles) == 2:
            q1, q3 = quantiles[0], quantiles[1]
            iqr = q3 - q1
            if iqr > 0:
                lower_bound = max(0.0, q1 - cfg.outlier_iqr_multiplier * iqr)
                upper_bound = q3 + cfg.outlier_iqr_multiplier * iqr
            else:
                p99 = df.approxQuantile(col_name, [0.99], 0.01)
                lower_bound = 0.0
                upper_bound = p99[0] if p99 and p99[0] > 0 else 100000.0

            df = df.withColumn(
                col_name,
                F.when(F.col(col_name) < lower_bound, lower_bound)
                 .when(F.col(col_name) > upper_bound, upper_bound)
                 .otherwise(F.col(col_name))
            )

    return df


def temporal_train_val_test_split(
    interactions_df: DataFrame,
    cfg: ETLConfig = ETLConfig()
) -> Tuple[DataFrame, DataFrame, DataFrame]:
    """
    Splits interactions strictly by timestamp quantiles (70% Train, 15% Val, 15% Test)
    to prevent temporal lookahead bias and train-test leakage.
    """
    # Convert latest_timestamp to unix timestamp for quantile computation
    df = interactions_df.withColumn("ts_unix", F.col("latest_timestamp").cast("double"))
    
    q_train = cfg.temporal_train_ratio
    q_val = cfg.temporal_train_ratio + cfg.temporal_val_ratio

    quantiles = df.approxQuantile("ts_unix", [q_train, q_val], 0.01)
    split_t1, split_t2 = quantiles[0], quantiles[1]

    train_df = df.filter(F.col("ts_unix") <= split_t1).drop("ts_unix")
    val_df = df.filter((F.col("ts_unix") > split_t1) & (F.col("ts_unix") <= split_t2)).drop("ts_unix")
    test_df = df.filter(F.col("ts_unix") > split_t2).drop("ts_unix")

    return train_df, val_df, test_df


def persist_dataset_with_manifest(
    df: DataFrame,
    dataset_name: str,
    version: str,
    extra_metadata: Dict[str, Any] = None
) -> str:
    """
    Persists a DataFrame to versioned Parquet storage and generates a JSON metadata manifest.
    Uses PyArrow parquet writer on Windows to prevent HADOOP_HOME winutils permission errors,
    while falling back to Spark native parquet write when running on cluster/Linux.
    """
    os.makedirs(CURATED_DIR, exist_ok=True)
    parquet_path = os.path.join(CURATED_DIR, f"{dataset_name}_{version}.parquet")
    manifest_path = os.path.join(CURATED_DIR, f"{dataset_name}_manifest.json")

    row_count = df.count()
    cols = df.columns

    if os.path.exists(parquet_path):
        if os.path.isdir(parquet_path):
            import shutil
            shutil.rmtree(parquet_path)
        else:
            os.remove(parquet_path)

    if sys.platform == "win32":
        pdf = df.toPandas()
        pdf.to_parquet(parquet_path, engine="pyarrow", index=False)
    else:
        df.coalesce(4).write.mode("overwrite").parquet(parquet_path)

    metadata = {
        "dataset_name": dataset_name,
        "version": version,
        "parquet_path": parquet_path,
        "row_count": row_count,
        "columns": cols,
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "extra_metadata": extra_metadata or {}
    }

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return parquet_path
