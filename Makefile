# =============================================================================
# E-COMMERCE BIG DATA RECOMMENDATION SYSTEM - Makefile
# =============================================================================

.PHONY: help start stop restart build logs clean \
        generate-data hdfs-init ingest clean-data \
        feature-engineering train-recommender train-segmentation \
        analytics streaming test lint format \
        pipeline benchmark docs

SHELL := /bin/bash
DOCKER_COMPOSE := docker compose
BACKEND_SERVICE := backend
SPARK_MASTER := spark-master

# Default target
.DEFAULT_GOAL := help

# Colors
RED    := \033[31m
GREEN  := \033[32m
YELLOW := \033[33m
BLUE   := \033[34m
PURPLE := \033[35m
CYAN   := \033[36m
RESET  := \033[0m

## ============================================================
## INFRASTRUCTURE
## ============================================================

help: ## Show this help message
	@echo ""
	@echo "  $(CYAN)E-Commerce Big Data Recommendation System$(RESET)"
	@echo "  ==========================================="
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-28s$(RESET) %s\n", $$1, $$2}'
	@echo ""

start: ## Start all Docker services
	@echo "$(GREEN)Starting all services...$(RESET)"
	@cp -n .env.example .env 2>/dev/null || true
	$(DOCKER_COMPOSE) up -d
	@echo "$(GREEN)Services started. Waiting for health checks...$(RESET)"
	@sleep 10
	@$(MAKE) status

start-dev: ## Start services in development mode with logs
	@echo "$(GREEN)Starting services in dev mode...$(RESET)"
	$(DOCKER_COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml up

stop: ## Stop all Docker services
	@echo "$(YELLOW)Stopping all services...$(RESET)"
	$(DOCKER_COMPOSE) down

restart: ## Restart all services
	@$(MAKE) stop
	@$(MAKE) start

rebuild: ## Rebuild and restart all services
	@echo "$(YELLOW)Rebuilding services...$(RESET)"
	$(DOCKER_COMPOSE) down
	$(DOCKER_COMPOSE) build --no-cache
	$(DOCKER_COMPOSE) up -d

build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(RESET)"
	$(DOCKER_COMPOSE) build

logs: ## Tail logs for all services
	$(DOCKER_COMPOSE) logs -f

logs-backend: ## Tail backend logs
	$(DOCKER_COMPOSE) logs -f backend

logs-spark: ## Tail Spark master logs
	$(DOCKER_COMPOSE) logs -f spark-master

logs-kafka: ## Tail Kafka logs
	$(DOCKER_COMPOSE) logs -f kafka

logs-streaming: ## Tail streaming job logs
	$(DOCKER_COMPOSE) logs -f spark-streaming

status: ## Show service status
	@echo "$(CYAN)Service Status:$(RESET)"
	@$(DOCKER_COMPOSE) ps

clean: ## Remove containers, networks and volumes (DESTRUCTIVE)
	@echo "$(RED)WARNING: This will remove all containers and volumes!$(RESET)"
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ] || exit 1
	$(DOCKER_COMPOSE) down -v --remove-orphans
	@echo "$(GREEN)Clean complete.$(RESET)"

## ============================================================
## DATA PIPELINE
## ============================================================

generate-data: ## Generate synthetic e-commerce dataset (default: 1M events)
	@echo "$(BLUE)Generating synthetic dataset...$(RESET)"
	$(DOCKER_COMPOSE) run --rm data-generator python generate_data.py \
		--users $(or $(USERS),100000) \
		--products $(or $(PRODUCTS),50000) \
		--events $(or $(EVENTS),1000000) \
		--seed $(or $(SEED),42) \
		--output /data/raw
	@echo "$(GREEN)Data generation complete.$(RESET)"

generate-data-small: ## Generate small dataset (100K events)
	@$(MAKE) generate-data USERS=10000 PRODUCTS=5000 EVENTS=100000

generate-data-medium: ## Generate medium dataset (1M events)
	@$(MAKE) generate-data USERS=100000 PRODUCTS=50000 EVENTS=1000000

generate-data-large: ## Generate large dataset (10M events)
	@$(MAKE) generate-data USERS=500000 PRODUCTS=100000 EVENTS=10000000

hdfs-init: ## Initialize HDFS directory structure
	@echo "$(BLUE)Initializing HDFS directories...$(RESET)"
	$(DOCKER_COMPOSE) exec hadoop-namenode bash /scripts/hdfs_init.sh
	@echo "$(GREEN)HDFS initialized.$(RESET)"

hdfs-status: ## Check HDFS storage status
	@echo "$(CYAN)HDFS Status:$(RESET)"
	$(DOCKER_COMPOSE) exec hadoop-namenode hdfs dfsadmin -report

hdfs-ls: ## List HDFS /ecommerce directory
	$(DOCKER_COMPOSE) exec hadoop-namenode hdfs dfs -ls -R /ecommerce

ingest: ## Ingest raw data into HDFS
	@echo "$(BLUE)Running ingestion job...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 2g \
		--driver-memory 2g \
		/bigdata/spark/ingestion_job.py
	@echo "$(GREEN)Ingestion complete.$(RESET)"

clean-data: ## Run Spark data cleaning job
	@echo "$(BLUE)Running data cleaning job...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 2g \
		--driver-memory 2g \
		/bigdata/spark/cleaning_job.py
	@echo "$(GREEN)Data cleaning complete.$(RESET)"

feature-engineering: ## Run feature engineering job
	@echo "$(BLUE)Running feature engineering...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 2g \
		--driver-memory 2g \
		/bigdata/spark/feature_engineering_job.py
	@echo "$(GREEN)Feature engineering complete.$(RESET)"

analytics: ## Run Spark analytics job
	@echo "$(BLUE)Running analytics job...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 2g \
		--driver-memory 2g \
		/bigdata/analytics/sales_analytics_job.py
	@echo "$(GREEN)Analytics complete.$(RESET)"

train-recommender: ## Train ALS recommendation model
	@echo "$(BLUE)Training ALS recommendation model...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 4g \
		--driver-memory 2g \
		/bigdata/ml/recommendation_job.py
	@echo "$(GREEN)ALS training complete.$(RESET)"

evaluate-recommender: ## Evaluate ALS model
	@echo "$(BLUE)Evaluating recommendation model...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 2g \
		/bigdata/ml/evaluation_job.py
	@echo "$(GREEN)Evaluation complete.$(RESET)"

train-segmentation: ## Train K-Means segmentation model
	@echo "$(BLUE)Training K-Means segmentation...$(RESET)"
	$(DOCKER_COMPOSE) exec spark-master spark-submit \
		--master spark://spark-master:7077 \
		--executor-memory 2g \
		--driver-memory 2g \
		/bigdata/ml/segmentation_job.py
	@echo "$(GREEN)Segmentation training complete.$(RESET)"

## ============================================================
## STREAMING
## ============================================================

streaming-start: ## Start Kafka streaming pipeline
	@echo "$(BLUE)Starting Kafka streaming pipeline...$(RESET)"
	$(DOCKER_COMPOSE) up -d kafka-producer spark-streaming
	@echo "$(GREEN)Streaming started.$(RESET)"

streaming-stop: ## Stop streaming pipeline
	$(DOCKER_COMPOSE) stop kafka-producer spark-streaming

kafka-topics: ## Create Kafka topics
	@echo "$(BLUE)Creating Kafka topics...$(RESET)"
	$(DOCKER_COMPOSE) exec kafka bash /scripts/create_topics.sh
	@echo "$(GREEN)Topics created.$(RESET)"

kafka-status: ## Show Kafka topic info
	$(DOCKER_COMPOSE) exec kafka kafka-topics.sh \
		--bootstrap-server kafka:9092 \
		--list

## ============================================================
## FULL PIPELINE
## ============================================================

pipeline: ## Run complete batch pipeline end-to-end
	@echo "$(PURPLE)====== RUNNING FULL PIPELINE ======$(RESET)"
	@$(MAKE) hdfs-init
	@$(MAKE) ingest
	@$(MAKE) clean-data
	@$(MAKE) feature-engineering
	@$(MAKE) analytics
	@$(MAKE) train-recommender
	@$(MAKE) evaluate-recommender
	@$(MAKE) train-segmentation
	@echo "$(GREEN)====== PIPELINE COMPLETE ======$(RESET)"

pipeline-full: ## Generate data then run full pipeline
	@$(MAKE) generate-data-medium
	@$(MAKE) pipeline

## ============================================================
## TESTING
## ============================================================

test: ## Run all tests
	@echo "$(BLUE)Running test suite...$(RESET)"
	$(DOCKER_COMPOSE) run --rm backend pytest tests/ -v --tb=short
	@echo "$(GREEN)Tests complete.$(RESET)"

test-unit: ## Run unit tests only
	$(DOCKER_COMPOSE) run --rm backend pytest tests/unit/ -v

test-integration: ## Run integration tests
	$(DOCKER_COMPOSE) run --rm backend pytest tests/integration/ -v

test-data: ## Run data quality tests
	$(DOCKER_COMPOSE) run --rm backend pytest tests/data/ -v

test-ml: ## Run ML tests
	$(DOCKER_COMPOSE) run --rm backend pytest tests/ml/ -v

test-api: ## Run API tests
	$(DOCKER_COMPOSE) run --rm backend pytest tests/integration/test_api.py -v

## ============================================================
## CODE QUALITY
## ============================================================

lint: ## Run linters (ruff, eslint)
	@echo "$(BLUE)Running Python linter...$(RESET)"
	$(DOCKER_COMPOSE) run --rm backend ruff check .
	@echo "$(BLUE)Running TypeScript linter...$(RESET)"
	$(DOCKER_COMPOSE) run --rm frontend npm run lint

format: ## Format code (ruff, prettier)
	$(DOCKER_COMPOSE) run --rm backend ruff format .
	$(DOCKER_COMPOSE) run --rm frontend npm run format

typecheck: ## Run type checks
	$(DOCKER_COMPOSE) run --rm frontend npm run typecheck

## ============================================================
## DATABASE
## ============================================================

db-migrate: ## Run database migrations
	@echo "$(BLUE)Running database migrations...$(RESET)"
	$(DOCKER_COMPOSE) exec backend alembic upgrade head
	@echo "$(GREEN)Migrations complete.$(RESET)"

db-rollback: ## Rollback last migration
	$(DOCKER_COMPOSE) exec backend alembic downgrade -1

db-seed: ## Seed database with initial data
	$(DOCKER_COMPOSE) exec backend python database/seeds/seed.py

db-reset: ## Reset database (DESTRUCTIVE)
	@echo "$(RED)WARNING: This will drop and recreate the database!$(RESET)"
	@read -p "Are you sure? [y/N] " confirm && [ "$$confirm" = "y" ] || exit 1
	$(DOCKER_COMPOSE) exec backend alembic downgrade base
	$(DOCKER_COMPOSE) exec backend alembic upgrade head

## ============================================================
## BENCHMARKS
## ============================================================

benchmark-small: ## Benchmark at 100K events
	@echo "$(BLUE)Running benchmark (100K)...$(RESET)"
	$(DOCKER_COMPOSE) run --rm data-generator python benchmark.py --scale small

benchmark-medium: ## Benchmark at 1M events
	@echo "$(BLUE)Running benchmark (1M)...$(RESET)"
	$(DOCKER_COMPOSE) run --rm data-generator python benchmark.py --scale medium

benchmark-large: ## Benchmark at 10M events
	@echo "$(BLUE)Running benchmark (10M)...$(RESET)"
	$(DOCKER_COMPOSE) run --rm data-generator python benchmark.py --scale large

## ============================================================
## DOCUMENTATION
## ============================================================

docs: ## Build documentation
	@echo "$(BLUE)Building documentation...$(RESET)"
	@echo "$(GREEN)See docs/ directory for documentation.$(RESET)"

## ============================================================
## UTILITIES
## ============================================================

shell-backend: ## Open shell in backend container
	$(DOCKER_COMPOSE) exec backend bash

shell-spark: ## Open shell in spark-master container
	$(DOCKER_COMPOSE) exec spark-master bash

shell-postgres: ## Open psql shell
	$(DOCKER_COMPOSE) exec postgres psql -U bigdata -d ecommerce_bigdata

shell-redis: ## Open redis-cli
	$(DOCKER_COMPOSE) exec redis redis-cli

ps: ## Show running containers
	$(DOCKER_COMPOSE) ps

version: ## Show component versions
	@echo "$(CYAN)Component Versions:$(RESET)"
	@$(DOCKER_COMPOSE) exec spark-master spark-submit --version 2>&1 | head -2
	@$(DOCKER_COMPOSE) exec hadoop-namenode hadoop version 2>&1 | head -1
	@$(DOCKER_COMPOSE) exec kafka kafka-topics.sh --version 2>&1 | head -1
