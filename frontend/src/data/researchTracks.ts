/**
 * Verified project research tracks, architecture nodes, Big Data 5Vs,
 * and ML metric glossary grounded in repository files, reports, and notebooks.
 */

export interface MetricDefinition {
  key: string
  name: string
  category: 'Recommendation' | 'Clustering' | 'Classification' | 'Commerce'
  formula: string
  range: string
  direction: 'Higher is better' | 'Lower is better' | 'Context-dependent'
  description: string
}

export const METRIC_GLOSSARY: Record<string, MetricDefinition> = {
  ALS: {
    key: 'ALS',
    name: 'Alternating Least Squares (Implicit CF)',
    category: 'Recommendation',
    formula: 'min_{X,Y} sum_{u,i} c_{ui}(p_{ui} - x_u^T y_i)^2 + lambda(||X||^2 + ||Y||^2), c_{ui} = 1 + alpha * r_{ui}',
    range: 'Latent rank k (10 in snapshot DB; 50 in PySpark defaults)',
    direction: 'Context-dependent',
    description:
      'Matrix factorization algorithm in Spark MLlib that learns latent user and product vectors from weighted implicit interactions (view 1.0, search 1.5, click 2.0, wishlist 3.0, cart_add 4.0, cart_remove 1.0, review 4.5, purchase 5.0).',
  },
  KMeans: {
    key: 'KMeans',
    name: 'K-Means Behavioral Customer Clustering',
    category: 'Clustering',
    formula: 'argmin_C sum_{k=1..K} sum_{x in C_k} ||z(x) - mu_k||^2, where z(x) = (x - mu) / sigma',
    range: 'K = 6 clusters in local snapshot (8,000 users); K = 5 in 10M report track',
    direction: 'Context-dependent',
    description:
      'Partitions customers into behavioral cohorts after StandardScaler normalization across 10 RFM and browsing features (spend, frequency, AOV, recency, category diversity, sessions, views, carts, rating, return rate).',
  },
  RMSE: {
    key: 'RMSE',
    name: 'Root Mean Squared Error',
    category: 'Recommendation',
    formula: 'sqrt(mean((r_ui - r_hat_ui)^2))',
    range: '[0, +inf)',
    direction: 'Lower is better',
    description:
      'Measures average prediction error between predicted and actual implicit confidence scores. Penalizes larger errors more heavily.',
  },
  'Precision@K': {
    key: 'Precision@K',
    name: 'Precision at Cutoff K',
    category: 'Recommendation',
    formula: 'relevant_items_in_top_K / K',
    range: '[0.0, 1.0]',
    direction: 'Higher is better',
    description:
      'Fraction of the top-K recommended items that match a user’s held-out interactions.',
  },
  'Recall@K': {
    key: 'Recall@K',
    name: 'Recall at Cutoff K',
    category: 'Recommendation',
    formula: 'relevant_items_in_top_K / total_relevant_items',
    range: '[0.0, 1.0]',
    direction: 'Higher is better',
    description:
      'Fraction of all relevant held-out items for a user that appear inside the top-K recommendations.',
  },
  'MAP@K': {
    key: 'MAP@K',
    name: 'Mean Average Precision at K',
    category: 'Recommendation',
    formula: 'mean_u( (1/min(|Rel_u|, K)) * sum_{i=1..K} Precision@i * rel(i) )',
    range: '[0.0, 1.0]',
    direction: 'Higher is better',
    description:
      'Order-aware precision averaged across all evaluated users. Rewards placing relevant products earlier in the ranked list.',
  },
  'NDCG@K': {
    key: 'NDCG@K',
    name: 'Normalized Discounted Cumulative Gain at K',
    category: 'Recommendation',
    formula: 'DCG@K / IDCG@K, where DCG@K = sum_{i=1..K} rel_i / log2(i + 1)',
    range: '[0.0, 1.0]',
    direction: 'Higher is better',
    description:
      'Position-sensitive ranking metric comparing actual ranking gain against an ideal ranking. Top ranks carry logarithmic weight advantage.',
  },
  Silhouette: {
    key: 'Silhouette',
    name: 'Silhouette Coefficient',
    category: 'Clustering',
    formula: '(b(i) - a(i)) / max(a(i), b(i))',
    range: '[-1.0, +1.0]',
    direction: 'Higher is better',
    description:
      'Measures intra-cluster cohesion vs nearest-cluster separation using squared Euclidean distance on standardized behavioral features.',
  },
  WSSSE: {
    key: 'WSSSE',
    name: 'Within-Set Sum of Squared Errors',
    category: 'Clustering',
    formula: 'sum_k sum_{x in C_k} ||x - mu_k||^2',
    range: '[0, +inf)',
    direction: 'Lower is better',
    description:
      'Total squared distance of customers from their assigned cluster centroid. Tracked across K=2..12 in Elbow diagnostics.',
  },
  'ROC-AUC': {
    key: 'ROC-AUC',
    name: 'Receiver Operating Characteristic AUC',
    category: 'Classification',
    formula: 'Integral of TPR(FPR) from FPR=0 to 1',
    range: '[0.5, 1.0] (0.5 = random)',
    direction: 'Higher is better',
    description:
      'Probability that a randomly selected purchasing session receives a higher predicted purchase probability than a non-purchasing session.',
  },
  'PR-AUC': {
    key: 'PR-AUC',
    name: 'Precision-Recall Area Under Curve',
    category: 'Classification',
    formula: 'Average precision across all recall thresholds',
    range: '[pos_rate, 1.0]',
    direction: 'Higher is better',
    description:
      'Preferred metric under class imbalance (e.g., 15.63% buyers in Online Shoppers). Evaluates minority-class precision-recall trade-off.',
  },
  ConversionRate: {
    key: 'ConversionRate',
    name: 'Session / Order Conversion Rate',
    category: 'Commerce',
    formula: 'completed_orders / total_checkout_or_sessions * 100',
    range: '[0%, 100%]',
    direction: 'Higher is better',
    description:
      'Share of purchase-intent sessions or checkouts resulting in completed transactions.',
  },
  CartAbandonment: {
    key: 'CartAbandonment',
    name: 'Cart Abandonment Rate',
    category: 'Commerce',
    formula: 'abandoned_carts / (completed_orders + abandoned_carts) * 100',
    range: '[0%, 100%]',
    direction: 'Lower is better',
    description:
      'Proportion of initiated cart workflows not converted into completed orders.',
  },
  CLV: {
    key: 'CLV',
    name: 'Customer Lifetime Value Tiering',
    category: 'Commerce',
    formula: 'Observed cumulative spend + purchase frequency segmentation',
    range: 'Tiered (Bronze -> Platinum)',
    direction: 'Higher is better',
    description:
      'Aggregates total historical customer spend and order frequency into Platinum, Gold, Silver, and Bronze tiers.',
  },
  AOV: {
    key: 'AOV',
    name: 'Average Order Value',
    category: 'Commerce',
    formula: 'total_revenue / total_completed_orders',
    range: '$0+',
    direction: 'Higher is better',
    description:
      'Mean revenue generated per completed order ($289.24 across 9,176 completed orders in the local snapshot).',
  },
  RepeatRate: {
    key: 'RepeatRate',
    name: 'Repeat Purchase Rate',
    category: 'Commerce',
    formula: 'buyers_with_2_or_more_orders / unique_purchasing_customers * 100',
    range: '[0%, 100%]',
    direction: 'Higher is better',
    description:
      'Percentage of purchasing customers who have placed more than one completed order (38.55% in the local snapshot).',
  },
}

