#!/usr/bin/env python3
"""
Spark Structured Streaming Job
================================
Consumes e-commerce events from Kafka using Spark Structured Streaming,
computes near-real-time aggregations, and writes results to Redis and PostgreSQL.

Streaming pipelines:
  1. Active users (5-min window, 1-min slide)
  2. Events per second (10-sec window)
  3. Revenue per minute (1-min window)
  4. Trending products (10-min sliding window, scored)
  5. Trending categories (10-min window)
  6. Recent purchases (event sink — latest N purchases)
  7. Real-time event feed (Redis pub/sub for WebSocket broadcast)

Architecture:
  Kafka → Spark Structured Streaming → Transform → Redis / PostgreSQL → API → WebSocket → UI
"""

import os
import sys
import json
import logging
from datetime import datetime

sys.path.insert(0, "/bigdata")

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType,
    IntegerType, LongType, TimestampType
)

from utils.spark_session import get_spark_session, get_jdbc_url, get_jdbc_properties

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("streaming_job")

KAFKA_SERVERS   = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPIC_EVENTS    = os.getenv("KAFKA_TOPIC_EVENTS",    "ecommerce-events")
TOPIC_PURCHASES = os.getenv("KAFKA_TOPIC_PURCHASES", "purchase-events")
REDIS_URL       = os.getenv("REDIS_URL",             "redis://redis:6379/0")
CHECKPOINT_DIR  = os.getenv("STREAMING_CHECKPOINT_DIR", "/ecommerce/checkpoints/streaming")

# Window durations
TRENDING_WINDOW  = os.getenv("TRENDING_WINDOW_MINUTES", "10")
TRENDING_SLIDE   = os.getenv("TRENDING_SLIDE_MINUTES",  "1")
ACTIVE_WINDOW    = "5 minutes"
ACTIVE_SLIDE     = "1 minute"

# Kafka event schema
EVENT_SCHEMA = StructType([
    StructField("event_id",          StringType(),  True),
    StructField("event_type",        StringType(),  True),
    StructField("user_id",           StringType(),  True),
    StructField("product_id",        StringType(),  True),
    StructField("product_name",      StringType(),  True),
    StructField("session_id",        StringType(),  True),
    StructField("timestamp",         StringType(),  True),
    StructField("timestamp_ms",      LongType(),    True),
    StructField("device",            StringType(),  True),
    StructField("region",            StringType(),  True),
    StructField("category",          StringType(),  True),
    StructField("referrer",          StringType(),  True),
    StructField("interaction_score", DoubleType(),  True),
    StructField("price",             DoubleType(),  True),
    StructField("quantity",          IntegerType(), True),
    StructField("payment_method",    StringType(),  True),
    StructField("revenue",           DoubleType(),  True),
    StructField("search_query",      StringType(),  True),
    StructField("rating",            IntegerType(), True),
])


def read_kafka_stream(spark: SparkSession, topic: str):
    """Read from Kafka and parse event JSON."""
    raw_stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_SERVERS)
        .option("subscribe", topic)
        .option("startingOffsets", "latest")
        .option("failOnDataLoss", "false")
        .option("maxOffsetsPerTrigger", 50000)
        .load()
    )

    parsed = (
        raw_stream
        .select(F.from_json(F.col("value").cast(StringType()), EVENT_SCHEMA).alias("data"))
        .select("data.*")
        .withColumn("event_ts", F.to_timestamp(F.col("timestamp"), "yyyy-MM-dd'T'HH:mm:ss.SSSSSS"))
        .withColumn("event_ts", F.coalesce(F.col("event_ts"),
                    F.to_timestamp(F.col("timestamp"), "yyyy-MM-dd'T'HH:mm:ss")))
        .withColumn("event_ts", F.coalesce(F.col("event_ts"), F.current_timestamp()))
        # Watermark: tolerate up to 2 minutes of late data
        .withWatermark("event_ts", "2 minutes")
    )
    return parsed


