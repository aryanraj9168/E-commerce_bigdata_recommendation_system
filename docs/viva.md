# Viva / Project Evaluation Q&A

> **E-Commerce Recommendation System Using Big Data**
> 50+ likely exam/viva questions with technically accurate answers

---

## SECTION 1: Why Big Data?

**Q1. What is Big Data and why does e-commerce need it?**

Big Data refers to datasets that exceed the capacity of traditional relational databases in terms of Volume (too large), Velocity (generated too fast), or Variety (too many different formats). An e-commerce platform like Amazon processes billions of events daily — user clicks, searches, purchases, reviews — at sub-second intervals across structured, semi-structured, and unstructured formats. A single PostgreSQL instance cannot store, process, or analyze this data in real time. Big Data technologies like Hadoop and Spark distribute the processing across clusters to handle it.

**Q2. What are the 5Vs of Big Data? How does this project demonstrate each?**

- **Volume**: We generate and process up to 10 million events, stored as partitioned Parquet files on HDFS.
- **Velocity**: Apache Kafka ingests 100+ events per second; Spark Structured Streaming processes them in 5-second micro-batches.
- **Variety**: 8 event types (CSV, JSON, Kafka messages, Parquet), structured relational data in PostgreSQL, semi-structured Redis keys.
- **Veracity**: We deliberately inject 3% dirty records (null fields, invalid IDs, corrupt timestamps, outlier prices) and use Spark cleaning jobs to remove them, producing a per-entity quality report.
- **Value**: ALS recommendations, K-Means customer segments, revenue analytics, CLV tiers, and trending products are all derived from raw events.

**Q3. Why can't we just use a normal database like MySQL for this project?**

MySQL is designed for OLTP (Online Transaction Processing) — fast reads and writes for individual records. It is not designed for:
- Distributed storage across multiple nodes
- Processing 10M+ records in parallel using multiple CPU cores
- Training machine learning models on large matrices
- Real-time stream processing

Hadoop HDFS solves the storage problem via distributed replication. Spark solves the processing problem via in-memory distributed computation. These technologies scale horizontally (add more nodes) rather than vertically (buy a bigger server).

---

## SECTION 2: Hadoop & HDFS

**Q4. What is Hadoop HDFS and how does it work?**

HDFS (Hadoop Distributed File System) splits files into blocks (128 MB by default) and distributes them across DataNodes in a cluster. The NameNode maintains metadata (file-to-block mappings). Each block is replicated (default 3×) across different DataNodes for fault tolerance. When a file is read, the client contacts the NameNode for block locations, then reads directly from the nearest DataNode — this is data locality.

**Q5. What is the default block size in HDFS and why is 128 MB used?**

128 MB. Rationale: disk seek time is ~10ms; a 100 MB/s disk transfer rate means 128 MB takes ~1.28 seconds, making seek time (<1%) negligible. Smaller blocks increase NameNode memory pressure (more metadata); larger blocks reduce parallelism.

**Q6. What is replication in HDFS? What is the default replication factor?**

HDFS stores 3 copies of each block by default (replication factor = 3). The first replica goes to the same rack as the client. The second goes to a different rack. The third goes to the same rack as the second. This balances fault tolerance and network bandwidth. In our development setup we use replication factor = 1 (single DataNode), which is not production-safe.

**Q7. What is the NameNode in HDFS? What happens if it fails?**

The NameNode stores the filesystem namespace (file names, block IDs, DataNode locations) entirely in RAM. If the NameNode fails, the filesystem becomes inaccessible. Hadoop 2+ supports NameNode High Availability (Active + Standby NameNode with ZooKeeper coordination) to eliminate this single point of failure.

**Q8. What is data locality in Hadoop and why does it matter?**

Data locality means moving computation to where the data lives, rather than moving data over the network to the computation. Spark/MapReduce schedulers try to assign tasks to the node that holds the block being processed. This minimises network transfer, which is the primary bottleneck in distributed systems (disk I/O is ~100-500 MB/s; network is often the bottleneck at 1-10 Gbps under load).