// ─── Interactive Architecture Nodes ──────────────────────────────────────────

export interface ArchitectureNode {
  id: string
  order: number
  title: string
  shortLabel: string
  layer: 'Ingestion' | 'Storage' | 'Processing' | 'ML & Analytics' | 'Serving' | 'Presentation'
  accent: 'cyan' | 'blue' | 'violet' | 'emerald'
  role: string
  inputs: string[]
  outputs: string[]
  modules: string[]
  serviceKey?: string // maps to GET /api/v1/system/health service name
  intendedVsLocal: string
}

export const ARCHITECTURE_NODES: ArchitectureNode[] = [
  {
    id: 'events',
    order: 1,
    title: 'Kaggle E-Commerce Datasets & Sources',
    shortLabel: 'Events',
    layer: 'Ingestion',
    accent: 'cyan',
    role: 'Authentic real-world e-commerce datasets from Kaggle (stored in csv files/) across 8 interaction types (view, click, search, wishlist, cart_add, cart_remove, purchase, review) with 10M+ interactions, 1,000,000 customers, and 49,999 products.',
    inputs: ['Real-world Kaggle E-Commerce CSVs (csv files/)', '12 CSV files (~800 MB): users, products, transactions, events, reviews'],
    outputs: ['users, products, transactions, events, reviews CSV/Parquet', 'Live Kafka JSON event payloads'],
    modules: ['csv files/*.csv', 'data/schemas/schema.py', 'bigdata/spark/ingestion_job.py'],
    intendedVsLocal: 'Authentic Kaggle dataset ingested; local snapshot holds 150K events seeded in SQLite.',
  },
  {
    id: 'kafka',
    order: 2,
    title: 'Apache Kafka & Batch Ingestion',
    shortLabel: 'Kafka + Batch',
    layer: 'Ingestion',
    accent: 'blue',
    role: 'Ingests high-velocity real-time events via 4 Kafka topics (ecommerce-events, purchase-events, click-events, search-events) alongside batch CSV ingestion.',
    inputs: ['kafka/producer/event_producer.py JSON stream', 'Raw CSV exports'],
    outputs: ['Partitioned topic streams (3 partitions/topic)', 'Raw batch staging payloads'],
    modules: ['kafka/producer/event_producer.py', 'scripts/create_topics.sh', 'bigdata/spark/ingestion_job.py'],
    serviceKey: 'Kafka',
    intendedVsLocal: 'Designed container service (Confluent Kafka 7.5). Reports live only when broker responds to /system/health.',
  },
  {
    id: 'hdfs',
    order: 3,
    title: 'Hadoop HDFS Data Lake',
    shortLabel: 'HDFS',
    layer: 'Storage',
    accent: 'cyan',
    role: 'Provides fault-tolerant distributed storage partitioned by Hive-style directories (year/month/event_type) across /ecommerce/raw, /cleaned, /curated, and /models using 128 MB blocks and Snappy-compressed Parquet.',
    inputs: ['Raw ingested records', 'Spark cleaned and curated DataFrames'],
    outputs: ['Partitioned Parquet lakes', 'Streaming checkpoints & quality JSON reports'],
    modules: ['docker/hadoop/Dockerfile.namenode', 'docker/hadoop/hadoop-config/hdfs-site-namenode.xml', 'scripts/hdfs_init.sh', 'bigdata/utils/hdfs_utils.py'],
    serviceKey: 'HDFS',
    intendedVsLocal: 'Designed Docker NameNode/DataNode topology. In local standalone mode, curated Parquet resides in data/curated/.',
  },
  {
    id: 'spark-etl',
    order: 4,
    title: 'Spark Cleaning & Feature Engineering',
    shortLabel: 'Spark ETL',
    layer: 'Processing',
    accent: 'violet',
    role: 'Runs distributed PySpark DataFrame cleaning (row_number deduplication, multi-format timestamp repair, IQR outlier capping, FK checks) and constructs weighted user-item interaction matrices plus 10 standardized RFM behavioral features.',
    inputs: ['Raw events & transactions', 'Product & user dimension tables'],
    outputs: ['interactions_train_v1.2.0.parquet (97,449 rows)', 'customer_features_v1.2.0.parquet (8,000 rows)', 'data_quality_reports'],
    modules: ['bigdata/spark/cleaning_job.py', 'bigdata/spark/feature_engineering_job.py', 'bigdata/ml_engine/etl.py'],
    serviceKey: 'Spark',
    intendedVsLocal: 'PySpark ETL implemented in bigdata/; local demo snapshot produced via scripts/run_full_pipeline.py.',
  },
  {
    id: 'spark-ml',
    order: 5,
    title: 'Spark SQL Analytics & MLlib Engine',
    shortLabel: 'Analytics + ML',
    layer: 'ML & Analytics',
    accent: 'violet',
    role: 'Computes 14 Spark SQL business analytics tables and trains Implicit ALS collaborative filtering, K-Means behavioral clustering (K=2..12 sweep), and Logistic Regression purchase-intent models tracked via MLflow.',
    inputs: ['Curated Parquet interactions & features', 'Online Shoppers dataset (Kaggle notebook track)'],
    outputs: ['Top-K ALS recommendations & metrics', 'K-Means cluster centroids & profiles', '14 SQL analytics tables'],
    modules: ['bigdata/analytics/sales_analytics_job.py', 'bigdata/ml_engine/als.py', 'bigdata/ml_engine/kmeans.py', 'bigdata/ml_engine/evaluate.py', 'bigdata/ml_engine/pipeline.py'],
    serviceKey: 'Spark',
    intendedVsLocal: 'Executed in local Spark/Python & Kaggle PySpark 4.0.0; outputs archived in database/ecommerce.db, mlruns/, and csv files/.',
  },
  {
    id: 'serving-db',
    order: 6,
    title: 'PostgreSQL / SQLite & Redis Cache',
    shortLabel: 'DB + Redis',
    layer: 'Serving',
    accent: 'emerald',
    role: 'PostgreSQL (or local SQLite ecommerce.db) persists precomputed KPIs, segment profiles, product catalog, and model registry metadata. Redis caches analytics/recommendations and powers real-time pub/sub event feeds.',
    inputs: ['Spark SQL output tables', 'Spark Structured Streaming window aggregations'],
    outputs: ['Sub-millisecond cached JSON responses', 'Real-time sorted-set event feed (last 500)'],
    modules: ['database/migrations/001_init.sql', 'database/init_schema.py', 'backend/app/db/database.py', 'backend/app/db/redis_client.py'],
    serviceKey: 'PostgreSQL',
    intendedVsLocal: 'PostgreSQL 16 + Redis 7.2 in Docker; local mode uses SQLite database/ecommerce.db and InMemoryRedis fallback.',
  },
  {
    id: 'fastapi',
    order: 7,
    title: 'FastAPI REST, SSE & WebSocket Layer',
    shortLabel: 'FastAPI',
    layer: 'Serving',
    accent: 'emerald',
    role: 'Async Python API at http://localhost:8000/api/v1 providing JWT authentication, RBAC role guards, cache-aside recommendation endpoints with cold-start fallback, analytics endpoints, and SSE/WebSocket streaming.',
    inputs: ['SQLAlchemy async DB queries', 'Redis cache & pub/sub streams'],
    outputs: ['JSON REST responses (/analytics, /recommendations, /segments, /system)', 'SSE / WebSocket real-time streams'],
    modules: ['backend/app/main.py', 'backend/app/api/analytics.py', 'backend/app/api/recommendations.py', 'backend/app/api/streaming.py', 'backend/app/api/system.py'],
    serviceKey: 'Backend API',
    intendedVsLocal: 'Runs on http://localhost:8000 when started; when offline, frontend falls back to verified read-only snapshots.',
  },
  {
    id: 'nextjs',
    order: 8,
    title: 'Next.js 14 Analytics & Presentation UI',
    shortLabel: 'Next.js UI',
    layer: 'Presentation',
    accent: 'cyan',
    role: 'Interactive presentation showcase and multi-route operational dashboard built with Next.js 14 App Router, TypeScript, Tailwind CSS, Recharts, TanStack Query, and Zustand.',
    inputs: ['FastAPI live REST/SSE endpoints', 'Verified local DB snapshot & server-paginated Research CSV adapter'],
    outputs: ['Interactive KPIs, cluster scatter plots, recommendation inspector, data lab, & system health UI'],
    modules: ['frontend/src/app/page.tsx', 'frontend/src/app/dashboard/*', 'frontend/src/app/research/page.tsx', 'frontend/src/lib/api.ts'],
    intendedVsLocal: 'Currently running on http://localhost:3000.',
  },
]

