<p align="center">
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app">
    <img src="./docs/live-site-banner.svg" alt="Launch Live Website on Vercel — E-Commerce Big Data Recommendation System" width="100%" />
  </a>
</p>

<p align="center">
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard">
    <img src="./docs/card-dashboard.svg" alt="Open Executive Dashboard" width="212" />
  </a>
  &nbsp;
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/recommendations">
    <img src="./docs/card-recommendations.svg" alt="Open ALS Recommender" width="212" />
  </a>
  &nbsp;
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/realtime">
    <img src="./docs/card-realtime.svg" alt="Open Real-Time Stream" width="212" />
  </a>
  &nbsp;
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app/research">
    <img src="./docs/card-research.svg" alt="Open Kaggle 12-CSV Data Lab" width="212" />
  </a>
</p>

<p align="center">
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app">
    <img src="https://img.shields.io/badge/LIVE_DEMO-Vercel_Production-000000?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo on Vercel" />
  </a>
  <a href="https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/system/health">
    <img src="https://img.shields.io/badge/SERVERLESS_API-200_OK-10B981?style=for-the-badge&logo=nextdotjs&logoColor=white" alt="Serverless API Status" />
  </a>
  <a href="./data/datasets/README.md">
    <img src="https://img.shields.io/badge/KAGGLE_DATASET-12.6M+_Rows-06B6D4?style=for-the-badge&logo=kaggle&logoColor=white" alt="Kaggle Dataset 12.6M+ Rows" />
  </a>
  <a href="./notebooks/ecommerce_spark_ml_pipeline.ipynb">
    <img src="https://img.shields.io/badge/APACHE_SPARK-MLlib_ALS_%26_KMeans-F59E0B?style=for-the-badge&logo=apachespark&logoColor=white" alt="Apache Spark MLlib" />
  </a>
</p>

<p align="center">
  <img src="./docs/animated-divider.svg" alt="" width="100%" />
</p>

# E-Commerce Based Purchase Prediction, Customer Segmentation & Recommendation System

> **Personalized Recommendations (ALS) · Behavioral Customer Segmentation (K-Means) · Purchase Prediction (Logistic Regression) · Real-Time Big Data Analytics**

An end-to-end Big Data & Machine Learning E-Commerce Platform built with **Apache Spark MLlib**, **Apache Kafka**, **Hadoop HDFS**, **FastAPI**, **PostgreSQL / SQLite**, and a **Next.js** interactive analytics dashboard — processing **10M+ real-world Kaggle e-commerce interactions** across **999,949 customers** and **49,999 products**.

**Team Members (SRM Institute of Science & Technology — 21CSC314P Big Data Essentials):**
- **Aryan Raj** (`RA2411028010101`)
- **Akshar Madan** (`RA2411028010070`)
- **Anurag Singh Chauhan** (`RA2411028010074`)
- **Faculty Guide:** Dr. K. Senthil Kumar, Assistant Professor, Department of Networking and Communications

<p align="center">
  <img src="./docs/animated-divider.svg" alt="" width="100%" />
</p>

## Live Website & Serverless API (Deployed on Vercel)

