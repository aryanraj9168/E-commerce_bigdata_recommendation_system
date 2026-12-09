"""
HDFS Utility Functions
Provides helpers for HDFS path management, file operations, and metadata.
"""
import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict

logger = logging.getLogger(__name__)

# Base HDFS paths
HDFS_BASE        = os.getenv("HDFS_BASE_PATH",        "/ecommerce")
HDFS_RAW         = os.getenv("HDFS_RAW_PATH",         "/ecommerce/raw")
HDFS_CLEANED     = os.getenv("HDFS_CLEANED_PATH",     "/ecommerce/cleaned")
HDFS_CURATED     = os.getenv("HDFS_CURATED_PATH",     "/ecommerce/curated")
HDFS_CHECKPOINTS = os.getenv("HDFS_CHECKPOINT_PATH",  "/ecommerce/checkpoints")
HDFS_MODELS      = "/ecommerce/models"
HDFS_QUALITY     = "/ecommerce/quality_reports"

# HDFS path builder
def raw_path(entity: str)     -> str: return f"{HDFS_RAW}/{entity}"
def cleaned_path(entity: str) -> str: return f"{HDFS_CLEANED}/{entity}"
def curated_path(entity: str) -> str: return f"{HDFS_CURATED}/{entity}"
def model_path(model: str)    -> str: return f"{HDFS_MODELS}/{model}"
def checkpoint_path(job: str) -> str: return f"{HDFS_CHECKPOINTS}/{job}"


def partitioned_path(base: str, year: int, month: int, day: int = None) -> str:
    """Build Hive-style partitioned path."""
    if day:
        return f"{base}/year={year}/month={month:02d}/day={day:02d}"
    return f"{base}/year={year}/month={month:02d}"


def event_partitioned_path(base: str, event_type: str, year: int, month: int) -> str:
    """Build event-type + date partitioned path."""
    return f"{base}/event_type={event_type}/year={year}/month={month:02d}"


def write_parquet(df, path: str, mode: str = "overwrite", partition_by: List[str] = None):
    """
    Write a Spark DataFrame to HDFS as Parquet.

    Uses partitioning where specified to optimise downstream reads.
    """
    writer = df.write.mode(mode).format("parquet")
    if partition_by:
        writer = writer.partitionBy(*partition_by)
    writer.save(path)
    logger.info(f"Written Parquet to {path} (mode={mode})")


def write_json(df, path: str, mode: str = "overwrite"):
    """Write Spark DataFrame as JSON lines."""
    df.write.mode(mode).format("json").save(path)
    logger.info(f"Written JSON to {path}")


def hdfs_path_exists(spark, path: str) -> bool:
    """Check if an HDFS path exists using the Hadoop FileSystem API."""
    try:
        jvm = spark._jvm
        conf = spark._jsc.hadoopConfiguration()
        fs_class = jvm.org.apache.hadoop.fs.FileSystem
        hdfs_uri = jvm.java.net.URI(os.getenv("HDFS_URL", "hdfs://hadoop-namenode:9000"))
        fs = fs_class.get(hdfs_uri, conf)
        return fs.exists(jvm.org.apache.hadoop.fs.Path(path))
    except Exception as e:
        logger.warning(f"Could not check HDFS path {path}: {e}")
        return False


def get_hdfs_file_size(spark, path: str) -> int:
    """Return total bytes under an HDFS path."""
    try:
        jvm = spark._jvm
        conf = spark._jsc.hadoopConfiguration()
        fs_class = jvm.org.apache.hadoop.fs.FileSystem
        hdfs_uri = jvm.java.net.URI(os.getenv("HDFS_URL", "hdfs://hadoop-namenode:9000"))
        fs = fs_class.get(hdfs_uri, conf)
        content_summary = fs.getContentSummary(jvm.org.apache.hadoop.fs.Path(path))
        return content_summary.getLength()
    except Exception as e:
        logger.warning(f"Could not get size for {path}: {e}")
        return -1