// ─── Big Data 5Vs ────────────────────────────────────────────────────────────

export interface FiveVItem {
  v: 'Volume' | 'Velocity' | 'Variety' | 'Veracity' | 'Value'
  headline: string
  accent: 'cyan' | 'blue' | 'violet' | 'emerald' | 'amber'
  summary: string
  projectEvidence: string[]
}

export const BIG_DATA_5VS: FiveVItem[] = [
  {
    v: 'Volume',
    headline: 'Configurable 100K → 10M Event Generation & Storage',
    accent: 'cyan',
    summary:
      'Built to scale beyond single-node RDBMS limits using Snappy-compressed Parquet partitioned across HDFS (128 MB blocks).',
    projectEvidence: [
      'Small preset: 10K users · 5K products · 100K events',
      'Medium preset: 100K users · 50K products · 1M events',
      'Large preset: 500K users · 100K products · 10M events',
      'CSV analysis track: 10M transactions & 9.47M daily demand rows',
    ],
  },
  {
    v: 'Velocity',
    headline: 'Kafka Multi-Topic Ingestion & Sliding Window Streaming',
    accent: 'blue',
    summary:
      'Continuous event ingestion via Apache Kafka topics processed in Spark Structured Streaming micro-batches and pushed to Redis/SSE.',
    projectEvidence: [
      '4 Kafka topics: ecommerce-events, purchase-events, click-events, search-events',
      '10s tumbling window for events/sec · 1m tumbling window for revenue/min',
      '5m sliding window (1m slide) for active users · 10m window for trending SKUs',
      'FastAPI Server-Sent Events (/sse/metrics, /sse/events) & WebSocket (/ws)',
    ],
  },
  {
    v: 'Variety',
    headline: '8 Behavioral Event Types Across Heterogeneous Formats',
    accent: 'violet',
    summary:
      'Combines unstructured/semi-structured browsing logs, structured transactional records, product metadata, and review sentiments.',
    projectEvidence: [
      '8 event types: view (1.0), click (2.0), search (1.5), wishlist (3.0), cart_add (4.0), cart_remove (1.0), purchase (5.0), review (4.5)',
      'Storage formats: CSV raw feeds, JSON Kafka events, Parquet (v1.2.0), SQLite/PostgreSQL tables',
      '15 product categories, 3 device classes, 7 payment methods, 9 referrer channels',
    ],
  },
  {
    v: 'Veracity',
    headline: 'Automated Cleaning Pipeline & Quality Auditing',
    accent: 'emerald',
    summary:
      'Real-world Kaggle dataset ingestion with automated Spark cleaning, deduplication, schema validation, and IQR outlier resistance.',
    projectEvidence: [
      'Ingested from authentic Kaggle CSV files (csv files/) with 10M+ interactions and 1M users',
      'Spark cleaning_job.py applies row_number() dedup, multi-format date parsing, IQR price capping',
      'Saved snapshot (ecommerce.db) stores cleaned, validated entities (100% observed quality across 15K users, 3K products, 150K events, 10,464 txns)',
    ],
  },
  {
    v: 'Value',
    headline: 'Actionable Recommendations, Segments & Funnel BI',
    accent: 'amber',
    summary:
      'Transforms raw logs into Top-K personalized recommendations, RFM customer segments, purchase-intent alerts, and revenue BI.',
    projectEvidence: [
      'Implicit ALS collaborative filtering + segment-aware re-ranking + cold-start fallback',
      'K-Means clustering across 10 standardized behavioral features',
      '14 Spark SQL analytics tables: daily/monthly/hourly revenue, 5-stage funnel, CLV tiers',
    ],
  },
]