> **Live Production Website:** [https://ecommerce-bigdata-recommendation-sy.vercel.app](https://ecommerce-bigdata-recommendation-sy.vercel.app)  
> **Alternate Production Alias:** [https://ecommerce-bigdata-recommendation-system-aryanrajnova.vercel.app](https://ecommerce-bigdata-recommendation-system-aryanrajnova.vercel.app)

### Deployment Overview

| Property | Details |
| :--- | :--- |
| **Hosting Platform** | [Vercel](https://vercel.com) (Production — Hobby Plan) |
| **Framework & Runtime** | Next.js 14 (App Router) + Vercel Serverless Functions (Node.js) |
| **Vercel Project** | `ecommerce-bigdata-recommendation-system` |
| **Root Directory** | `frontend/` |
| **CI/CD Auto-Deploy** | Connected to GitHub (`aryanraj9168/E-commerce_bigdata_recommendation_system`, branch `main`) — every push automatically triggers a fresh production build & deployment |
| **Live Serverless APIs** | Built-in Next.js API Route Handlers ([`frontend/src/app/api/v1/[...path]/route.ts`](frontend/src/app/api/v1/%5B...path%5D/route.ts) & [`frontend/src/app/api/research/route.ts`](frontend/src/app/api/research/route.ts)) serving same-origin `/api/v1/*` and `/api/research` with `@vercel/functions` custom metrics |
| **Live Dataset Streaming** | Serves all 6 Kaggle summary CSVs from the bundle and streams paginated slices of the 6 large `.csv.gz` datasets (12.6M+ rows) on demand |

### Live Website Pages

| Page | Live URL | Description |
| :--- | :--- | :--- |
| **Landing / Home** | [/](https://ecommerce-bigdata-recommendation-sy.vercel.app/) | Platform overview, architecture highlights, and entry point |
| **Executive Dashboard** | [/dashboard](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard) | Executive KPIs, revenue trends, category mix, and top SKUs |
| **Sales & Orders Analytics** | [/dashboard/analytics](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/analytics) | Daily/monthly/hourly revenue, conversion funnel, CLV, payments, referrers & discount impact |
| **ALS Recommendations** | [/dashboard/recommendations](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/recommendations) | Interactive per-user Top-K personalized recommendations & ranking metrics |
| **Customer Segmentation** | [/dashboard/segments](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/segments) | K-Means behavioral clusters, cluster distribution, and segment profiles |
| **Product Catalog** | [/dashboard/products](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/products) | Searchable, filterable, sortable SKU catalog across all 5 categories |
| **Customer Directory** | [/dashboard/customers](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/customers) | Searchable customer directory with segment and RFM spend profiles |
| **Real-Time Event Stream** | [/dashboard/realtime](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/realtime) | Live Server-Sent Events (SSE) metrics stream, events/sec chart, and trending products |
| **ML Models & Evaluation** | [/dashboard/models](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/models) | ALS, K-Means, and High-Value Logistic Regression metrics & training specs |
| **Data Quality Audit** | [/dashboard/quality](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/quality) | Entity-level veracity scores, completeness, and Spark cleaning audit |
| **ETL Pipeline Monitor** | [/dashboard/pipeline](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/pipeline) | End-to-end HDFS → Spark → MLlib → Serving job flow and run history |
| **System Health** | [/dashboard/system](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/system) | Live service telemetry, latency checks, and runtime diagnostics |
| **Research Data Lab (Dashboard)** | [/dashboard/research](https://ecommerce-bigdata-recommendation-sy.vercel.app/dashboard/research) | Interactive Kaggle CSV explorer embedded inside the dashboard |
| **Research & Dataset Explorer** | [/research](https://ecommerce-bigdata-recommendation-sy.vercel.app/research) | Standalone Kaggle 12-table CSV dataset viewer & live slice streamer |
| **Architecture & Big Data 5Vs** | [/architecture](https://ecommerce-bigdata-recommendation-sy.vercel.app/architecture) | Full Big Data architecture walkthrough and 5Vs breakdown |
| **Sign In** | [/login](https://ecommerce-bigdata-recommendation-sy.vercel.app/login) | Dashboard authentication portal |

### Live Serverless API Endpoints

All API routes run live on the same origin under `https://ecommerce-bigdata-recommendation-sy.vercel.app`:

| Endpoint | Live Test Link | Description |
| :--- | :--- | :--- |
| `GET /api/v1/system/health` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/system/health) | Live Vercel serverless runtime & service health telemetry |
| `GET /api/v1/analytics/overview` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/analytics/overview) | Executive KPI summary (revenue, orders, AOV, users, products) |
| `GET /api/v1/analytics/revenue/daily?days=90` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/analytics/revenue/daily?days=90) | Daily revenue & order time-series trend |
| `GET /api/v1/analytics/categories` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/analytics/categories) | Category-level revenue, volume, and pricing analytics |
| `GET /api/v1/analytics/payments` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/analytics/payments) | Payment method revenue & transaction breakdown |
| `GET /api/v1/analytics/referrers` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/analytics/referrers) | Traffic referrer source attribution |
| `GET /api/v1/analytics/discount-impact` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/analytics/discount-impact) | Discount bracket impact on order volume & revenue |
| `GET /api/v1/recommendations/{user_id}?top_k=10` | [Open JSON (`U0000001`)](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/recommendations/U0000001?top_k=10) | Personalized Top-K ALS product recommendations for a user |
| `GET /api/v1/customers/segments` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/customers/segments) | K-Means customer segment summaries & centroids |
| `GET /api/v1/products?page=1&size=24` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/products?page=1&size=24) | Paginated, filterable product catalog |
| `GET /api/v1/streaming/status` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/streaming/status) | Real-time Kafka / streaming throughput snapshot |
| `GET /api/v1/streaming/sse/metrics` | [Open Stream](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/streaming/sse/metrics) | Live Server-Sent Events (SSE) metrics feed |
| `GET /api/v1/system/models` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/system/models) | Registered ML models & evaluation metrics |
| `GET /api/research?mode=summaries` | [Open JSON](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/research?mode=summaries) | All 6 Kaggle summary & ML evaluation CSV tables |
| `GET /api/research?mode=slice&file=...` | [Open JSON (ALS slice)](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/research?mode=slice&file=als_customer_recommendations.csv&page=1&pageSize=10) | Live paginated streaming reader for the 6 large `.csv.gz` Kaggle tables |

---

## Project Deliverables, Reports & Notebooks