**Q9. How is data partitioned in HDFS in this project?**

- Events: partitioned by `year/month/event_type` (e.g., `/ecommerce/cleaned/events/year=2024/month=06/event_type=purchase/`)
- Transactions: partitioned by `year/month`
- This is Hive-style partitioning. When Spark reads `event_type=purchase`, it only opens those directories — partition pruning — skipping irrelevant data entirely.

**Q10. What format is used to store data in HDFS and why?**

Apache Parquet (columnar format) with Snappy compression.
- **Columnar**: Only reads columns needed for a query; analytical queries typically use 3-5 columns from a 20-column table.
- **Snappy**: Fast compression/decompression (~500 MB/s) that reduces HDFS storage by ~3×.
- **Schema-embedded**: No separate schema file needed; Spark infers types automatically.

---

## SECTION 3: Apache Spark

**Q11. What is Apache Spark? How is it different from Hadoop MapReduce?**

| Feature | Hadoop MapReduce | Apache Spark |
|---------|-----------------|-------------|
| Processing model | Disk-based (write to HDFS after each step) | In-memory (RDD/DataFrame cached in RAM) |
| Speed | ~10× slower for iterative | Up to 100× faster for ML (iterative) |
| API | Low-level Java/Python | High-level DataFrame, SQL, MLlib, Streaming |
| Streaming | Not supported natively | Spark Structured Streaming |
| ML | Mahout (separate) | MLlib (built-in) |
| Fault tolerance | Block replication | RDD lineage (recompute lost partitions) |

For ALS (20 iterations), MapReduce would write 20 intermediate HDFS files. Spark caches the matrix in RAM and iterates without disk I/O.

**Q12. What are RDDs? What are DataFrames? Why do we prefer DataFrames?**

- **RDD** (Resilient Distributed Dataset): low-level, untyped, partitioned collection of objects. Fault-tolerant via lineage (knows how to recompute).
- **DataFrame**: RDD + schema (column names and types) + Catalyst query optimizer. Higher-level than RDDs.
- We prefer DataFrames because: Catalyst optimizer generates efficient physical plans; Tungsten execution engine uses off-heap memory for performance; SQL can be written over them; better Python interoperability.

**Q13. What is Spark SQL and how is it used in this project?**

Spark SQL allows writing SQL queries against DataFrames (registered as temporary views). In `sales_analytics_job.py`, the product trends query uses a CTE (WITH clause) and window functions:
```sql
WITH recent AS (
  SELECT product_id, SUM(final_price) FROM transactions
  WHERE event_date >= date_sub('2024-12-31', 30)
  GROUP BY product_id
), ...
```
Spark SQL is equivalent in performance to DataFrame API but more readable for complex analytical queries.

**Q14. What are window functions in Spark? Give an example from this project.**

Window functions compute a value for each row based on a "window" of related rows, without collapsing the result like GROUP BY does.

Example from `sales_analytics_job.py` — 7-day rolling revenue average:
```python
w7 = Window.orderBy("date").rowsBetween(-6, 0)
df = df.withColumn("revenue_7d_avg", F.avg("revenue").over(w7))
```
Also used in `cleaning_job.py` for deduplication:
```python
w = Window.partitionBy("user_id").orderBy(F.col("_ingestion_timestamp").desc())
df = df.withColumn("row_num", F.row_number().over(w)).filter(F.col("row_num") == 1)
```

**Q15. What is Spark's lazy evaluation? Why does it matter?**

Spark does not execute transformations (`.filter()`, `.groupBy()`, `.join()`) immediately — it builds a DAG (Directed Acyclic Graph) of operations. Execution only begins when an action is called (`.count()`, `.collect()`, `.write()`). This allows the Catalyst optimizer to reorder, combine, and optimize the entire query plan before execution. E.g., a filter pushed before a join dramatically reduces the join input size.