// ─── Documented Interaction Weights ──────────────────────────────────────────

export const DOCUMENTED_INTERACTION_WEIGHTS = [
  { event: 'view', weight: 1.0, shareReport10M: '42.0%', countReport10M: '4,200,000', desc: 'User viewed a product detail page' },
  { event: 'click', weight: 2.0, shareReport10M: '21.5%', countReport10M: '2,150,000', desc: 'User clicked a product card or result' },
  { event: 'search', weight: 1.5, shareReport10M: '12.5%', countReport10M: '1,250,000', desc: 'User queried search terms' },
  { event: 'wishlist', weight: 3.0, shareReport10M: '6.5%', countReport10M: '650,000', desc: 'User saved item to wishlist' },
  { event: 'cart_add', weight: 4.0, shareReport10M: '8.0%', countReport10M: '800,000', desc: 'User added item to shopping cart' },
  { event: 'cart_remove', weight: 1.0, shareReport10M: '2.5%', countReport10M: '250,000', desc: 'User removed item from cart' },
  { event: 'purchase', weight: 5.0, shareReport10M: '4.5%', countReport10M: '450,000', desc: 'User completed order checkout' },
  { event: 'review', weight: 4.5, shareReport10M: '2.5%', countReport10M: '250,000', desc: 'User submitted verified rating/review' },
]

