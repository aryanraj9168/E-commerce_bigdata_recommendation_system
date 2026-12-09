#!/bin/bash
# =============================================================================
# HDFS Directory Structure Initialization Script
# Creates the full data lake directory hierarchy
# =============================================================================

set -e

HDFS_BASE="/ecommerce"

echo "======================================================"
echo "  Initializing HDFS Data Lake Structure"
echo "======================================================"

# Wait for namenode to exit safe mode
echo "==> Waiting for NameNode to exit safe mode..."
while true; do
    STATUS=$(hdfs dfsadmin -safemode get 2>&1)
    if echo "$STATUS" | grep -q "Safe mode is OFF"; then
        echo "==> NameNode is out of safe mode."
        break
    fi
    echo "    Still in safe mode, retrying in 5 seconds..."
    sleep 5
done

echo ""
echo "==> Creating RAW data layer..."
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/users
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/products
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/transactions
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/events/clickstream
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/events/search_events
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/events/cart_events
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/events/wishlist_events
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/events/session_events
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/reviews
hdfs dfs -mkdir -p ${HDFS_BASE}/raw/ratings

echo "==> Creating CLEANED data layer..."
hdfs dfs -mkdir -p ${HDFS_BASE}/cleaned/users
hdfs dfs -mkdir -p ${HDFS_BASE}/cleaned/products
hdfs dfs -mkdir -p ${HDFS_BASE}/cleaned/transactions
hdfs dfs -mkdir -p ${HDFS_BASE}/cleaned/events
hdfs dfs -mkdir -p ${HDFS_BASE}/cleaned/reviews

echo "==> Creating CURATED / analytics layer..."
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/recommendations
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/customer_segments
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/customer_features
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/sales_analytics
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/product_analytics
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/interaction_matrix
hdfs dfs -mkdir -p ${HDFS_BASE}/curated/trending

echo "==> Creating MODEL storage..."
hdfs dfs -mkdir -p ${HDFS_BASE}/models/als
hdfs dfs -mkdir -p ${HDFS_BASE}/models/kmeans
hdfs dfs -mkdir -p ${HDFS_BASE}/models/metadata

echo "==> Creating STREAMING checkpoints..."
hdfs dfs -mkdir -p ${HDFS_BASE}/checkpoints/streaming
hdfs dfs -mkdir -p ${HDFS_BASE}/checkpoints/batch

echo "==> Creating QUALITY REPORTS directory..."
hdfs dfs -mkdir -p ${HDFS_BASE}/quality_reports

echo ""
echo "==> Setting permissions..."
hdfs dfs -chmod -R 755 ${HDFS_BASE}

echo ""
echo "==> HDFS directory structure:"
hdfs dfs -ls -R ${HDFS_BASE}

echo ""
echo "==> HDFS storage report:"
hdfs dfsadmin -report | head -30

echo ""
echo "======================================================"
echo "  HDFS Initialization Complete!"
echo "======================================================"