| Deliverable | Link |
| :--- | :--- |
| **Live Deployed Website (Vercel)** | [https://ecommerce-bigdata-recommendation-sy.vercel.app](https://ecommerce-bigdata-recommendation-sy.vercel.app) |
| **Google Colab Implementation Notebook (Review 3)** | [Open in Google Colab](https://colab.research.google.com/drive/1gX5cSQppQZM78ZUSRoiJEtx-Dv7PPHjs?usp=sharing) |
| **PySpark MLlib Pipeline Notebook (GitHub)** | [notebooks/ecommerce_spark_ml_pipeline.ipynb](notebooks/ecommerce_spark_ml_pipeline.ipynb) |
| **Complete Project Report (48 pages, PDF)** | [report/Report_E-Commerce_Recommendation_System.pdf](report/Report_E-Commerce_Recommendation_System.pdf) |
| **IEEE Research Paper** | [report/IEEE_paper.pdf](report/IEEE_paper.pdf) |
| **Review 3 Presentation (Final)** | [report/PPT_Review3.pptx](report/PPT_Review3.pptx) |
| **Review 2 Presentation** | [report/PPT_Review2.pptx](report/PPT_Review2.pptx) |
| **Review 1 Presentation** | [report/PPT_Review1.pptx](report/PPT_Review1.pptx) |
| **System Architecture Diagram** | [docs/arch_diagram.png](docs/arch_diagram.png) |
| **Viva & Technical Reference Guide** | [docs/viva.md](docs/viva.md) |
| **Complete CSV Dataset Catalog (All 12 Tables)** | [data/datasets/README.md](data/datasets/README.md) |

---

## Dataset Details & All 12 CSV File Links

This project is powered by a **real-world Kaggle E-Commerce dataset** spanning **Calendar Year 2023** across **12 CSV tables (12.6M+ total records, ~750 MB raw)**:
- **Customers:** `999,949` verified customers across 4 regional divisions (`Dhaka`, `Chittagong`, `Sylhet`, `Rajshahi`)
- **Products:** `49,999` unique SKUs across 5 categories (`Clothing`, `Home`, `Toys`, `Electronics`, `Books`)
- **Transactions & Demand:** `~10.0M` orders · `25,002,399` units sold · `$6.30B` gross recorded revenue · `9,471,164` product-date demand observations
- **Companion Session-Conversion Benchmark:** [UCI Online Shoppers Purchasing Intention Dataset](https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset) (`12,330` raw / `12,205` deduplicated sessions, used in [notebooks/ecommerce_spark_ml_pipeline.ipynb](notebooks/ecommerce_spark_ml_pipeline.ipynb))

Every single CSV file used in this project is included directly in [data/datasets/](data/datasets/) *(the 6 summary/evaluation CSVs are raw `.csv`, and the 6 large transactional/ML CSVs are standard `.csv.gz` archives read natively by Pandas & PySpark with zero manual extraction)*:

| # | Original CSV File | Rows | Raw Size | Direct GitHub Link | Description |
| :-: | :--- | ---: | ---: | :--- | :--- |
| 1 | `als_evaluation_improved.csv` | 1 | 192 B | [data/datasets/als_evaluation_improved.csv](data/datasets/als_evaluation_improved.csv) | Implicit ALS ranking metrics (`Precision@10`, `Recall@10`, `Hit_Rate@10`, `NDCG@10`) |
| 2 | `category_analytics.csv` | 5 | 459 B | [data/datasets/category_analytics.csv](data/datasets/category_analytics.csv) | Category-level sales, units sold, average price, and recorded revenue |
| 3 | `customer_segment_report.csv` | 4 | 334 B | [data/datasets/customer_segment_report.csv](data/datasets/customer_segment_report.csv) | K-Means customer segment profiles (`avg_spending`, `avg_order_value`, `avg_recency`) |
| 4 | `high_value_customer_evaluation.csv` | 1 | 254 B | [data/datasets/high_value_customer_evaluation.csv](data/datasets/high_value_customer_evaluation.csv) | Spend-tier Logistic Regression evaluation (`97.93%` Accuracy, `95.99%` F1, `99.75%` ROC-AUC, threshold `$7,869`) |
| 5 | `kmeans_evaluation.csv` | 1 | 107 B | [data/datasets/kmeans_evaluation.csv](data/datasets/kmeans_evaluation.csv) | K-Means Silhouette score & training cost metrics |
| 6 | `regional_analytics.csv` | 4 | 390 B | [data/datasets/regional_analytics.csv](data/datasets/regional_analytics.csv) | Regional revenue, transactions, and customer counts across 4 regions |
| 7 | `als_customer_recommendations.csv` | 500,000 | 16.50 MB | [data/datasets/als_customer_recommendations.csv.gz](data/datasets/als_customer_recommendations.csv.gz) *(6.79 MB)* | Top-K personalized product recommendations & scores per user |
| 8 | `product_performance.csv` | 249,995 | 16.99 MB | [data/datasets/product_performance.csv.gz](data/datasets/product_performance.csv.gz) *(4.48 MB)* | SKU-level catalog performance, units sold, revenue, and active sale dates |
| 9 | `customer_analytics.csv` | 999,949 | 70.20 MB | [data/datasets/customer_analytics.csv.gz](data/datasets/customer_analytics.csv.gz) *(18.71 MB)* | Full 1M customer behavioral profiles (spend, frequency, AOV, category diversity) |
| 10 | `high_value_customer_predictions.csv` | 999,949 | 95.18 MB | [data/datasets/high_value_customer_predictions.csv.gz](data/datasets/high_value_customer_predictions.csv.gz) *(28.70 MB)* | High-value classification features, ground-truth labels, probabilities & segment predictions |
| 11 | `customer_cluster_assignments.csv` | 375,606 | 151.97 MB | [data/datasets/customer_cluster_assignments.csv.gz](data/datasets/customer_cluster_assignments.csv.gz) *(27.94 MB)* | Raw/standardized feature vectors and K-Means cluster assignments |
| 12 | `daily_product_demand.csv` | 9,471,164 | 398.66 MB | [H1 Jan–Jun 2023](data/datasets/daily_product_demand_2023_H1.csv.gz) *(46.49 MB · 4,695,439 rows)* · [H2 Jul–Dec 2023](data/datasets/daily_product_demand_2023_H2.csv.gz) *(47.51 MB · 4,775,725 rows)* | Daily SKU-level demand, order volume, and revenue time series for all of 2023 |

See [data/datasets/README.md](data/datasets/README.md) for complete column schemas and ready-to-run Pandas & PySpark loading snippets.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Problem Statement](#2-problem-statement)
3. [Objectives](#3-objectives)
4. [Big Data 5Vs](#4-big-data-5vs)
5. [Architecture](#5-architecture)
6. [Technology Stack](#6-technology-stack)
7. [Data Model](#7-data-model)
8. [HDFS Architecture](#8-hdfs-architecture)
9. [Spark Architecture](#9-spark-architecture)
10. [Kafka Streaming Architecture](#10-kafka-streaming-architecture)
11. [Recommendation Algorithm](#11-recommendation-algorithm-als)
12. [K-Means Segmentation](#12-k-means-customer-segmentation)
13. [Sales Analytics](#13-sales-analytics)
14. [API Documentation](#14-api-documentation)
15. [Frontend](#15-frontend)
16. [Installation & Deployment](#16-installation--deployment)
17. [Running the Pipeline](#17-running-the-pipeline)
18. [Testing](#18-testing)
19. [Performance Benchmarks](#19-performance-benchmarks)
20. [Limitations & Future Work](#20-limitations--future-work)

---

## 1. Project Overview

This platform ingests millions of e-commerce events (clicks, views, purchases, searches, cart actions, reviews), processes them through Apache Spark on Hadoop HDFS, trains machine learning models using Spark MLlib, and streams real-time activity through Apache Kafka — all surfaced through a premium dashboard.

**This is not a demo.** Every metric on the dashboard is computed by an actual Spark MLlib / analytics pipeline from real-world Kaggle e-commerce data stored in HDFS and served through FastAPI and SQLite/PostgreSQL.

---

## 2. Problem Statement

E-commerce platforms generate billions of events daily. The challenge is to:

- Process high-volume event data efficiently (>10M events)
- Deliver personalized product recommendations to each user in milliseconds
- Segment customers into meaningful groups for targeted marketing
- Provide business intelligence in near-real-time

Traditional relational databases cannot handle this scale. This project demonstrates that Big Data technologies (Hadoop, Spark, Kafka) solve these problems correctly.

---

## 3. Objectives

| # | Objective | Technology |
|---|-----------|------------|
| 1 | Store and manage large-scale e-commerce data | Hadoop HDFS |
| 2 | Process and clean raw event data at scale | Apache Spark (Core + SQL) |
| 3 | Generate personalized product recommendations | Spark MLlib ALS |
| 4 | Segment customers into behavioural groups | Spark MLlib K-Means |
| 5 | Compute business analytics (KPIs, trends, CLV) | Spark SQL |
| 6 | Process live event streams in near-real-time | Kafka + Spark Structured Streaming |
| 7 | Serve results via RESTful API with caching | FastAPI + Redis |
| 8 | Visualize everything in a commercial-grade dashboard | Next.js + Recharts |

---

## 4. Big Data 5Vs

| V | Demonstration |
|---|---------------|
| **Volume** | Real-world Kaggle e-commerce dataset: 10M+ orders/interactions, 999,949 customers, 49,999 SKUs across 12 tables (~800 MB raw CSVs), stored as partitioned Parquet on HDFS. |
| **Velocity** | Apache Kafka ingests 100+ events/second. Spark Structured Streaming processes in 5-second micro-batches. |
| **Variety** | 8 event types (view, click, search, cart, purchase, review…), structured CSV/JSON, semi-structured Kafka messages, Parquet on HDFS. |
| **Veracity** | Automated Spark cleaning pipeline (`cleaning_job.py`) handles window deduplication, null imputation, FK integrity checks, ISO timestamp normalization, and IQR price outlier capping to reach 100% validated quality. |
| **Value** | ALS recommendations, K-Means segments, revenue analytics, CLV tiers, trending products, purchase funnel — all derived from the raw data. |

---

## 5. Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                    E-COMMERCE EVENT SOURCES                     │
│   clicks · views · searches · carts · purchases · reviews      │
└───────────────────────────┬────────────────────────────────────┘
                            │
            ┌───────────────┴───────────────┐
            │                               │
   ┌────────▼────────┐             ┌────────▼────────┐
   │  BATCH CSV/JSON │             │  KAFKA PRODUCER  │
   │   Kaggle CSVs   │             │  (Live Events)  │
   └────────┬────────┘             └────────┬────────┘
            │                               │
   ┌────────▼────────┐             ┌────────▼────────┐
   │   HADOOP HDFS   │             │  KAFKA TOPICS   │
   │  /ecommerce/raw │             │ ecommerce-events│
   └────────┬────────┘             └────────┬────────┘
            │                               │
            └───────────────┬───────────────┘
                            │
                   ┌────────▼────────┐
                   │  APACHE SPARK   │
                   │                 │
                   │  ingestion_job  │── HDFS raw/
                   │  cleaning_job   │── HDFS cleaned/
                   │  feature_eng.   │── HDFS curated/
                   │  analytics_job  │── PostgreSQL
                   │  ALS rec_job    │── PostgreSQL
                   │  KMeans seg_job │── PostgreSQL
                   │  streaming_job  │── Redis pub/sub
                   └────────┬────────┘
                            │
              ┌─────────────┼─────────────┐
              │             │             │
      ┌───────▼──────┐ ┌────▼────┐ ┌─────▼──────┐
      │  PostgreSQL  │ │  Redis  │ │    HDFS    │
      │ (Serving DB) │ │ (Cache) │ │ (Data Lake)│
      └───────┬──────┘ └────┬────┘ └────────────┘
              │             │
              └──────┬──────┘
                     │
            ┌────────▼────────┐
            │   FastAPI       │
            │  REST + SSE +   │
            │  WebSocket      │
            └────────┬────────┘
                     │
            ┌────────▼────────┐
            │   Next.js       │
            │  Dashboard UI   │
            └─────────────────┘
```

---

## 6. Technology Stack

### Big Data
| Component | Version | Role |
|-----------|---------|------|
| Apache Hadoop HDFS | 3.3.6 | Distributed data lake, fault-tolerant storage |
| Apache Spark | 3.5.0 | Batch processing, SQL, MLlib, Streaming |
| PySpark | 3.5.0 | Python API for Spark |
| Apache Kafka | 7.5.0 (Confluent) | Event streaming, producer/consumer |
| Spark Structured Streaming | 3.5.0 | Real-time stream processing |

### Machine Learning
| Algorithm | Library | Purpose |
|-----------|---------|---------|
| ALS (Alternating Least Squares) | Spark MLlib | Collaborative filtering recommendations |
| K-Means | Spark MLlib | Customer segmentation |
| StandardScaler | Spark MLlib | Feature normalization |
| StringIndexer | Spark MLlib | Categorical encoding |

### Backend
| Component | Version | Role |
|-----------|---------|------|
| Python | 3.11 | Primary language |
| FastAPI | 0.109 | REST API + WebSocket + SSE |
| SQLAlchemy | 2.0 | Async ORM |
| PostgreSQL | 16 | Application serving layer |
| Redis | 7.2 | Cache + pub/sub for real-time |
| Alembic | 1.13 | Database migrations |

### Frontend
| Component | Version | Role |
|-----------|---------|------|
| Next.js | 14.1 | React framework |
| TypeScript | 5.3 | Type safety |
| Tailwind CSS | 3.4 | Utility-first styling |
| TanStack Query | 5.17 | Server state management |
| Recharts | 2.10 | Interactive charts |
| Framer Motion | 10.18 | Animations |
| Zustand | 4.4 | Client state (auth) |

### DevOps
| Component | Role |
|-----------|------|
| Docker | Containerization |
| Docker Compose | Multi-service orchestration |
| Prometheus | Metrics collection |
| Grafana | Metrics visualization |

---

## 7. Data Model

### Event Types & Interaction Weights

| Event Type | Weight | Description |
|------------|--------|-------------|
| view | 1.0 | User viewed a product page |
| click | 2.0 | User clicked on a product |
| search | 1.5 | User searched for a term |
| wishlist | 3.0 | User added to wishlist |
| cart_add | 4.0 | User added to cart |
| cart_remove | 1.0 | User removed from cart |
| purchase | 5.0 | User completed a purchase |
| review | 4.5 | User left a review |

### Dataset Scale

| Scale | Users | Products | Events | Transactions | Reviews |
|-------|-------|----------|--------|-------------|---------|
| Small | 10K | 5K | 100K | ~4K | ~600 |
| Medium | 100K | 50K | 1M | ~40K | ~6K |
| Large | 500K | 100K | 10M | ~400K | ~60K |

---

## 8. HDFS Architecture

```
/ecommerce/
├── raw/                          ← Ingested from Kaggle CSV dataset (Parquet)
│   ├── users/
│   ├── products/
│   ├── transactions/
│   │   ├── year=2024/month=01/
│   │   └── year=2024/month=12/
│   ├── events/
│   │   ├── year=2024/month=01/event_type=view/
│   │   ├── year=2024/month=01/event_type=purchase/
│   │   └── ...
│   └── reviews/
├── cleaned/                      ← After Spark cleaning job
│   ├── users/
│   ├── products/
│   ├── transactions/
│   ├── events/
│   └── reviews/
├── curated/                      ← Feature-engineered outputs
│   ├── interaction_matrix/
│   ├── customer_features/
│   ├── product_analytics/
│   ├── recommendations/
│   ├── customer_segments/
│   └── sales_analytics/
├── models/
│   ├── als/                      ← Trained ALS model
│   └── kmeans/                   ← Trained K-Means model
├── checkpoints/
│   └── streaming/                ← Spark Streaming checkpoints
└── quality_reports/              ← Data quality JSON reports
```

**Partitioning rationale:**
- Events partitioned by `year/month/event_type` → enables partition pruning when querying specific event types in time ranges
- Transactions partitioned by `year/month` → efficient monthly revenue aggregations
- 128 MB HDFS block size for balanced parallelism

---

## 9. Spark Architecture

### Spark Jobs (Batch Pipeline)

| Job | Input | Output | Key Operations |
|-----|-------|--------|----------------|
| `ingestion_job.py` | Raw Kaggle CSVs | HDFS raw/ | Schema enforcement, Parquet write |
| `cleaning_job.py` | HDFS raw/ | HDFS cleaned/ | Dedup, null fill, FK validation, outlier capping |
| `feature_engineering_job.py` | HDFS cleaned/ | HDFS curated/ | Interaction matrix, StandardScaler, StringIndexer |
| `sales_analytics_job.py` | HDFS cleaned/ | PostgreSQL | Spark SQL window functions, aggregations |
| `recommendation_job.py` | HDFS curated/ | PostgreSQL | ALS training, top-K generation |
| `evaluation_job.py` | HDFS curated/ | PostgreSQL | Precision@K, Recall@K, MAP, NDCG |
| `segmentation_job.py` | HDFS curated/ | PostgreSQL | K-Means, silhouette, label derivation |
| `streaming_job.py` | Kafka | Redis + PostgreSQL | Structured Streaming, sliding windows |

### Performance Tuning Applied
- `spark.sql.adaptive.enabled=true` — AQE for automatic shuffle optimization
- Broadcast joins for small tables (products, user index)
- Parquet with Snappy compression for space-efficient HDFS storage
- Partition pruning via Hive-style path partitioning
- `.cache()` for DataFrames used multiple times in ALS training
- Avoided `collect()` on large DataFrames

---

## 10. Kafka Streaming Architecture

```
Kafka Producer
  └─► ecommerce-events  (3 partitions, 24h retention)
  └─► purchase-events   (3 partitions, 7d retention)
  └─► click-events      (3 partitions, 1h retention)
  └─► search-events     (3 partitions, 1h retention)

Spark Structured Streaming
  └─► Active users (5-min window, 1-min slide)  → Redis
  └─► Events/sec (10-sec tumbling window)        → Redis
  └─► Revenue/min (1-min tumbling window)        → Redis
  └─► Trending products (10-min sliding window)  → Redis
  └─► Trending categories (10-min window)        → Redis
  └─► Recent purchases (append mode)             → PostgreSQL + Redis
  └─► Event feed (sorted set, last 500)           → Redis pub/sub

FastAPI SSE/WebSocket
  └─► /api/v1/streaming/sse/metrics  → Dashboard metrics panel
  └─► /api/v1/streaming/sse/events   → Live event feed
  └─► /api/v1/streaming/ws           → WebSocket (bi-directional)
```

---

## 11. Recommendation Algorithm (ALS)

**Alternating Least Squares** is a matrix factorization technique for collaborative filtering.

### Interaction Matrix Construction
For each `(user_id, product_id)` pair, a composite score is computed:
```
composite_score = Σ(event_count × event_weight) + (explicit_rating - 3) × 2
```
where `event_weight` reflects purchase intent (purchase=5.0, cart=4.0, view=1.0).

### ALS Configuration
| Parameter | Default | Description |
|-----------|---------|-------------|
| rank | 50 | Number of latent factors |
| maxIter | 20 | Training iterations |
| regParam | 0.1 | L2 regularization |
| alpha | 40.0 | Confidence scaling (implicit feedback) |
| implicitPrefs | true | Use implicit feedback |

### Evaluation Metrics
| Metric | Formula | Interpretation |
|--------|---------|---------------|
| RMSE | √(Σ(r-r̂)²/n) | Prediction error on explicit scores |
| Precision@K | hits@K / K | Fraction of top-K that are relevant |
| Recall@K | hits@K / relevant | Fraction of relevant items in top-K |
| MAP@K | mean(AP@K) | Average precision across users |
| NDCG@K | DCG@K / IDCG@K | Ranking quality, position-sensitive |

### Cold Start Strategy
| Scenario | Strategy |
|----------|----------|
| New user (0 interactions) | Popularity-based (most purchased products) |
| Limited history (<5 events) | Category affinity + popularity hybrid |
| New product (0 purchases) | Content metadata + category popularity |

---

## 12. K-Means Customer Segmentation

### Feature Vector (10 dimensions)
| Feature | Description | RFM mapping |
|---------|-------------|------------|
| total_spend | Sum of all completed purchases | Monetary |
| purchase_frequency | Count of completed orders | Frequency |
| avg_order_value | Mean order value | Monetary |
| recency_days | Days since last purchase | Recency |
| category_diversity | Distinct categories purchased | Variety |
| num_sessions | Distinct browsing sessions | Engagement |
| num_views | Product page views | Browse depth |
| num_carts | Cart additions | Purchase intent |
| avg_rating_given | Mean rating given in reviews | Quality sensitivity |
| return_rate | Refund rate | Satisfaction |

All features are **standardized** using `StandardScaler` (zero mean, unit variance) before clustering — this prevents high-magnitude features (spend) from dominating.

### Evaluation
- **Silhouette Score**: Measures cluster cohesion and separation. Range [-1, 1]; higher = better.
- **WSSSE** (Within-Cluster Sum of Squared Errors): Used in elbow method to select K.
- **Elbow method**: K tested from 2 to 8; optimal K where WSSSE drop rate plateaus.

### Label Derivation
Segment labels are **derived from actual cluster statistics**, not hardcoded:
1. Collect per-cluster statistics (mean of each feature)
2. Rank clusters by spend, frequency, and recency
3. Assign label from pool based on composite rank

---

## 13. Sales Analytics

All analytics are computed by `sales_analytics_job.py` using **Spark SQL** and stored in PostgreSQL for sub-millisecond API response via Redis cache.

| Analytics | Spark Operation | PostgreSQL Table |
|-----------|----------------|-----------------|
| Overview KPIs | Aggregation + subqueries | analytics_kpis |
| Daily Revenue | Window functions (rolling avg) | analytics_daily_revenue |
| Monthly Revenue | Window + LAG for MoM growth | analytics_monthly_revenue |
| Hourly Pattern | GROUP BY hour | analytics_hourly_revenue |
| Day-of-week | GROUP BY dayofweek | analytics_dow_revenue |
| Category Breakdown | GROUP BY + revenue share | analytics_categories |
| Top Products | Sorted aggregation + broadcast join | analytics_top_products |
| Product Trends | Window: last 30d vs prev 30d | analytics_product_trends |
| Device Analytics | GROUP BY device | analytics_devices |
| Regional Analytics | GROUP BY region | analytics_regions |
| Purchase Funnel | COUNT WHEN per event_type | analytics_funnel |
| CLV Tiers | BG/NBD-inspired approximation | analytics_clv_tiers |
| Review Analytics | JOIN + sentiment grouping | analytics_reviews |

---

## 14. API Documentation

Base URL: `http://localhost:8000/api/v1`

Interactive docs: `http://localhost:8000/docs`

### Authentication
```
POST /auth/register    Create account
POST /auth/login       Get access + refresh tokens
POST /auth/refresh     Rotate tokens
```

### Recommendations
```
GET /recommendations/{user_id}?top_k=10    ALS recommendations (with cold start)
GET /recommendations/{user_id}/similar     Segment-based collaborative recs
```

### Analytics
```
GET /analytics/overview                    KPI dashboard
GET /analytics/revenue/daily?days=90       Daily revenue trend
GET /analytics/revenue/monthly             Monthly + MoM growth
GET /analytics/revenue/hourly              Hourly pattern
GET /analytics/categories                  Category breakdown
GET /analytics/products/top?limit=20       Top products by revenue
GET /analytics/products/trending           Trending products (batch)
GET /analytics/funnel                      Purchase funnel
GET /analytics/devices                     Device split
GET /analytics/regions                     Regional analytics
GET /analytics/clv                         CLV tier distribution
GET /analytics/quality                     Data quality report
```

### Segments
```
GET /customers/segments                    Segment summaries
GET /customers/segments/distribution       Pie chart data
GET /customers/segments/customers?cluster=0  Users per cluster
```

### Streaming
```
GET  /streaming/status                     Real-time metrics snapshot
GET  /streaming/trending?limit=20          Trending products (live)
GET  /streaming/recent-purchases           Latest purchase events
GET  /streaming/event-feed                 Live event feed
GET  /streaming/sse/metrics                SSE — push metrics every 3s
GET  /streaming/sse/events                 SSE — push new events
WS   /streaming/ws                         WebSocket
```

### System
```
GET /system/health                         Full health check
GET /system/health/simple                  Docker health probe
GET /system/pipeline-status                Pipeline job history
GET /system/models                         ML model registry
```

---

## 15. Frontend

**Live Production URL:** [https://ecommerce-bigdata-recommendation-sy.vercel.app](https://ecommerce-bigdata-recommendation-sy.vercel.app)

| Page | Route | Description |
|------|-------|-------------|
| Home / Overview | `/` | Landing page with system highlights & quick links |
| Executive Dashboard | `/dashboard` | KPI cards + revenue chart + top products |
| Recommendations | `/dashboard/recommendations` | User search + ALS card grid + model metrics |
| Customers | `/dashboard/customers` | User list with segment filter |
| Segments | `/dashboard/segments` | K-Means cards + scatter plot + distribution |
| Products | `/dashboard/products` | Searchable product catalog |
| Sales Analytics | `/dashboard/analytics` | Revenue trends + funnel + CLV + payments + referrers |
| Real-Time Stream | `/dashboard/realtime` | Live SSE feed + EPS chart + trending |
| Data Quality | `/dashboard/quality` | Quality scores per entity + bar chart |
| ML Models | `/dashboard/models` | ALS + K-Means + Logistic Regression metrics |
| Pipeline | `/dashboard/pipeline` | Job flow diagram + run history |
| System Health | `/dashboard/system` | Service health + tech stack |
| Research Data Lab | `/dashboard/research` · `/research` | Interactive 12-table Kaggle CSV & `.csv.gz` explorer |
| Architecture & 5Vs | `/architecture` | Big Data pipeline architecture & 5Vs walkthrough |
| Login | `/login` | Dashboard sign-in page |

---

## 16. Installation & Deployment

### Live Cloud Deployment (Vercel)
The Next.js frontend and serverless API routes (`/api/v1/*` and `/api/research`) are deployed live on Vercel with automatic GitHub CI/CD from the `main` branch:
- **Production URL:** [https://ecommerce-bigdata-recommendation-sy.vercel.app](https://ecommerce-bigdata-recommendation-sy.vercel.app)
- **Alternate Alias:** [https://ecommerce-bigdata-recommendation-system-aryanrajnova.vercel.app](https://ecommerce-bigdata-recommendation-system-aryanrajnova.vercel.app)
- **Root Directory:** `frontend`
- **API Mode:** Same-origin Vercel Serverless Functions by default (`NEXT_PUBLIC_API_URL=""`), or set `NEXT_PUBLIC_API_URL` to point to a self-hosted FastAPI backend.

### Local Full-Stack Prerequisites (Docker)
- Docker 24+ and Docker Compose v2
- 16 GB RAM recommended (Spark + Hadoop + Kafka)
- 20 GB free disk space

### Quick Start (Local)
```bash
git clone https://github.com/aryanraj9168/E-commerce_bigdata_recommendation_system.git
cd E-commerce_bigdata_recommendation_system

# Copy environment configuration
cp .env.example .env

# Start all infrastructure services
make start

# Wait for services to become healthy (~2 minutes)
make status
```

### Access Points
| Service | URL |
|---------|-----|
| **Live Production Website (Vercel)** | [https://ecommerce-bigdata-recommendation-sy.vercel.app](https://ecommerce-bigdata-recommendation-sy.vercel.app) |
| **Live Serverless API Health** | [https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/system/health](https://ecommerce-bigdata-recommendation-sy.vercel.app/api/v1/system/health) |
| Local Frontend Dashboard | http://localhost:3000 |
| Local Backend API | http://localhost:8000 |
| Local API Docs (Swagger) | http://localhost:8000/docs |
| Spark Master UI | http://localhost:8080 |
| HDFS NameNode UI | http://localhost:9870 |
| Kafka | localhost:9094 (external) |

### Default Credentials
| Role | Email | Password |
|------|-------|----------|
| Admin | admin@bigdata.local | Admin@BigData2024 |
| Analyst | analyst@bigdata.local | Admin@BigData2024 |

---

## 17. Running the Pipeline

### Full Pipeline (recommended)
```bash
# Generate 1M events and run complete pipeline
make pipeline-full
```

### Step by Step
```bash
# 1. Place Kaggle e-commerce CSV files in data/raw/ (or csv files/) and verify schemas
make generate-data

# 2. Initialize HDFS directory structure
make hdfs-init

# 3. Ingest CSV data into HDFS (Parquet)
make ingest

# 4. Run data cleaning (quality report produced)
make clean-data

# 5. Feature engineering (interaction matrix + customer features)
make feature-engineering

# 6. Sales analytics (14 analytics tables → PostgreSQL)
make analytics

# 7. Train ALS recommendation model
make train-recommender

# 8. Evaluate ALS (Precision@K, Recall@K, MAP, NDCG)
make evaluate-recommender

# 9. Train K-Means segmentation
make train-segmentation

# 10. Start Kafka + Streaming (real-time mode)
make kafka-topics
make streaming-start
```

### Scale Options
```bash
make generate-data-small    # 100K events
make generate-data-medium   # 1M events (default)
make generate-data-large    # 10M events
```

---

## 18. Testing

```bash
# Run all tests
make test

# Unit tests only
make test-unit

# Integration tests (requires live DB)
make test-integration

# Data quality tests
make test-data

# ML logic tests
make test-ml

# With coverage report
docker compose run --rm backend pytest tests/ --cov=app --cov-report=html
```

---

## 19. Performance Benchmarks

Run benchmarks:
```bash
make benchmark-medium    # 1M events
make benchmark-large     # 10M events
```

### Expected Throughput (4-core / 16 GB machine)

| Scale | Data Generation | HDFS Ingestion | Spark Cleaning | ALS Training |
|-------|----------------|----------------|----------------|-------------|
| 100K events | ~5s | ~15s | ~25s | ~90s |
| 1M events | ~45s | ~90s | ~150s | ~300s |
| 10M events | ~8m | ~15m | ~25m | ~45m |

*Actual times depend on hardware. Run `make benchmark-medium` to measure on your system.*

---

## 20. Limitations & Future Work

### Current Limitations
- Single HDFS DataNode (development setup) — production would use 3+ nodes with replication factor 3
- ALS uses implicit feedback; explicit rating-only ALS would require a different interaction matrix
- Cold-start handled via popularity; more sophisticated content-based filtering would improve new-user recommendations
- Streaming job processes Kafka in micro-batches (5s), not true sub-second streaming

### Future Improvements
| Area | Improvement |
|------|-------------|
| ML | Deep learning recommendation (DLRM, two-tower model) |
| ML | Real-time model retraining with Spark Streaming |
| Infrastructure | Kubernetes deployment with Helm charts |
| Infrastructure | Multi-node HDFS cluster with replication=3 |
| Analytics | A/B testing framework for recommendation algorithms |
| Streaming | Apache Flink for true event-time streaming |
| Data | Delta Lake for ACID transactions on HDFS |
| Security | OAuth2/OIDC integration |

---

*Built with Apache Spark, Hadoop HDFS, Apache Kafka, FastAPI, and Next.js*