**Q16. What is `collect()` and why should it be avoided on large DataFrames?**

`.collect()` sends all rows from the distributed Spark cluster back to the driver (single machine). If the DataFrame has 10M rows, all 10M are sent over the network to the driver's memory. This defeats the purpose of distributed processing and causes OutOfMemoryError. We use `.take(n)`, `.count()`, or write to HDFS/PostgreSQL instead.

**Q17. What is a broadcast join and when do you use it?**

A broadcast join sends a small table to every executor node, eliminating the need to shuffle the large table during a join. In `recommendation_job.py`:
```python
.join(F.broadcast(products.select("product_id","name","category","price")), "product_id", "left")
```
The `products` table (~50K rows, ~5 MB) is broadcast to all executors. The `recommendations` table (potentially 100M+ rows) stays distributed and is never shuffled. Rule of thumb: broadcast tables < 10 MB.

**Q18. What is shuffle in Spark? How do you minimize it?**

Shuffle is the redistribution of data across partitions (across the network) during operations like `groupBy`, `join`, `orderBy`. It is expensive because it writes intermediate data to disk and transfers over the network.

Minimization strategies used in this project:
- Partition data by join key before operations (partition by `user_id` for recommendations)
- Use `spark.sql.adaptive.enabled=true` (AQE) — automatically coalesces small partitions
- Broadcast small tables
- Use `approxQuantile()` instead of exact quantile which requires shuffle

**Q19. What is Adaptive Query Execution (AQE) in Spark 3?**

AQE re-optimizes the query plan at runtime based on actual statistics (row counts, data sizes) collected after each shuffle. Key optimizations:
1. **Coalescing small partitions**: merges tiny post-shuffle partitions into larger ones
2. **Switching join strategies**: changes sort-merge join to broadcast join if a table turns out smaller than expected
3. **Skew join optimization**: splits large partitions that cause one task to run 10× longer than others

Enabled with `spark.sql.adaptive.enabled=true`.

---

## SECTION 4: Spark MLlib

**Q20. What is ALS collaborative filtering? How does it work mathematically?**

ALS factorizes the user-item interaction matrix R (n_users × n_items) into two lower-rank matrices:
- **U** (n_users × rank): user latent factor matrix
- **V** (n_items × rank): item latent factor matrix

Such that: **R ≈ U × Vᵀ**

Each latent factor captures an abstract "preference dimension" (e.g., preference for luxury items, preference for electronics).

**Alternating**: ALS fixes U and solves for V (least squares), then fixes V and solves for U — alternating until convergence. Each sub-problem is a standard least squares problem (closed-form solution).

**Implicit feedback**: For implicit data (view counts, click counts), the confidence matrix C is used: c_{ui} = 1 + α × r_{ui}, where α is the confidence scaling factor. Higher interaction count = higher confidence that the user "likes" the item.

**Q21. What hyperparameters does ALS have? What does each control?**

| Parameter | Our Value | Effect |
|-----------|-----------|--------|
| rank | 50 | Dimensionality of latent space. Higher = more expressive but overfits |
| maxIter | 20 | Alternating iterations. Diminishing returns after ~15-20 |
| regParam | 0.1 | L2 regularization to prevent overfitting |
| alpha | 40.0 | Confidence scaling for implicit feedback. Higher = more weight on observed interactions |

**Q22. What is the cold start problem in recommendation systems? How do you handle it?**

Cold start: new users have no interaction history, so the ALS model has no latent vector for them and cannot predict their preferences.

Our strategy:
- **New user (0 interactions)**: Return popularity-based recommendations (top products by purchase count × weighted rating)
- **Limited history (<5 events)**: Category-affinity hybrid (popular items from categories the user has touched)
- **New product**: Content metadata + category-level popularity

Setting `coldStartStrategy="drop"` in ALS tells Spark to exclude new users from evaluation rather than returning NaN predictions.

**Q23. What is Precision@K, Recall@K, MAP, and NDCG?**

For a user with K recommendations and a set of "relevant" items (score ≥ threshold):

