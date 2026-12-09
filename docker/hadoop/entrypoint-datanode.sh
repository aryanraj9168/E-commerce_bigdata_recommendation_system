#!/bin/bash
set -e

echo "==> Waiting for NameNode to be available..."
until hdfs dfsadmin -safemode get 2>/dev/null; do
    echo "NameNode not ready, waiting..."
    sleep 5
done

echo "==> Starting HDFS DataNode..."
exec "$@"
