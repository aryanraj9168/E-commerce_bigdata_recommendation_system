"""
Shared Spark session factory.
All Spark jobs import from here to ensure consistent configuration.
"""
import os
from pyspark.sql import SparkSession


def get_spark_session(
    app_name: str = "ECommerceAnalytics",
    master: str = None,
    extra_config: dict = None,
) -> SparkSession:
    """
    Create or reuse a SparkSession with standard e-commerce configuration.

    Args:
        app_name:     Spark application name (shown in Spark UI)
        master:       Spark master URL. Falls back to SPARK_MASTER_URL env var,
                      then 'local[*]' for local testing.
        extra_config: Additional Spark config key/value pairs.

    Returns:
        SparkSession
    """
    master_url = master or os.getenv("SPARK_MASTER_URL", "local[*]")
    hdfs_url   = os.getenv("HDFS_URL", "hdfs://hadoop-namenode:9000")
    postgres_url = os.getenv("POSTGRES_URL", "jdbc:postgresql://postgres:5432/ecommerce_bigdata")
    kafka_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")

    builder = (
        SparkSession.builder
        .appName(app_name)
        .master(master_url)
        # ── HDFS
        .config("spark.hadoop.fs.defaultFS", hdfs_url)
        # ── Serialization
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
        .config("spark.kryoserializer.buffer.max", "512m")
        # ── SQL
        .config("spark.sql.shuffle.partitions", os.getenv("SPARK_SQL_SHUFFLE_PARTITIONS", "8"))
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
        .config("spark.sql.parquet.compression.codec", "snappy")
        # ── Memory
        .config("spark.driver.memory",   os.getenv("SPARK_DRIVER_MEMORY",   "2g"))
        .config("spark.executor.memory", os.getenv("SPARK_EXECUTOR_MEMORY", "2g"))
        .config("spark.executor.cores",  os.getenv("SPARK_EXECUTOR_CORES",  "2"))
        # ── Logging (reduce noise)
        .config("spark.ui.showConsoleProgress", "true")
        # ── Extra JARs (Kafka + Postgres)
        .config(
            "spark.jars",
            ",".join([
                "/opt/spark-jars/spark-sql-kafka-0-10_2.12-3.5.0.jar",
                "/opt/spark-jars/kafka-clients-3.5.1.jar",
                "/opt/spark-jars/postgresql-42.7.0.jar",
                "/opt/spark-jars/spark-token-provider-kafka-0-10_2.12-3.5.0.jar",
                "/opt/spark-jars/commons-pool2-2.11.1.jar",
            ])
        )
    )

    # Apply extra config
    if extra_config:
        for k, v in extra_config.items():
            builder = builder.config(k, v)

    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")

    print(f"[SparkSession] App='{app_name}' Master='{master_url}'")
    print(f"[SparkSession] HDFS='{hdfs_url}'")
    return spark


def get_jdbc_url() -> str:
    host = os.getenv("POSTGRES_HOST", "postgres")
    port = os.getenv("POSTGRES_PORT", "5432")
    db   = os.getenv("POSTGRES_DB",   "ecommerce_bigdata")
    return f"jdbc:postgresql://{host}:{port}/{db}"


def get_jdbc_properties() -> dict:
    return {
        "user":     os.getenv("POSTGRES_USER",     "bigdata"),
        "password": os.getenv("POSTGRES_PASSWORD", "bigdata_secure_password"),
        "driver":   "org.postgresql.Driver",
    }