- **Precision@K** = (relevant items in top K) / K  
  *"Of the K items I recommended, what fraction were actually relevant?"*

- **Recall@K** = (relevant items in top K) / (total relevant items)  
  *"Of all relevant items, what fraction did I find in the top K?"*

- **MAP@K** (Mean Average Precision): AP@K for each user = average of Precision@k at each rank position where a hit occurs. MAP = mean(AP@K) across all users. Accounts for ranking order.

- **NDCG@K** (Normalized Discounted Cumulative Gain): DCG@K = Σ(relevance / log2(rank+1)). NDCG = DCG / IDCG (ideal DCG). Heavily penalizes relevant items appearing late in the list.

**Q24. What is K-Means clustering? How does it work?**

K-Means partitions n observations into K clusters where each observation belongs to the cluster with the nearest mean (centroid).

**Algorithm:**
1. Initialize K centroids (random or K-Means++ for better initialization)
2. Assign each point to the nearest centroid (Euclidean distance)
3. Recompute centroids as the mean of all points in each cluster
4. Repeat steps 2-3 until centroids converge or maxIter reached

**Spark MLlib** distributes this: each executor computes partial sums for its local data partition; driver aggregates to update centroids.

**Q25. What is the silhouette score? What values indicate good clustering?**

The silhouette score measures how similar a point is to its own cluster (cohesion) vs. other clusters (separation):

```
s(i) = (b(i) - a(i)) / max(a(i), b(i))
```

- a(i) = mean distance to other points in same cluster (intra-cluster distance)
- b(i) = mean distance to points in nearest other cluster (inter-cluster distance)

Range: **[-1, 1]**
- Close to +1: point is well-matched to its cluster, far from others
- Close to 0: point is on the boundary between clusters
- Close to -1: point may be in the wrong cluster

**Good clustering**: silhouette > 0.5. For behavioural data, 0.3–0.6 is typical.

**Q26. Why do we standardize features before K-Means?**

K-Means uses Euclidean distance. Without standardization:
- `total_spend` ranges from $0 to $50,000
- `avg_rating_given` ranges from 1.0 to 5.0

The distance will be dominated by spend, and rating will have negligible effect. StandardScaler transforms each feature to have mean=0 and std=1, giving equal weight to all dimensions.

**Q27. How do you choose K in K-Means? Explain the elbow method.**

The **elbow method** plots WSSSE (Within-Cluster Sum of Squared Errors) against K. As K increases, WSSSE always decreases. The "elbow" is the point where the rate of decrease sharply flattens — adding more clusters gives diminishing returns. We test K=2 through K=8, find the elbow, and use that K.

We also consider: **Silhouette score** (higher = better), **business interpretability** (6 segments are actionable; 20 are not).

---

## SECTION 5: Apache Kafka & Streaming

**Q28. What is Apache Kafka? What problem does it solve?**

Kafka is a distributed event streaming platform (publish-subscribe + log). It solves the problem of high-throughput, fault-tolerant, ordered event delivery between producers (e-commerce app generating events) and consumers (Spark Streaming job processing them).

Key concepts:
- **Topic**: Named stream of events (e.g., `ecommerce-events`)
- **Partition**: Unit of parallelism — a topic with 3 partitions allows 3 consumers in parallel
- **Offset**: Position in the partition log — consumers track their offset
- **Consumer group**: Multiple consumers sharing partitions for parallel processing

**Q29. What is Spark Structured Streaming? How does it differ from DStream?**

Structured Streaming is the modern Spark streaming API (Spark 2.0+), built on DataFrames:

| Feature | DStream (old) | Structured Streaming |
|---------|--------------|---------------------|
| API | RDD-based | DataFrame-based |
| Latency | ~1s (micro-batch) | Micro-batch or continuous |
| Event time | Manual watermark | Built-in watermark support |
| Exactly-once | Complex | Built-in |
| State | Manual checkpointing | Automatic checkpointing |

