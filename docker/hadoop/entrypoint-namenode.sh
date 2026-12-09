#!/bin/bash
set -e

echo "==> Starting HDFS NameNode..."

# Format namenode if not already formatted
if [ ! -d "/hadoop/dfs/name/current" ]; then
    echo "==> Formatting HDFS NameNode for the first time..."
    hdfs namenode -format -force -nonInteractive
fi

echo "==> Launching NameNode..."
exec "$@"
