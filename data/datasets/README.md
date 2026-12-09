# E-Commerce Big Data Datasets & CSV Catalog

This directory contains **all 12 real-world Kaggle e-commerce CSV datasets** used across our Apache Spark MLlib pipeline, model benchmarks, FastAPI serving layer, and Power BI / Next.js analytics dashboards.

- **Total Records:** **12.6M+** rows across 12 CSV tables (~750 MB uncompressed)
- **Verified Customers:** **999,949** unique customers
- **Product Catalog:** **49,999** unique SKUs across 5 categories (`Clothing`, `Home`, `Toys`, `Electronics`, `Books`)
- **Time Horizon:** Calendar Year **2023** (`2023-01-01` to `2023-12-31`)
- **Geographic Coverage:** 4 regional divisions (`Dhaka`, `Chittagong`, `Sylhet`, `Rajshahi`)
- **Annual Demand & Revenue:** **25,002,399** units sold (~10.0M orders) | **$6.30 Billion** gross recorded revenue

> **Packaging Note:** The 6 summary/evaluation CSVs are stored uncompressed (viewable directly in GitHub's table viewer). The 6 large transactional/ML CSVs are stored as standard `.csv.gz` archives (with `daily_product_demand.csv` cleanly split into 2023 H1 and H2) so every file stays under GitHub's 50 MB recommendation while preserving **100% of all rows**. Both **Pandas** and **PySpark** read `.csv.gz` natively without manual extraction.

---

## Complete CSV File Directory & Direct Links

| # | Dataset File | Rows | Raw Size | Repo File & Link | Primary Columns / Purpose |
| :-: | :--- | ---: | ---: | :--- | :--- |
| 1 | `als_evaluation_improved.csv` | 1 | 192 B | [als_evaluation_improved.csv](als_evaluation_improved.csv) | `Algorithm, Factors, Iterations, Precision@10, Recall@10, Hit_Rate@10, NDCG@10, Evaluated_Customers` — Implicit ALS recommendation evaluation metrics |
| 2 | `category_analytics.csv` | 5 | 459 B | [category_analytics.csv](category_analytics.csv) | `category, transaction_count, total_units_sold, recorded_revenue, average_price, unique_products, unique_customers` — Revenue & unit metrics across 5 categories |
| 3 | `customer_segment_report.csv` | 4 | 334 B | [customer_segment_report.csv](customer_segment_report.csv) | `cluster, customer_count, avg_transactions, avg_spending, avg_order_value, avg_unique_products, avg_categories, avg_active_days, avg_recency` — K-Means segment summary |
| 4 | `high_value_customer_evaluation.csv` | 1 | 254 B | [high_value_customer_evaluation.csv](high_value_customer_evaluation.csv) | `Model, Task, Accuracy, Precision, Recall, F1_Score, ROC_AUC, PR_AUC, Spending_Threshold` — Logistic Regression spend-tier evaluation (`97.93%` Acc, `95.99%` F1, threshold `$7,869`) |
| 5 | `kmeans_evaluation.csv` | 1 | 107 B | [kmeans_evaluation.csv](kmeans_evaluation.csv) | `Algorithm, Number_of_Clusters, Silhouette_Score, Training_Cost` — K-Means clustering validity metrics |
| 6 | `regional_analytics.csv` | 4 | 390 B | [regional_analytics.csv](regional_analytics.csv) | `region, transaction_count, total_units_sold, recorded_revenue, average_price, unique_customers, unique_products` — Regional performance across Dhaka, Chittagong, Sylhet, Rajshahi |
| 7 | `als_customer_recommendations.csv` | 500,000 | 16.50 MB | [als_customer_recommendations.csv.gz](als_customer_recommendations.csv.gz) | `user_id, product_id, recommendation_rank, recommendation_score` — Top-K personalized product recommendations |
| 8 | `product_performance.csv` | 249,995 | 16.99 MB | [product_performance.csv.gz](product_performance.csv.gz) | `product_id, category, transaction_count, total_units_sold, recorded_revenue, average_price, unique_customers, first_sale_date, last_sale_date` — Product catalog performance |
| 9 | `customer_analytics.csv` | 999,949 | 70.20 MB | [customer_analytics.csv.gz](customer_analytics.csv.gz) | `user_id, transaction_count, unique_products_purchased, categories_purchased, total_units_purchased, total_spending, average_transaction_value, average_quantity, first_purchase_date, last_purchase_date` — Full customer behavioral profiles |
| 10 | `high_value_customer_predictions.csv` | 999,949 | 95.18 MB | [high_value_customer_predictions.csv.gz](high_value_customer_predictions.csv.gz) | `user_id, label, total_spending, transaction_count, total_units_purchased, average_transaction_value, average_quantity, unique_products, unique_categories, active_days, days_since_last_purchase, prediction, high_value_probability, predicted_segment` — High-value tier labels & classifier predictions |
| 11 | `customer_cluster_assignments.csv` | 375,606 | 151.97 MB | [customer_cluster_assignments.csv.gz](customer_cluster_assignments.csv.gz) | `user_id, ..., raw_features, scaled_features, cluster` — Customer feature vectors and assigned K-Means clusters |
| 12 | `daily_product_demand.csv` *(2023 H1 + H2)* | 9,471,164 | 398.66 MB | [daily_product_demand_2023_H1.csv.gz](daily_product_demand_2023_H1.csv.gz) *(Jan–Jun, 4,695,439 rows)* · [daily_product_demand_2023_H2.csv.gz](daily_product_demand_2023_H2.csv.gz) *(Jul–Dec, 4,775,725 rows)* | `transaction_date, product_id, category, transaction_count, units_sold, recorded_revenue, average_price, unique_customers` — Daily SKU-level demand time series |

---

## Companion Benchmark Dataset & Notebooks

- **Google Colab Full Implementation Notebook (Review 3):** [Open in Google Colab](https://colab.research.google.com/drive/1gX5cSQppQZM78ZUSRoiJEtx-Dv7PPHjs?usp=sharing)
- **PySpark MLlib Pipeline Notebook (GitHub-rendered):** [notebooks/ecommerce_spark_ml_pipeline.ipynb](../../notebooks/ecommerce_spark_ml_pipeline.ipynb)
- **Session Purchase Intention Benchmark Dataset:** [UCI Online Shoppers Purchasing Intention Dataset (12,330 sessions / 12,205 deduplicated)](https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset) *(used in `notebooks/ecommerce_spark_ml_pipeline.ipynb` for session-level conversion modeling)*

---

## Quick Loading Examples

### Pandas (reads `.csv.gz` natively)
```python
import pandas as pd

customers = pd.read_csv("data/datasets/customer_analytics.csv.gz")
predictions = pd.read_csv("data/datasets/high_value_customer_predictions.csv.gz")
demand = pd.concat([
    pd.read_csv("data/datasets/daily_product_demand_2023_H1.csv.gz"),
    pd.read_csv("data/datasets/daily_product_demand_2023_H2.csv.gz"),
], ignore_index=True)
```

### Apache Spark / PySpark (reads wildcards + `.csv.gz` natively)
```python
from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("ECommerceDatasets").getOrCreate()
demand_df = spark.read.option("header", True).option("inferSchema", True).csv(
    "data/datasets/daily_product_demand_2023_*.csv.gz"
)
print("Total daily product demand rows:", demand_df.count())  # 9,471,164
```