In this project, Structured Streaming reads from Kafka topics, applies windowed aggregations with `.withWatermark()`, and writes results to Redis and PostgreSQL.

**Q30. What is a watermark in Spark Structured Streaming?**

A watermark defines how late data can arrive before Spark stops waiting for it. Example from our streaming job:
```python
.withWatermark("event_ts", "2 minutes")
```
This tells Spark: "Wait up to 2 minutes for late events. Events older than (max_event_time - 2 minutes) will be dropped." Without watermarks, Spark must keep all state indefinitely for unbounded streams.

**Q31. What is the difference between tumbling and sliding windows?**

- **Tumbling window**: Non-overlapping, fixed-size windows. Events in `[0, 10s)` → window 1; events in `[10, 20s)` → window 2.
  - Used for: events-per-second (10-second tumbling window)

- **Sliding window**: Overlapping windows. Window size 10 min, slide 1 min → windows at `[0:00, 0:10]`, `[0:01, 0:11]`, `[0:02, 0:12]`...
  - Used for: trending products (we want a continuously updated view of the last 10 minutes)

**Q32. What are Kafka partitions and why do they matter for performance?**

Partitions are the unit of parallelism in Kafka. Each partition is an ordered, immutable sequence of messages stored on disk. Key properties:
- One consumer per partition (within a consumer group) — more partitions = more parallel consumers
- Messages with the same key always go to the same partition (preserves ordering per user)
- Replication: each partition has one leader (handles reads/writes) and N-1 followers

In this project, all topics have 3 partitions → our Spark Streaming job can use up to 3 parallel tasks per topic read.

**Q33. What is exactly-once semantics in Kafka/Spark Streaming?**

Event delivery guarantees:
- **At-most-once**: May lose messages (fire and forget)
- **At-least-once**: May process duplicates (retry on failure)
- **Exactly-once**: Each message processed exactly once, even on failure

Spark Structured Streaming achieves exactly-once via:
1. Idempotent writes (deduplication on re-execution)
2. Checkpointing (stores Kafka offsets + state to HDFS/S3)
3. On failure, restart from the last checkpoint

---

## SECTION 6: Database & Architecture

**Q34. Why use PostgreSQL alongside HDFS? Don't they overlap?**

They serve different layers:
- **HDFS**: Data lake — stores raw, cleaned, and curated historical data at massive scale. Designed for batch reads, not sub-millisecond queries.
- **PostgreSQL**: Serving layer — stores ML model outputs (recommendations, segments), aggregated analytics, and application metadata. Optimized for indexed lookups by user_id, product_id.

API response time: HDFS → Spark → result: seconds. PostgreSQL → result: milliseconds. Users expect instant responses; the dashboard cannot wait for Spark to finish a query.

**Q35. What is Redis used for in this project?**

Redis serves three roles:
1. **Cache**: Stores API responses (recommendations, analytics) with TTL. First request computes from PostgreSQL; subsequent requests hit Redis (sub-millisecond).
2. **Real-time store**: Spark Streaming writes trending products, active user counts, events/sec to Redis keys. Dashboard reads these directly.
3. **Pub/Sub**: Spark Streaming publishes to Redis channels; FastAPI SSE endpoints subscribe and push to browser clients (WebSocket alternative).

**Q36. Explain the cache-aside pattern used in the backend.**

```python
async def get_recommendations(user_id, top_k):
    # 1. Check cache
    cached = await cache.get(f"recs:{user_id}:k{top_k}")
    if cached:
        return cached          # ~0.1ms

    # 2. Cache miss → query PostgreSQL
    rows = await db.execute(...)  # ~5-20ms

    # 3. Store in cache with TTL
    await cache.set(f"recs:{user_id}:k{top_k}", result, ttl=3600)
    return result
```

TTL strategy: Recommendations cache for 1 hour (model updates infrequently). Streaming metrics cache for 60 seconds (must stay fresh). Analytics cache for 5 minutes.