// ─── Track 2: Online Shoppers Notebook & Report Experiments ─────────────────

export const NOTEBOOK_TRACK = {
  title: 'Online Shoppers Purchasing Intention (Kaggle PySpark Notebook)',
  sourceFile: 'notebook64392939a6.ipynb.txt & BigData_Commerce_Review2.pptx',
  rawSessions: 12330,
  duplicatesRemoved: 125,
  cleanSessions: 12205,
  nonPurchaseCount: 10297,
  purchaseCount: 1908,
  purchaseRatePct: 15.63,
  trainCount: 9815,
  trainNoPurchase: 8293,
  trainPurchase: 1522,
  testCount: 2390,
  testNoPurchase: 2004,
  testPurchase: 386,
  assembledFeatures: 35,
  classWeights: { class0: 0.5918, class1: 3.2244 },
  logisticRegression: {
    params: '3-fold CV (60 combos), regParam=0.05, elasticNetParam=1.0, maxIter=50',
    weightedMetrics: {
      accuracy: 0.8728,
      precision: 0.8837,
      recall: 0.8728,
      f1: 0.8772,
      rocAuc: 0.8920,
      prAuc: 0.6184,
      randomBaselinePrAuc: 0.1563,
    },
    purchaseClassMetrics: {
      precision: 0.5891,
      recall: 0.7021,
      f1: 0.6407,
      specificity: 0.9057,
    },
    confusionMatrix: { tn: 1815, fp: 189, fn: 115, tp: 271 },
  },
  kmeansSweep: [
    { k: 2, silhouette: 0.6814 },
    { k: 3, silhouette: 0.7280 },
    { k: 4, silhouette: 0.5625 },
    { k: 5, silhouette: 0.2654 },
    { k: 6, silhouette: 0.4670 },
  ],
  kmeansBestK: 3,
  kmeansBestSilhouette: 0.728,
  kmeansClusters: [
    {
      cluster: 0,
      label: 'Core Browsers',
      sessions: 10163,
      sharePct: 83.27,
      interactionCount: 25.96,
      durationSec: 956.99,
      productRelated: 23.55,
      pageValue: 6.25,
      bounceRate: 0.009,
      exitRate: 0.0314,
      engagement: 0.9601,
      purchaseRatePct: 15.39,
    },
    {
      cluster: 1,
      label: 'Low-Activity Bouncers',
      sessions: 936,
      sharePct: 7.67,
      interactionCount: 3.45,
      durationSec: 69.51,
      productRelated: 3.37,
      pageValue: 0.0,
      bounceRate: 0.161,
      exitRate: 0.1771,
      engagement: 0.6919,
      purchaseRatePct: 0.64,
    },
    {
      cluster: 2,
      label: 'High-Intent Shoppers',
      sessions: 1106,
      sharePct: 9.06,
      interactionCount: 143.59,
      durationSec: 5752.11,
      productRelated: 134.34,
      pageValue: 8.25,
      bounceRate: 0.006,
      exitRate: 0.0188,
      engagement: 0.9754,
      purchaseRatePct: 30.56,
    },
  ],
}