def write_to_redis_foreach(redis_url: str):
    """
    ForeachBatchWriter that writes micro-batch results to Redis.
    Used for real-time dashboard updates.
    """
    import redis as redis_client

    def write_batch(df, epoch_id):
        rows = df.collect()
        if not rows:
            return
        try:
            r_url = redis_url.replace("redis://", "")
            host, port = r_url.split(":") if ":" in r_url else (r_url, 6379)
            r = redis_client.Redis(host=host, port=int(port), decode_responses=True)

            pipeline = r.pipeline()
            for row in rows:
                data = row.asDict()
                key  = data.pop("redis_key", f"metric:{epoch_id}")
                ttl  = int(data.pop("ttl", 120))
                pipeline.setex(key, ttl, json.dumps(data, default=str))
                # Also publish to channel for real-time WebSocket push
                channel = data.get("channel", "streaming-updates")
                pipeline.publish(channel, json.dumps({"key": key, "data": data}, default=str))
            pipeline.execute()
            logger.debug(f"Batch {epoch_id}: wrote {len(rows)} Redis keys")
        except Exception as e:
            logger.error(f"Redis write error (batch {epoch_id}): {e}")

    return write_batch


def write_to_redis_and_postgres(redis_url: str, pg_table: str):
    """ForeachBatchWriter that writes to both Redis and PostgreSQL."""
    import redis as redis_client
    import psycopg2

    pg_url = get_jdbc_url().replace("jdbc:", "")
    pg_props = get_jdbc_properties()

    def write_batch(df, epoch_id):
        rows = df.collect()
        if not rows:
            return

        # Redis write
        try:
            r_url = redis_url.replace("redis://", "")
            host, port_str = (r_url.split(":") + ["6379"])[:2]
            r = redis_client.Redis(host=host, port=int(port_str), decode_responses=True)
            pipeline = r.pipeline()
            for row in rows:
                data = row.asDict()
                pipeline.setex(f"streaming:{pg_table}", 60, json.dumps(data, default=str))
                pipeline.publish("streaming-updates", json.dumps({
                    "table": pg_table,
                    "epoch": epoch_id,
                    "data": data,
                }, default=str))
            pipeline.execute()
        except Exception as e:
            logger.warning(f"Redis write: {e}")

        # PostgreSQL write
        try:
            df.write.mode("append").jdbc(pg_url.replace("postgresql", "jdbc:postgresql"),
                                         pg_table, properties=pg_props)
        except Exception as e:
            logger.warning(f"PostgreSQL write ({pg_table}): {e}")

    return write_batch


def start_active_users_stream(events_stream, spark: SparkSession):
    """Count distinct active users in a 5-min sliding window."""
    active_users = (
        events_stream
        .groupBy(F.window("event_ts", ACTIVE_WINDOW, ACTIVE_SLIDE))
        .agg(
            F.approx_count_distinct("user_id").alias("active_users"),
            F.approx_count_distinct("session_id").alias("active_sessions"),
            F.count("event_id").alias("total_events"),
        )
        .withColumn("window_start", F.col("window.start"))
        .withColumn("window_end",   F.col("window.end"))
        .withColumn("redis_key",    F.lit("streaming:active_users"))
        .withColumn("channel",      F.lit("streaming-updates"))
        .withColumn("ttl",          F.lit(300))
        .drop("window")
    )

    return (
        active_users.writeStream
        .outputMode("update")
        .foreachBatch(write_to_redis_foreach(REDIS_URL))
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/active_users")
        .trigger(processingTime="10 seconds")
        .start()
    )