**Q37. What is the purpose of database migrations (Alembic)?**

Migrations track schema changes in version control. Instead of running manual `ALTER TABLE` statements, Alembic generates Python migration scripts that can be applied (`upgrade`) or rolled back (`downgrade`). This ensures the schema stays synchronized across development, staging, and production environments.

**Q38. Why use async (asyncio) for the FastAPI backend?**

FastAPI uses Python's asyncio event loop. With async database drivers (asyncpg) and async Redis (aioredis), a single-threaded Python process can handle thousands of concurrent HTTP connections by switching between coroutines while waiting for I/O (network, database). Blocking I/O would stall the entire process.

---

## SECTION 7: System Design & Architecture

**Q39. What is SSE (Server-Sent Events)? How is it used here?**

SSE is an HTTP-based protocol where the server pushes events to the browser over a persistent connection. Unlike WebSockets, SSE is unidirectional (server → client) and automatically reconnects. We use SSE for:
- `/api/v1/streaming/sse/metrics` — pushes metrics every 3 seconds
- `/api/v1/streaming/sse/events` — pushes new live events every 2 seconds

The browser uses the `EventSource` API. SSE works over standard HTTP/1.1 and through proxies; WebSocket requires connection upgrades.

**Q40. How does the real-time pipeline work end-to-end?**

```
1. Kafka Producer generates 100 events/sec → Kafka topic (ecommerce-events)
2. Spark Structured Streaming reads topic in micro-batches (every 5s)
3. Applies windowed aggregations:
   - 5-min sliding window → active_users count → Redis key
   - 10-min sliding window → trending products → Redis sorted set
4. Publishes to Redis pub/sub channels
5. FastAPI SSE endpoint subscribes to Redis → polls every 2-3s
6. Browser EventSource receives updates → React state update → chart re-render
```

End-to-end latency: ~5-8 seconds (Kafka micro-batch 5s + Redis read + SSE push).

**Q41. What JWT (JSON Web Token) roles are implemented and why?**

Three roles with different access levels:
- **admin**: Full access — pipeline control, model management, user management
- **analyst**: Read analytics, segments, reports — cannot manage pipeline
- **user**: Personal recommendations and profile only

Role enforcement: `Depends(require_admin)` in FastAPI routes. The JWT payload contains `{"sub": email, "role": "admin", "type": "access"}`. On each request, the token is verified cryptographically (HMAC-SHA256) and the role is checked — no database roundtrip needed.

**Q42. Why use Docker Compose for this project?**

The project requires 9 services (PostgreSQL, Redis, Zookeeper, Kafka, HDFS NameNode, HDFS DataNode, Spark Master, Spark Worker, Backend, Frontend). Docker Compose:
- Defines all services, their dependencies, health checks, and network configuration in one file
- Creates an isolated network (`bigdata-net`) so services communicate by hostname
- Mounts named volumes for data persistence across container restarts
- Allows one-command startup: `docker compose up -d`

---

## SECTION 8: Data Engineering

**Q43. What is the ETL pipeline in this project?**

**Extract**: Data generator creates synthetic CSV data → HDFS ingestion reads CSV and writes Parquet to HDFS `/ecommerce/raw/`

**Transform**: Spark cleaning job reads raw, applies:
- Deduplication (window function row_number)
- Null filling (sensible defaults per type)
- Timestamp standardization (multiple format parsing)
- Price range validation (IQR-based outlier capping)
- Foreign key validation (invalid user/product IDs removed)
- Category standardization

**Load**: Cleaned data written to HDFS `/ecommerce/cleaned/` → Feature engineering writes to `/ecommerce/curated/` → ML outputs written to PostgreSQL.

**Q44. How is data quality measured in this project?**

The `DataQualityTracker` class accumulates metrics per entity:
```python
quality_score = (valid_count / raw_count) × 100
```
The cleaning job produces a `data_quality_reports` table in PostgreSQL with:
- raw_count, valid_count, rejected_count
- duplicates_removed, nulls_filled, invalid_ids
- corrupt_timestamps, invalid_prices, outliers_capped
- quality_score (0–100%)