export const SIMULATED_CLASSIFIER_COMPARISON = {
  sourceFile: 'BigData_Commerce_Review2.pptx (Slide 10 — Study 1: 20,000 simulated sessions, seed 42)',
  note: 'Trained on the same 20,000 simulated session split so all seven classifiers are directly comparable. Logistic Regression and Linear SVM achieve the highest recall and ROC-AUC.',
  models: [
    { model: 'Logistic Regression', accuracy: 68.4, recall: 61.8, f1: 50.6, auc: 0.742 },
    { model: 'Linear SVM',          accuracy: 68.8, recall: 60.7, f1: 50.4, auc: 0.742 },
    { model: 'Decision Tree',       accuracy: 68.8, recall: 58.0, f1: 49.2, auc: 0.725 },
    { model: 'Naive Bayes',         accuracy: 73.5, recall: 38.4, f1: 43.1, auc: 0.701 },
    { model: 'Gradient Boosting',   accuracy: 77.0, recall: 28.2, f1: 39.0, auc: 0.736 },
    { model: 'KNN (k = 15)',        accuracy: 75.9, recall: 27.9, f1: 37.7, auc: 0.700 },
    { model: 'Random Forest',       accuracy: 69.0, recall: 33.2, f1: 35.9, auc: 0.654 },
  ],
}