def start_events_per_second_stream(events_stream):
    """Count total events per 10-second tumbling window."""
    eps = (
        events_stream
        .groupBy(F.window("event_ts", "10 seconds"))
        .agg(
            F.count("event_id").alias("event_count"),
            F.countDistinct("user_id").alias("unique_users"),
        )
        .withColumn("window_start",      F.col("window.start"))
        .withColumn("events_per_second", F.col("event_count") / 10.0)
        .withColumn("redis_key",         F.lit("streaming:events_per_second"))
        .withColumn("channel",           F.lit("streaming-updates"))
        .withColumn("ttl",               F.lit(60))
        .drop("window")
    )

    return (
        eps.writeStream
        .outputMode("update")
        .foreachBatch(write_to_redis_foreach(REDIS_URL))
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/events_per_second")
        .trigger(processingTime="10 seconds")
        .start()
    )


def start_revenue_per_minute_stream(events_stream):
    """Sum revenue from purchase events per 1-min tumbling window."""
    purchases = events_stream.filter(F.col("event_type") == "purchase")

    rev_per_min = (
        purchases
        .groupBy(F.window("event_ts", "1 minute"))
        .agg(
            F.sum("revenue").alias("revenue"),
            F.count("event_id").alias("purchase_count"),
            F.avg("revenue").alias("avg_order_value"),
            F.countDistinct("user_id").alias("unique_buyers"),
        )
        .withColumn("window_start", F.col("window.start"))
        .withColumn("redis_key",    F.lit("streaming:revenue_per_minute"))
        .withColumn("channel",      F.lit("streaming-updates"))
        .withColumn("ttl",          F.lit(120))
        .drop("window")
    )

    return (
        rev_per_min.writeStream
        .outputMode("update")
        .foreachBatch(write_to_redis_foreach(REDIS_URL))
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/revenue_per_minute")
        .trigger(processingTime="30 seconds")
        .start()
    )


def start_trending_products_stream(events_stream):
    """
    Trending products: count interactions in a 10-min sliding window.

    Trend score = weighted sum of interaction counts, where weights reflect
    purchase intent (purchase > cart > wishlist > click > view).

    This scores products based on RECENT activity, not lifetime totals.
    """
    WEIGHTS = F.create_map(
        F.lit("view"),        F.lit(1.0),
        F.lit("click"),       F.lit(2.0),
        F.lit("search"),      F.lit(1.5),
        F.lit("wishlist"),    F.lit(3.0),
        F.lit("cart_add"),    F.lit(4.0),
        F.lit("cart_remove"), F.lit(0.5),
        F.lit("purchase"),    F.lit(5.0),
        F.lit("review"),      F.lit(4.5),
    )

    trending = (
        events_stream
        .withColumn("event_weight", WEIGHTS[F.col("event_type")])
        .withColumn("event_weight", F.coalesce(F.col("event_weight"), F.lit(1.0)))
        .groupBy(
            F.window("event_ts", f"{TRENDING_WINDOW} minutes", f"{TRENDING_SLIDE} minute"),
            "product_id", "product_name", "category"
        )
        .agg(
            F.sum("event_weight").alias("trend_score"),
            F.count("event_id").alias("event_count"),
            F.count(F.when(F.col("event_type") == "purchase", True)).alias("purchase_count"),
            F.approx_count_distinct("user_id").alias("unique_users"),
        )
        .withColumn("window_start", F.col("window.start"))
        .withColumn("window_end",   F.col("window.end"))
        .drop("window")
    )

    return (
        trending.writeStream
        .outputMode("update")
        .foreachBatch(write_to_redis_foreach(REDIS_URL))
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/trending_products")
        .trigger(processingTime="30 seconds")
        .start()
    )


def start_trending_categories_stream(events_stream):
    """Trending categories in 10-min window."""
    trending_cats = (
        events_stream
        .groupBy(
            F.window("event_ts", f"{TRENDING_WINDOW} minutes", f"{TRENDING_SLIDE} minute"),
            "category"
        )
        .agg(
            F.count("event_id").alias("event_count"),
            F.count(F.when(F.col("event_type") == "purchase", True)).alias("purchase_count"),
            F.sum(F.when(F.col("event_type") == "purchase", F.col("revenue"))).alias("revenue"),
        )
        .withColumn("window_start", F.col("window.start"))
        .drop("window")
    )

    return (
        trending_cats.writeStream
        .outputMode("update")
        .foreachBatch(write_to_redis_foreach(REDIS_URL))
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/trending_categories")
        .trigger(processingTime="30 seconds")
        .start()
    )