The Data Quality dashboard page visualizes these per entity.

**Q45. Why generate synthetic data instead of using a real dataset?**

1. **Scale control**: Real datasets rarely have 10M events; we can benchmark at any scale.
2. **Privacy**: No GDPR/PII concerns.
3. **Veracity demonstration**: We can deliberately inject dirty records and prove our cleaning works.
4. **Reproducibility**: `--seed 42` produces the same dataset every time.
5. **Realistic distributions**: We use power-law (Zipf) for user popularity and product popularity (20% of products generate 80% of events), log-normal for prices, and bimodal hour distribution — matching real e-commerce patterns.

**Q46. What is the interaction matrix and how is it built?**

The interaction matrix is the input to ALS — a sparse matrix where rows are users, columns are products, and values are interaction strength scores.

Built in `feature_engineering_job.py`:
```
interaction_strength(user, product) = 
  Σ(event_count(event_type) × weight(event_type)) 
  + (avg_explicit_rating - 3) × 2  [if reviews exist]
```

The matrix is then converted to integer indices (required by Spark MLlib ALS): `StringIndexer` maps `user_id` → integer and `product_id` → integer. The index mappings are saved to HDFS for decoding recommendations back to original IDs.

**Sparsity**: With 100K users and 50K products, the full matrix has 5 billion entries. The interaction matrix has ~1M entries → density of 0.002% — highly sparse, which is normal and expected for collaborative filtering.

---

## SECTION 9: Performance & Scalability

**Q47. How does Spark achieve parallelism?**

Spark divides a DataFrame into partitions (logical chunks). Each partition is processed by one task running on one executor core. With 4 executor cores and a DataFrame split into 8 partitions, 4 tasks run simultaneously. When 4 finish, the next 4 start. `spark.default.parallelism = 8` in our config sets the target partition count.

**Q48. What is `spark.sql.shuffle.partitions` and what value is appropriate?**

This controls the number of partitions after a shuffle operation (e.g., groupBy, join). Default is 200. For small datasets, 200 partitions creates tiny tasks with high overhead. We set it to 8 (matching our parallelism). Rule of thumb: 128 MB per partition. For 10M records (~5 GB): 5000/128 ≈ 40 partitions.

**Q49. What are the main performance bottlenecks in this project?**

1. **Shuffle**: groupBy on events → shuffle by user_id. Mitigated by partitioning events by user_id before grouping.
2. **ALS iterations**: 20 iterations × matrix factorization. Mitigated by `.cache()` on training data.
3. **HDFS write speed**: Sequential block writes. Mitigated by Parquet (compressed) + parallel writes.
4. **Cold start for recommendations**: First request triggers PostgreSQL query. Mitigated by Redis cache (TTL=1h).

**Q50. How would you scale this system to handle 100× more data?**

| Component | Scale change |
|-----------|-------------|
| HDFS | Add DataNodes (replication factor = 3); increase block count |
| Spark | Add executor nodes; increase `spark.executor.instances` |
| Kafka | Add brokers; increase partition count |
| PostgreSQL | Add read replicas; partition `recommendations` table by `user_id` hash |
| Redis | Redis Cluster (sharded) |
| ALS training | Use GPU-accelerated Spark (cuML) or distribute to more workers |
| Streaming | Reduce trigger interval from 5s to 1s; increase Kafka consumers |

---

## SECTION 10: Project-Specific Questions

**Q51. What is the difference between implicit and explicit feedback in ALS?**