export const REPORT_10M_TRACK = {
  sourceFile: 'E-Commerce_Recommendation_System_Project_Report.docx & Report_Team-3.pdf (Chapters 5–6)',
  datasetNote: 'Reported 10,000,000 customer interaction benchmark (8M train / 2M test) and 100,000-customer K=6 segmentation report track.',
  alsDefaults: { rank: 50, maxIter: 20, regParam: 0.1, alpha: 40.0, topK: 10 },
  alsComparison: [
    { model: 'Popularity Baseline', rmse: 1.315, precisionAt10: 0.094, recallAt10: 0.128, mapAt10: 0.072, ndcgAt10: 0.115 },
    { model: 'Unweighted ALS (rank=50)', rmse: 0.964, precisionAt10: 0.152, recallAt10: 0.214, mapAt10: 0.125, ndcgAt10: 0.189 },
    { model: 'Weighted Implicit ALS (rank=50, alpha=40)', rmse: 0.842, precisionAt10: 0.198, recallAt10: 0.268, mapAt10: 0.162, ndcgAt10: 0.241 },
  ],
  alsCutoffCurve: [
    { k: 5,  precision: 0.242, recall: 0.165, ndcg: 0.256, map: 0.184 },
    { k: 10, precision: 0.198, recall: 0.268, ndcg: 0.241, map: 0.162 },
    { k: 15, precision: 0.171, recall: 0.324, ndcg: 0.235, map: 0.149 },
    { k: 20, precision: 0.154, recall: 0.362, ndcg: 0.231, map: 0.140 },
    { k: 25, precision: 0.141, recall: 0.389, ndcg: 0.228, map: 0.134 },
    { k: 30, precision: 0.132, recall: 0.410, ndcg: 0.226, map: 0.129 },
  ],
  kmeansReportSummary: {
    k: 6,
    maxIter: 50,
    customersAnalyzed: 100000,
    silhouette: 0.642,
    wssse: 284510.4,
    clusters: [
      { cluster: 1, label: 'High-Value Loyalists',        count: 11400, sharePct: 11.4, avgSpendUsd: 1420.5, freq: 16.4, recencyDays: 8.2,  profile: 'Highest spend, frequent buyers, broad category diversity, low return rate.' },
      { cluster: 2, label: 'Regular Active Shoppers',     count: 24800, sharePct: 24.8, avgSpendUsd: 685.2,  freq: 9.2,  recencyDays: 18.5, profile: 'Consistent repeat orders, high cart conversion, positive product ratings.' },
      { cluster: 3, label: 'Frequent Browsers',           count: 28500, sharePct: 28.5, avgSpendUsd: 310.4,  freq: 4.5,  recencyDays: 24.1, profile: 'High session and view counts with moderate cart-to-purchase conversion.' },
      { cluster: 4, label: 'Occasional / Holiday Buyers', count: 14200, sharePct: 14.2, avgSpendUsd: 412.8,  freq: 3.1,  recencyDays: 45.6, profile: 'Higher average order value during promo windows, low session frequency.' },
      { cluster: 5, label: 'High-Return / Price Sensitive', count: 8600, sharePct: 8.6, avgSpendUsd: 245.1,  freq: 3.8,  recencyDays: 38.0, profile: 'Elevated cart removal & return rates, high comparison browsing.' },
      { cluster: 6, label: 'At-Risk / Inactive Users',    count: 12500, sharePct: 12.5, avgSpendUsd: 118.6,  freq: 1.4,  recencyDays: 78.4, profile: 'Long recency gap, low recent sessions; win-back target.' },
    ],
  },
  scaledPresentationTrack: {
    sourceFile: 'PPT_Team-3.pptx & BigData_Commerce_Review2_10M_Final.pptx (Slides 7–10)',
    note: 'Presentation deck reporting a 10,000,000-session scaling projection (8M train / 2M test) preserving the 87.28% accuracy / 0.892 ROC-AUC ratios.',
    confusionMatrix2M: { tn: 1518828, fp: 158159, fn: 96234, tp: 226779 },
    trainSplit: { total: 8000000, noPurchase: 6759200, purchase: 1240800, purchasePct: 15.51 },
    testSplit:  { total: 2000000, noPurchase: 1676987, purchase: 323013,  purchasePct: 16.15 },
  },
}