def start_recent_purchases_stream(events_stream):
    """
    Write recent purchase events to PostgreSQL streaming_purchases table
    and broadcast each purchase to Redis pub/sub for the live event feed.
    """
    purchases = (
        events_stream
        .filter(F.col("event_type") == "purchase")
        .select(
            "event_id", "user_id", "product_id", "product_name",
            "category", "price", "quantity", "revenue",
            "device", "region", "payment_method",
            F.col("event_ts").alias("purchased_at"),
        )
    )

    return (
        purchases.writeStream
        .outputMode("append")
        .foreachBatch(write_to_redis_and_postgres(REDIS_URL, "streaming_purchases"))
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/recent_purchases")
        .trigger(processingTime="5 seconds")
        .start()
    )


def start_event_feed_stream(events_stream):
    """
    Write last 100 events to Redis for the live event feed panel.
    Uses a Redis sorted set keyed by timestamp for ordering.
    """
    import redis as redis_client

    def write_feed_batch(df, epoch_id):
        rows = df.limit(50).collect()
        if not rows:
            return
        try:
            r_url = REDIS_URL.replace("redis://", "")
            host, port_str = (r_url.split(":") + ["6379"])[:2]
            r = redis_client.Redis(host=host, port=int(port_str), decode_responses=True)
            pipeline = r.pipeline()
            for row in rows:
                data = row.asDict()
                ts   = data.get("timestamp_ms") or int(datetime.now().timestamp() * 1000)
                pipeline.zadd("streaming:event_feed", {json.dumps(data, default=str): ts})
                pipeline.publish("event-feed", json.dumps(data, default=str))
            # Keep only the last 500 events in the sorted set
            pipeline.zremrangebyrank("streaming:event_feed", 0, -501)
            pipeline.execute()
        except Exception as e:
            logger.warning(f"Event feed write: {e}")

    feed = (
        events_stream
        .select(
            "event_id", "event_type", "user_id", "product_id", "product_name",
            "category", "device", "region", "timestamp", "timestamp_ms",
            F.col("price").alias("price"),
        )
    )

    return (
        feed.writeStream
        .outputMode("append")
        .foreachBatch(write_feed_batch)
        .option("checkpointLocation", f"{CHECKPOINT_DIR}/event_feed")
        .trigger(processingTime="3 seconds")
        .start()
    )


def main():
    spark = get_spark_session(
        "ECommerce-Streaming",
        extra_config={
            "spark.sql.streaming.schemaInference": "true",
        }
    )
    logger.info("=== STREAMING JOB STARTED ===")
    logger.info(f"  Kafka: {KAFKA_SERVERS}")
    logger.info(f"  Topic: {TOPIC_EVENTS}")

    # Read from Kafka
    events_stream = read_kafka_stream(spark, TOPIC_EVENTS)

    # Start all streaming queries
    queries = [
        start_active_users_stream(events_stream, spark),
        start_events_per_second_stream(events_stream),
        start_revenue_per_minute_stream(events_stream),
        start_trending_products_stream(events_stream),
        start_trending_categories_stream(events_stream),
        start_recent_purchases_stream(events_stream),
        start_event_feed_stream(events_stream),
    ]

    logger.info(f"  Started {len(queries)} streaming queries")
    logger.info("  Streaming is running. Press Ctrl+C to stop.")

    # Wait for any query to terminate (failure or manual stop)
    spark.streams.awaitAnyTermination()

    logger.info("=== STREAMING JOB STOPPED ===")
    spark.stop()


if __name__ == "__main__":
    main()