- **Explicit**: User directly rates an item (1–5 stars). Clean signal but sparse (most users don't rate).
- **Implicit**: Infer preference from behaviour (views, purchases, time spent). Noisy but abundant.

We use `implicitPrefs=True` because 96% of our events are implicit (view, click, search, cart). For implicit feedback, ALS treats `r_{ui}` as confidence rather than actual preference: `c_{ui} = 1 + α × r_{ui}`. Higher interaction count = more confidence that the user likes the product.

**Q52. How do you evaluate whether K-Means labels are meaningful?**

We do NOT hardcode labels like "Champions" — they are derived from measured cluster statistics:
1. Compute mean of each feature per cluster (spend, frequency, recency, etc.)
2. Rank clusters on key dimensions
3. Assign label from pool based on composite rank

This means if the data distribution changes (e.g., economic downturn reduces average spend), the cluster characteristics — and therefore labels — update automatically when the model is retrained.

**Q53. What happens if Kafka is down? Does the system fail completely?**

No. Graceful degradation:
- Kafka unavailable → Spark Streaming job fails to connect → real-time metrics go stale in Redis
- Dashboard shows "Kafka: OFFLINE" in system health
- Batch analytics, recommendations, and segments continue working normally from PostgreSQL
- When Kafka recovers, the producer reconnects automatically (retry logic)

The `StreamingMetrics` schema defaults `kafka_connected=False` so the dashboard shows the correct status.

**Q54. Why use FastAPI instead of Flask/Django?**

- **Async**: FastAPI is built on asyncio (Starlette) — handles thousands of concurrent connections without threading
- **Automatic API docs**: Swagger UI generated from Pydantic schemas
- **Pydantic v2**: Fast validation with type safety; prevents SQL injection by rejecting malformed inputs
- **WebSocket support**: Native, without extra libraries
- **Performance**: Benchmarks consistently 2-3× faster than Flask (Starlette is the 3rd fastest Python framework)

**Q55. What are the security measures implemented?**

| Threat | Mitigation |
|--------|-----------|
| SQL injection | SQLAlchemy parameterized queries; Pydantic input validation |
| Broken authentication | JWT with HMAC-SHA256; bcrypt password hashing |
| Sensitive data exposure | No secrets in code; `.env` excluded from git |
| Excessive API requests | Rate limiting via slowapi |
| CORS | Explicit allowed origins list |
| Token theft | Short access token TTL (60 min); refresh token rotation |
| Missing authorization | Role-based access on every route (`require_admin`, `require_analyst`) |

**Q56. What makes this a "real" Big Data project vs. a fake one?**

Real indicators:
1. Spark processes data stored on HDFS — not local files or in-memory lists
2. ALS model is trained by Spark MLlib on the actual interaction matrix — not a mock
3. Evaluation metrics (Precision@K, NDCG) are computed from real model predictions
4. K-Means silhouette score is computed from real cluster distances
5. Dashboard numbers come from PostgreSQL which was populated by Spark jobs
6. Data quality scores reflect actual dirty records found by the cleaning job
7. Trending products reflect actual weighted interaction counts in a sliding window

Nothing is hardcoded. If the pipeline hasn't run, the dashboard shows empty states with instructions to run it.

---

## Quick Reference: Common Interview Trap Questions

**"Why not use pandas instead of Spark?"**
Pandas runs on a single machine. 10M rows × 20 columns = ~1.6 GB — fits in RAM but pandas is single-threaded. At 100M+ rows, pandas runs out of memory. Spark distributes across a cluster and processes partitions in parallel.

**"Why not use a simple recommendation library like Surprise?"**
Surprise runs on a single machine. For 1M interactions on 100K users and 50K items, the memory requirement exceeds a typical laptop. Spark MLlib's ALS distributes the matrix factorization across executors.

**"Your replication factor is 1 — isn't that a problem?"**
Yes, in production. Development uses 1 DataNode, so replication factor = 1 makes sense. Production deployments must use ≥ 3 DataNodes and replication factor = 3. We document this limitation clearly.

**"How do you know the recommendations are good?"**
We compute Precision@K, Recall@K, MAP@K, and NDCG@K on a held-out 20% test set. These metrics are stored in the `ml_models` table and displayed on the ML Models dashboard page. We do not claim the model is "good" — we show the actual computed metrics and let the evaluator judge.
