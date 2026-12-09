#!/bin/bash
# =============================================================================
# Kafka Topic Creation Script
# =============================================================================

set -e

BOOTSTRAP_SERVER=${KAFKA_BOOTSTRAP_SERVERS:-kafka:9092}
PARTITIONS=${KAFKA_TOPIC_PARTITIONS:-3}
REPLICATION=${KAFKA_TOPIC_REPLICATION:-1}

echo "======================================================"
echo "  Creating Kafka Topics"
echo "  Bootstrap: $BOOTSTRAP_SERVER"
echo "======================================================"

create_topic() {
    local topic=$1
    local partitions=${2:-$PARTITIONS}
    local replication=${3:-$REPLICATION}
    local retention_ms=${4:-86400000}  # 24 hours default

    echo "==> Creating topic: $topic (partitions=$partitions, replication=$replication)"

    kafka-topics.sh \
        --bootstrap-server $BOOTSTRAP_SERVER \
        --create \
        --if-not-exists \
        --topic "$topic" \
        --partitions "$partitions" \
        --replication-factor "$replication" \
        --config retention.ms="$retention_ms" \
        --config cleanup.policy=delete

    echo "    Topic '$topic' ready."
}

# Wait for Kafka to be ready
echo "==> Waiting for Kafka broker..."
until kafka-broker-api-versions.sh --bootstrap-server $BOOTSTRAP_SERVER 2>/dev/null; do
    echo "    Kafka not ready, retrying in 5 seconds..."
    sleep 5
done
echo "==> Kafka is ready."
echo ""

# Create all topics
create_topic "ecommerce-events"        3  1  86400000    # 24h retention
create_topic "purchase-events"         3  1  604800000   # 7 days retention
create_topic "click-events"            3  1  3600000     # 1 hour retention
create_topic "search-events"           3  1  3600000     # 1 hour retention
create_topic "cart-events"             3  1  86400000    # 24h retention
create_topic "view-events"             3  1  3600000     # 1 hour retention
create_topic "recommendation-events"   3  1  86400000    # 24h retention
create_topic "session-events"          3  1  86400000    # 24h retention

echo ""
echo "==> All topics created. Current topic list:"
kafka-topics.sh --bootstrap-server $BOOTSTRAP_SERVER --list

echo ""
echo "======================================================"
echo "  Topic Creation Complete!"
echo "======================================================"
