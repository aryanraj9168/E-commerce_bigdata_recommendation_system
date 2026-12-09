#!/usr/bin/env python3
"""
E-Commerce Synthetic Data Generator
=====================================
Generates realistic, large-scale synthetic e-commerce data for Big Data processing.

Usage:
    python generate_data.py --users 100000 --products 50000 --events 1000000
    python generate_data.py --scale medium
    python generate_data.py --scale large --seed 99

Scales:
    small:  10K users, 5K products, 100K events
    medium: 100K users, 50K products, 1M events
    large:  500K users, 100K products, 10M events
"""

import os
import sys
import json
import random
import hashlib
import argparse
import time
from datetime import datetime, timedelta, date
from pathlib import Path
from typing import List, Dict, Tuple, Optional

import numpy as np
import pandas as pd
from faker import Faker

# Add parent dir to path so we can import schemas
sys.path.insert(0, str(Path(__file__).parent.parent))
from schemas.schema import (
    PRODUCT_CATEGORIES, CATEGORY_PRICE_RANGES,
    DEVICES, DEVICE_PROBABILITIES,
    PAYMENT_METHODS, PAYMENT_PROBABILITIES,
    REGIONS, REGION_PROBABILITIES,
    REFERRERS, REFERRER_PROBABILITIES,
    EVENT_PROBABILITIES, EVENT_WEIGHTS,
)

# ─────────────────────────────────────────────
# SCALE PRESETS
# ─────────────────────────────────────────────
SCALES = {
    "tiny":   {"users":  1_000, "products":    500, "events":    10_000},
    "small":  {"users": 10_000, "products":  5_000, "events":   100_000},
    "medium": {"users":100_000, "products": 50_000, "events": 1_000_000},
    "large":  {"users":500_000, "products":100_000, "events":10_000_000},
}

# ─────────────────────────────────────────────
# DATA QUALITY INJECTION
# We deliberately inject a small fraction of
# dirty records to demonstrate Veracity (5V).
# ─────────────────────────────────────────────
DIRTY_RATE = 0.03          # 3% dirty records overall
DUPLICATE_RATE = 0.01      # 1% duplicates
NULL_RATE = 0.02           # 2% null fields
INVALID_ID_RATE = 0.005    # 0.5% invalid foreign-key refs
CORRUPT_TS_RATE = 0.005    # 0.5% malformed timestamps
OUTLIER_PRICE_RATE = 0.002 # 0.2% price outliers


class ECommerceDataGenerator:
    """
    Generates realistic synthetic e-commerce data with configurable scale
    and intentional data quality issues for demonstration purposes.
    """

    def __init__(
        self,
        num_users: int,
        num_products: int,
        num_events: int,
        seed: int = 42,
        start_date: str = "2024-01-01",
        end_date: str = "2024-12-31",
        output_dir: str = "./output",
        inject_dirty: bool = True,
        format: str = "csv",
    ):
        self.num_users = num_users
        self.num_products = num_products
        self.num_events = num_events
        self.seed = seed
        self.start_date = datetime.strptime(start_date, "%Y-%m-%d")
        self.end_date = datetime.strptime(end_date, "%Y-%m-%d")
        self.output_dir = Path(output_dir)
        self.inject_dirty = inject_dirty
        self.format = format

        # Seeded randomness for reproducibility
        random.seed(seed)
        np.random.seed(seed)
        self.fake = Faker()
        Faker.seed(seed)

        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Date range
        self.date_range_days = (self.end_date - self.start_date).days

        print(f"""
╔══════════════════════════════════════════════════════╗
║   E-Commerce Big Data Generator                      ║
╠══════════════════════════════════════════════════════╣
║  Users:     {num_users:>12,}                            ║
║  Products:  {num_products:>12,}                            ║
║  Events:    {num_events:>12,}                            ║
║  Seed:      {seed:>12}                            ║
║  Format:    {format:>12}                            ║
║  Output:    {str(output_dir):>12}                   ║
╚══════════════════════════════════════════════════════╝
        """)

    # ──────────────────────────────────────────
    # USERS
    # ──────────────────────────────────────────
    def generate_users(self) -> pd.DataFrame:
        print("▶ Generating users...")
        t0 = time.time()

        n = self.num_users

        # Age distribution: realistic e-commerce curve (18-65+)
        ages = np.random.choice(
            range(18, 75),
            size=n,
            p=self._age_distribution(75 - 18)
        )

        # Gender distribution
        genders = np.random.choice(
            ["M", "F", "Other", "Prefer not to say"],
            size=n, p=[0.46, 0.47, 0.04, 0.03]
        )

        regions = np.random.choice(REGIONS, size=n, p=REGION_PROBABILITIES)
        countries = [self._region_to_country(r) for r in regions]

        # Signup dates spread across 3 years before end_date
        signup_start = self.start_date - timedelta(days=365 * 3)
        signup_offsets = np.random.randint(0, (self.end_date - signup_start).days, n)
        signup_dates = [signup_start + timedelta(days=int(d)) for d in signup_offsets]

        # Account types — power-law distribution (most users are free)
        account_types = np.random.choice(
            ["free", "basic", "premium", "enterprise"],
            size=n, p=[0.65, 0.20, 0.12, 0.03]
        )
        is_premium = (account_types == "premium") | (account_types == "enterprise")

        # Preferred categories (each user has 1-4 preferences)
        preferred_cats = [
            "|".join(np.random.choice(
                PRODUCT_CATEGORIES,
                size=np.random.randint(1, 5),
                replace=False
            ))
            for _ in range(n)
        ]

        device_prefs = np.random.choice(DEVICES, size=n, p=DEVICE_PROBABILITIES)

        users = pd.DataFrame({
            "user_id":              [f"U{i+1:07d}" for i in range(n)],
            "username":             [self.fake.user_name() for _ in range(n)],
            "email":                [self.fake.email() for _ in range(n)],
            "age":                  ages,
            "gender":               genders,
            "location":             [self.fake.city() for _ in range(n)],
            "country":              countries,
            "region":               regions,
            "signup_date":          [d.strftime("%Y-%m-%d") for d in signup_dates],
            "account_type":         account_types,
            "is_premium":           is_premium.astype(int),
            "preferred_categories": preferred_cats,
            "device_preference":    device_prefs,
            "total_purchases":      np.zeros(n, dtype=int),   # will be updated
            "total_spend":          np.zeros(n, dtype=float), # will be updated
            "created_at":           [d.isoformat() for d in signup_dates],
            "updated_at":           [datetime.now().isoformat()] * n,
        })

        # Inject dirty records
        if self.inject_dirty:
            users = self._inject_user_dirty(users)

        elapsed = time.time() - t0
        print(f"  ✓ Generated {len(users):,} users in {elapsed:.2f}s")
        return users

    # ──────────────────────────────────────────
    # PRODUCTS
    # ──────────────────────────────────────────
    def generate_products(self) -> pd.DataFrame:
        print("▶ Generating products...")
        t0 = time.time()

        n = self.num_products

        categories = np.random.choice(
            PRODUCT_CATEGORIES,
            size=n,
            # Electronics and Clothing dominate
            p=self._category_distribution()
        )

        prices = np.array([
            self._sample_price(cat) for cat in categories
        ])

        # Discount: 0–40%, with most having no discount
        discount_pct = np.where(
            np.random.random(n) < 0.35,
            np.random.uniform(5, 40, n),
            0.0
        )
        original_prices = prices / (1 - discount_pct / 100)
        original_prices = np.where(discount_pct == 0, prices, original_prices)

        # Ratings: beta distribution skewed towards 4.x
        rating_avgs = np.clip(
            np.random.beta(8, 2, n) * 4 + 1,
            1.0, 5.0
        ).round(1)

        # Rating counts: power-law (most products few reviews, some viral)
        rating_counts = np.random.zipf(1.8, n)
        rating_counts = np.clip(rating_counts, 0, 50000).astype(int)

        stock = np.random.choice(
            [0, 10, 50, 100, 500, 1000, 5000],
            size=n,
            p=[0.05, 0.10, 0.20, 0.30, 0.20, 0.10, 0.05]
        )

        products = pd.DataFrame({
            "product_id":     [f"P{i+1:07d}" for i in range(n)],
            "name":           [self._product_name(categories[i]) for i in range(n)],
            "description":    [self.fake.sentence(nb_words=12) for _ in range(n)],
            "category":       categories,
            "subcategory":    [self._subcategory(categories[i]) for i in range(n)],
            "brand":          [self.fake.company() for _ in range(n)],
            "price":          prices.round(2),
            "original_price": original_prices.round(2),
            "discount_pct":   discount_pct.round(1),
            "stock_quantity": stock,
            "rating_avg":     rating_avgs,
            "rating_count":   rating_counts,
            "is_active":      np.random.choice([1, 0], size=n, p=[0.95, 0.05]),
            "created_at":     [
                (self.start_date - timedelta(days=np.random.randint(0, 730))).isoformat()
                for _ in range(n)
            ],
            "updated_at":     [datetime.now().isoformat()] * n,
        })

        if self.inject_dirty:
            products = self._inject_product_dirty(products)

        elapsed = time.time() - t0
        print(f"  ✓ Generated {len(products):,} products in {elapsed:.2f}s")
        return products

    # ──────────────────────────────────────────
    # EVENTS (clickstream + all behavioural)
    # ──────────────────────────────────────────
    def generate_events(
        self,
        user_ids: List[str],
        product_ids: List[str],
        product_categories: Dict[str, str],
    ) -> pd.DataFrame:
        print("▶ Generating events (this is the heavy step)...")
        t0 = time.time()

        n = self.num_events
        chunk_size = min(500_000, n)
        event_types = list(EVENT_PROBABILITIES.keys())
        event_probs = list(EVENT_PROBABILITIES.values())

        # Users follow a power-law: 20% of users generate 80% of events
        user_weights = np.random.zipf(1.5, len(user_ids))
        user_weights = user_weights / user_weights.sum()

        # Products follow same law
        product_weights = np.random.zipf(1.8, len(product_ids))
        product_weights = product_weights / product_weights.sum()

        all_chunks = []
        generated = 0
        chunk_num = 0

        while generated < n:
            this_chunk = min(chunk_size, n - generated)
            chunk_num += 1
            progress = generated / n * 100
            print(f"  → Chunk {chunk_num}: {generated:,}/{n:,} ({progress:.1f}%)")

            uids = np.random.choice(user_ids, size=this_chunk, p=user_weights)
            pids = np.random.choice(product_ids, size=this_chunk, p=product_weights)
            etypes = np.random.choice(event_types, size=this_chunk, p=event_probs)

            # Timestamps with realistic intraday distribution
            timestamps = self._generate_timestamps(this_chunk)

            # Sessions: group of events from the same user in same hour
            session_ids = [f"S{random.randint(1, n//5):09d}" for _ in range(this_chunk)]

            devices = np.random.choice(DEVICES, size=this_chunk, p=DEVICE_PROBABILITIES)
            regions = np.random.choice(REGIONS, size=this_chunk, p=REGION_PROBABILITIES)
            referrers = np.random.choice(REFERRERS, size=this_chunk, p=REFERRER_PROBABILITIES)

            # Search queries for search events
            search_queries = np.where(
                etypes == "search",
                [self.fake.words(nb=random.randint(1, 4), unique=True) for _ in range(this_chunk)],
                None
            )

            # Duration: view/click have short durations; purchase longer
            durations = np.where(
                etypes == "view",    np.random.randint(5,  180, this_chunk),
                np.where(
                    etypes == "purchase", np.random.randint(60, 600, this_chunk),
                    np.random.randint(1,  120, this_chunk)
                )
            )

            # Interaction scores from schema
            interaction_scores = np.array([EVENT_WEIGHTS.get(et, 1.0) for et in etypes])

            ts_dts = pd.to_datetime(timestamps)

            chunk_df = pd.DataFrame({
                "event_id":           [f"E{(generated+i+1):011d}" for i in range(this_chunk)],
                "event_type":         etypes,
                "user_id":            uids,
                "product_id":         pids,
                "session_id":         session_ids,
                "timestamp":          timestamps,
                "event_date":         ts_dts.strftime("%Y-%m-%d").tolist(),
                "year":               ts_dts.year.tolist(),
                "month":              ts_dts.month.tolist(),
                "day":                ts_dts.day.tolist(),
                "hour":               ts_dts.hour.tolist(),
                "device":             devices,
                "region":             regions,
                "referrer":           referrers,
                "page_url":           [f"/product/{pid}" for pid in pids],
                "search_query":       search_queries,
                "duration_seconds":   durations,
                "interaction_score":  interaction_scores,
                "category":           [product_categories.get(pid, "Unknown") for pid in pids],
            })

            if self.inject_dirty:
                chunk_df = self._inject_event_dirty(chunk_df, user_ids, product_ids)

            all_chunks.append(chunk_df)
            generated += this_chunk

        events = pd.concat(all_chunks, ignore_index=True)
        elapsed = time.time() - t0
        print(f"  ✓ Generated {len(events):,} events in {elapsed:.2f}s")
        return events

    # ──────────────────────────────────────────
    # TRANSACTIONS (subset of purchase events)
    # ──────────────────────────────────────────
    def generate_transactions(
        self,
        events: pd.DataFrame,
        products: pd.DataFrame,
    ) -> pd.DataFrame:
        print("▶ Generating transactions...")
        t0 = time.time()

        purchases = events[events["event_type"] == "purchase"].copy()
        product_prices = products.set_index("product_id")["price"].to_dict()
        product_cats = products.set_index("product_id")["category"].to_dict()

        n = len(purchases)
        if n == 0:
            print("  ⚠ No purchase events found — generating synthetic transactions")
            return pd.DataFrame()

        quantities = np.random.choice([1, 1, 1, 2, 2, 3, 4, 5], size=n, p=[0.40, 0.20, 0.15, 0.10, 0.07, 0.04, 0.03, 0.01])
        unit_prices = np.array([product_prices.get(pid, 50.0) for pid in purchases["product_id"]])
        total_prices = unit_prices * quantities

        discount_amounts = np.where(
            np.random.random(n) < 0.30,
            total_prices * np.random.uniform(0.05, 0.25, n),
            0.0
        )
        final_prices = (total_prices - discount_amounts).round(2)
        final_prices = np.maximum(final_prices, 0.01)

        payment_methods = np.random.choice(PAYMENT_METHODS, size=n, p=PAYMENT_PROBABILITIES)
        statuses = np.random.choice(
            ["completed", "completed", "completed", "completed", "refunded", "failed"],
            size=n, p=[0.70, 0.10, 0.08, 0.05, 0.05, 0.02]
        )

        ts_dts = pd.to_datetime(purchases["timestamp"])

        transactions = pd.DataFrame({
            "transaction_id":  [f"T{i+1:010d}" for i in range(n)],
            "user_id":         purchases["user_id"].values,
            "session_id":      purchases["session_id"].values,
            "timestamp":       purchases["timestamp"].values,
            "event_date":      purchases["event_date"].values,
            "year":            ts_dts.year.tolist(),
            "month":           ts_dts.month.tolist(),
            "day":             ts_dts.day.tolist(),
            "hour":            ts_dts.hour.tolist(),
            "product_id":      purchases["product_id"].values,
            "category":        [product_cats.get(pid, "Unknown") for pid in purchases["product_id"]],
            "quantity":        quantities,
            "unit_price":      unit_prices.round(2),
            "total_price":     total_prices.round(2),
            "discount_amount": discount_amounts.round(2),
            "final_price":     final_prices,
            "payment_method":  payment_methods,
            "device":          purchases["device"].values,
            "region":          purchases["region"].values,
            "referrer":        purchases["referrer"].values,
            "status":          statuses,
        })

        elapsed = time.time() - t0
        print(f"  ✓ Generated {len(transactions):,} transactions in {elapsed:.2f}s")
        return transactions

    # ──────────────────────────────────────────
    # REVIEWS & RATINGS
    # ──────────────────────────────────────────
    def generate_reviews(
        self,
        transactions: pd.DataFrame,
        fraction: float = 0.15,
    ) -> pd.DataFrame:
        print("▶ Generating reviews...")
        t0 = time.time()

        if len(transactions) == 0:
            return pd.DataFrame()

        # Only completed transactions generate reviews
        completed = transactions[transactions["status"] == "completed"].copy()
        n_reviews = int(len(completed) * fraction)
        if n_reviews == 0:
            return pd.DataFrame()

        sample = completed.sample(n=n_reviews, random_state=self.seed)

        # Ratings: skewed towards higher ratings (realistic)
        ratings = np.random.choice(
            [1, 2, 3, 4, 5],
            size=n_reviews,
            p=[0.05, 0.08, 0.12, 0.30, 0.45]
        )

        sentiments = np.where(
            ratings >= 4, "positive",
            np.where(ratings == 3, "neutral", "negative")
        )

        helpful_votes = np.random.zipf(1.8, n_reviews)
        helpful_votes = np.clip(helpful_votes - 1, 0, 500).astype(int)

        # Review timestamp = transaction timestamp + 1–30 days
        review_ts = pd.to_datetime(sample["timestamp"].values) + \
                    pd.to_timedelta(np.random.randint(1, 31, n_reviews), unit="D")

        review_texts = [
            self._generate_review_text(int(r)) for r in ratings
        ]

        ts_dts = pd.DatetimeIndex(review_ts)

        reviews = pd.DataFrame({
            "review_id":            [f"R{i+1:010d}" for i in range(n_reviews)],
            "user_id":              sample["user_id"].values,
            "product_id":           sample["product_id"].values,
            "transaction_id":       sample["transaction_id"].values,
            "rating":               ratings,
            "review_text":          review_texts,
            "sentiment":            sentiments,
            "helpful_votes":        helpful_votes,
            "timestamp":            review_ts.strftime("%Y-%m-%dT%H:%M:%S").tolist(),
            "year":                 ts_dts.year.tolist(),
            "month":                ts_dts.month.tolist(),
            "is_verified_purchase": np.ones(n_reviews, dtype=int),
        })

        elapsed = time.time() - t0
        print(f"  ✓ Generated {len(reviews):,} reviews in {elapsed:.2f}s")
        return reviews

    # ──────────────────────────────────────────
    # SAVE OUTPUT
    # ──────────────────────────────────────────
    def save(self, df: pd.DataFrame, name: str, partition_by: Optional[List[str]] = None):
        """Save DataFrame as CSV and optionally as Parquet."""
        if df is None or len(df) == 0:
            print(f"  ⚠ Skipping empty dataset: {name}")
            return

        out_dir = self.output_dir / name
        out_dir.mkdir(parents=True, exist_ok=True)

        if self.format in ("csv", "both"):
            csv_path = out_dir / f"{name}.csv"
            df.to_csv(csv_path, index=False)
            size_mb = csv_path.stat().st_size / 1024 / 1024
            print(f"  💾 Saved {name}.csv ({len(df):,} rows, {size_mb:.1f} MB)")

        if self.format in ("parquet", "both"):
            parquet_path = out_dir / f"{name}.parquet"
            df.to_parquet(parquet_path, index=False, compression="snappy")
            size_mb = parquet_path.stat().st_size / 1024 / 1024
            print(f"  💾 Saved {name}.parquet ({len(df):,} rows, {size_mb:.1f} MB)")

        # Save JSON schema/metadata
        meta = {
            "name": name,
            "rows": len(df),
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "generated_at": datetime.now().isoformat(),
            "seed": self.seed,
        }
        with open(out_dir / f"{name}_meta.json", "w") as f:
            json.dump(meta, f, indent=2)

    def save_generation_report(self, stats: dict):
        report_path = self.output_dir / "generation_report.json"
        report = {
            "generation_config": {
                "num_users": self.num_users,
                "num_products": self.num_products,
                "num_events": self.num_events,
                "seed": self.seed,
                "start_date": self.start_date.isoformat(),
                "end_date": self.end_date.isoformat(),
                "inject_dirty": self.inject_dirty,
                "format": self.format,
            },
            "output_stats": stats,
            "generated_at": datetime.now().isoformat(),
        }
        with open(report_path, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\n  📊 Generation report saved to {report_path}")

    # ──────────────────────────────────────────
    # DIRTY DATA INJECTION
    # ──────────────────────────────────────────
    def _inject_user_dirty(self, df: pd.DataFrame) -> pd.DataFrame:
        """Inject intentional data quality issues into users."""
        n = len(df)
        df = df.copy()

        # Null emails
        null_mask = np.random.random(n) < NULL_RATE
        df.loc[null_mask, "email"] = None

        # Invalid ages (negative or > 120)
        invalid_age_mask = np.random.random(n) < DIRTY_RATE / 3
        df.loc[invalid_age_mask, "age"] = np.random.choice([-1, 0, 150, 999], invalid_age_mask.sum())

        # Duplicate records (approximate)
        dup_n = max(1, int(n * DUPLICATE_RATE))
        dup_rows = df.sample(n=dup_n, random_state=self.seed)
        df = pd.concat([df, dup_rows], ignore_index=True)

        return df

    def _inject_product_dirty(self, df: pd.DataFrame) -> pd.DataFrame:
        n = len(df)
        df = df.copy()

        # Negative prices (invalid)
        neg_mask = np.random.random(n) < DIRTY_RATE / 4
        df.loc[neg_mask, "price"] = -1.0

        # Extreme outlier prices
        outlier_mask = np.random.random(n) < OUTLIER_PRICE_RATE
        df.loc[outlier_mask, "price"] = np.random.choice([999999.99, 0.001], outlier_mask.sum())

        # Null category
        null_mask = np.random.random(n) < NULL_RATE / 2
        df.loc[null_mask, "category"] = None

        return df

    def _inject_event_dirty(
        self,
        df: pd.DataFrame,
        valid_user_ids: List[str],
        valid_product_ids: List[str],
    ) -> pd.DataFrame:
        n = len(df)
        df = df.copy()

        # Invalid user IDs
        inv_user_mask = np.random.random(n) < INVALID_ID_RATE
        df.loc[inv_user_mask, "user_id"] = "INVALID_USER"

        # Invalid product IDs
        inv_prod_mask = np.random.random(n) < INVALID_ID_RATE
        df.loc[inv_prod_mask, "product_id"] = "INVALID_PRODUCT"

        # Malformed timestamps
        corrupt_ts_mask = np.random.random(n) < CORRUPT_TS_RATE
        df.loc[corrupt_ts_mask, "timestamp"] = "NOT-A-DATE"

        # Null event types
        null_et_mask = np.random.random(n) < NULL_RATE / 4
        df.loc[null_et_mask, "event_type"] = None

        return df

    # ──────────────────────────────────────────
    # HELPERS
    # ──────────────────────────────────────────
    def _generate_timestamps(self, n: int) -> List[str]:
        """Generate timestamps with realistic intraday distribution."""
        # Days spread across the full date range
        day_offsets = np.random.randint(0, self.date_range_days, n)
        # Hour: bimodal peak around 10am and 8pm
        hours = np.random.choice(
            range(24), size=n,
            p=self._hour_distribution()
        )
        minutes = np.random.randint(0, 60, n)
        seconds = np.random.randint(0, 60, n)

        timestamps = [
            (self.start_date + timedelta(
                days=int(d), hours=int(h),
                minutes=int(m), seconds=int(s)
            )).strftime("%Y-%m-%dT%H:%M:%S")
            for d, h, m, s in zip(day_offsets, hours, minutes, seconds)
        ]
        return timestamps

    @staticmethod
    def _hour_distribution() -> np.ndarray:
        """Bimodal hour distribution: morning and evening peaks."""
        base = np.ones(24) * 0.02
        # Morning peak 9–12
        base[9:13] += 0.03
        # Afternoon 12–17
        base[12:18] += 0.02
        # Evening peak 19–23
        base[19:24] += 0.04
        base /= base.sum()
        return base

    @staticmethod
    def _age_distribution(n: int) -> np.ndarray:
        """Skewed age distribution for e-commerce (peaks around 25–35)."""
        ages_range = np.arange(n)
        # Gaussian centred on 30 (relative to 18)
        dist = np.exp(-0.5 * ((ages_range - 12) / 12) ** 2)
        dist /= dist.sum()
        return dist

    @staticmethod
    def _category_distribution() -> np.ndarray:
        """Non-uniform category distribution — Electronics and Clothing dominate."""
        weights = np.array([
            0.18, 0.16, 0.08, 0.09, 0.07,
            0.07, 0.06, 0.05, 0.05, 0.05,
            0.04, 0.04, 0.03, 0.02, 0.01
        ])
        weights /= weights.sum()
        return weights

    @staticmethod
    def _region_to_country(region: str) -> str:
        mapping = {
            "North America":  "United States",
            "Europe":         "Germany",
            "Asia Pacific":   "Japan",
            "South America":  "Brazil",
            "Middle East":    "UAE",
            "Africa":         "South Africa",
            "South Asia":     "India",
        }
        return mapping.get(region, "Unknown")

    @staticmethod
    def _sample_price(category: str) -> float:
        low, high = CATEGORY_PRICE_RANGES.get(category, (10.0, 500.0))
        # Log-normal for realistic price clustering
        mu = np.log((low + high) / 2)
        sigma = 0.6
        price = np.random.lognormal(mu, sigma)
        return float(np.clip(price, low, high))

    def _product_name(self, category: str) -> str:
        adjectives = ["Premium", "Pro", "Ultra", "Smart", "Eco", "Classic", "Deluxe", "Essential", "Advanced"]
        nouns = {
            "Electronics":            ["Laptop", "Headphones", "Smartphone", "Tablet", "Camera", "Speaker", "Monitor"],
            "Clothing & Apparel":     ["Jacket", "Jeans", "Dress", "Sneakers", "T-Shirt", "Hoodie", "Boots"],
            "Books & Education":      ["Notebook", "Textbook", "Planner", "Guide", "Encyclopedia", "Manual"],
            "Home & Garden":          ["Lamp", "Chair", "Table", "Rug", "Vase", "Pot", "Blender"],
            "Sports & Outdoors":      ["Bike", "Tent", "Yoga Mat", "Running Shoes", "Dumbbell", "Backpack"],
            "Beauty & Personal Care": ["Serum", "Moisturizer", "Shampoo", "Perfume", "Lipstick", "Toner"],
            "Toys & Games":           ["Board Game", "Puzzle", "Action Figure", "Drone", "Lego Set", "Doll"],
            "Food & Beverages":       ["Coffee Beans", "Tea Set", "Protein Bar", "Olive Oil", "Honey"],
            "Automotive":             ["Car Mat", "Seat Cover", "Phone Mount", "USB Charger", "Wiper Blades"],
            "Health & Wellness":      ["Vitamin C", "Omega 3", "Fitness Tracker", "Blood Pressure Monitor"],
            "Jewelry & Watches":      ["Watch", "Necklace", "Bracelet", "Ring", "Earrings"],
            "Office Supplies":        ["Desk Organizer", "Pen Set", "Notebook", "Stapler", "Mouse Pad"],
            "Pet Supplies":           ["Dog Collar", "Cat Food", "Pet Bed", "Aquarium", "Bird Cage"],
            "Music & Instruments":    ["Guitar", "Piano", "Drum Kit", "Microphone", "Violin"],
            "Art & Crafts":           ["Sketchbook", "Paint Set", "Canvas", "Brush Set", "Pottery Kit"],
        }
        cat_nouns = nouns.get(category, ["Item", "Product", "Accessory"])
        adj = random.choice(adjectives)
        noun = random.choice(cat_nouns)
        model = f"{random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}{random.randint(100, 999)}"
        return f"{adj} {noun} {model}"

    def _subcategory(self, category: str) -> str:
        subs = {
            "Electronics":            ["Laptops", "Audio", "Mobile", "Cameras", "Wearables", "Accessories"],
            "Clothing & Apparel":     ["Men", "Women", "Kids", "Activewear", "Accessories", "Footwear"],
            "Books & Education":      ["Fiction", "Non-Fiction", "Academic", "Science", "History", "Self-Help"],
            "Home & Garden":          ["Furniture", "Kitchen", "Bedding", "Lighting", "Garden", "Decor"],
            "Sports & Outdoors":      ["Cycling", "Running", "Camping", "Fitness", "Water Sports", "Team Sports"],
            "Beauty & Personal Care": ["Skincare", "Haircare", "Makeup", "Fragrance", "Personal Hygiene"],
            "Toys & Games":           ["Action", "Educational", "Outdoor", "Board Games", "Electronic"],
            "Food & Beverages":       ["Coffee", "Tea", "Snacks", "Organic", "Beverages", "Health Foods"],
            "Automotive":             ["Interior", "Exterior", "Electronics", "Tools", "Safety"],
            "Health & Wellness":      ["Vitamins", "Supplements", "Medical Devices", "Fitness", "Mental Health"],
            "Jewelry & Watches":      ["Watches", "Rings", "Necklaces", "Bracelets", "Earrings"],
            "Office Supplies":        ["Writing", "Organization", "Tech", "Furniture", "Printing"],
            "Pet Supplies":           ["Dogs", "Cats", "Birds", "Fish", "Small Pets"],
            "Music & Instruments":    ["String", "Wind", "Percussion", "Electronic", "Accessories"],
            "Art & Crafts":           ["Drawing", "Painting", "Sculpture", "Photography", "Digital"],
        }
        options = subs.get(category, ["General"])
        return random.choice(options)

    def _generate_review_text(self, rating: int) -> str:
        positive = [
            "Absolutely love this product! Exceeded my expectations.",
            "Great quality and fast shipping. Would buy again.",
            "Works perfectly, very satisfied with the purchase.",
            "Highly recommend. Great value for money.",
            "Outstanding product. Five stars without hesitation.",
        ]
        neutral = [
            "Decent product. Does what it says.",
            "OK product, nothing special but does the job.",
            "Average quality. Not bad for the price.",
            "Meets basic expectations. Could be better.",
        ]
        negative = [
            "Disappointed. Quality is poor for the price.",
            "Does not match the description. Not impressed.",
            "Product arrived damaged. Poor packaging.",
            "Would not recommend. Better options available.",
        ]
        if rating >= 4:
            return random.choice(positive)
        elif rating == 3:
            return random.choice(neutral)
        else:
            return random.choice(negative)


# ─────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────
def parse_args():
    parser = argparse.ArgumentParser(
        description="E-Commerce Big Data Synthetic Data Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generate_data.py --scale medium
  python generate_data.py --users 100000 --products 50000 --events 1000000
  python generate_data.py --scale large --seed 99 --format parquet
        """
    )
    parser.add_argument("--scale", choices=["tiny", "small", "medium", "large"],
                        help="Preset scale (overrides individual counts)")
    parser.add_argument("--users",    type=int, default=None, help="Number of users")
    parser.add_argument("--products", type=int, default=None, help="Number of products")
    parser.add_argument("--events",   type=int, default=None, help="Number of events")
    parser.add_argument("--seed",     type=int, default=42,   help="Random seed")
    parser.add_argument("--start-date", default="2024-01-01", help="Start date YYYY-MM-DD")
    parser.add_argument("--end-date",   default="2024-12-31", help="End date YYYY-MM-DD")
    parser.add_argument("--output",   default="/data/raw",    help="Output directory")
    parser.add_argument("--format",   choices=["csv", "parquet", "both"], default="csv",
                        help="Output format")
    parser.add_argument("--no-dirty", action="store_true",
                        help="Disable dirty data injection (clean data only)")
    return parser.parse_args()


def main():
    args = parse_args()
    total_t0 = time.time()

    # Resolve scale
    if args.scale:
        preset = SCALES[args.scale]
        num_users    = args.users    or preset["users"]
        num_products = args.products or preset["products"]
        num_events   = args.events   or preset["events"]
    else:
        num_users    = args.users    or 100_000
        num_products = args.products or  50_000
        num_events   = args.events   or 1_000_000

    gen = ECommerceDataGenerator(
        num_users=num_users,
        num_products=num_products,
        num_events=num_events,
        seed=args.seed,
        start_date=args.start_date,
        end_date=args.end_date,
        output_dir=args.output,
        inject_dirty=not args.no_dirty,
        format=args.format,
    )

    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  STEP 1/5: Users")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    users = gen.generate_users()
    gen.save(users, "users")
    user_ids = users["user_id"].tolist()

    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  STEP 2/5: Products")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    products = gen.generate_products()
    gen.save(products, "products")
    product_ids = products["product_id"].tolist()
    product_categories = products.set_index("product_id")["category"].to_dict()

    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  STEP 3/5: Events")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    events = gen.generate_events(user_ids, product_ids, product_categories)
    gen.save(events, "events")

    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  STEP 4/5: Transactions")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    transactions = gen.generate_transactions(events, products)
    if len(transactions) > 0:
        gen.save(transactions, "transactions")

        # Update user totals
        user_stats = transactions[transactions["status"] == "completed"].groupby("user_id").agg(
            total_purchases=("transaction_id", "count"),
            total_spend=("final_price", "sum"),
        ).reset_index()
        users = users.merge(
            user_stats.rename(columns={"total_purchases": "_tp", "total_spend": "_ts"}),
            on="user_id", how="left"
        )
        users["total_purchases"] = users["_tp"].fillna(0).astype(int)
        users["total_spend"]     = users["_ts"].fillna(0.0).round(2)
        users = users.drop(columns=["_tp", "_ts"])
        gen.save(users, "users")

    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  STEP 5/5: Reviews & Ratings")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    reviews = gen.generate_reviews(transactions)
    if len(reviews) > 0:
        gen.save(reviews, "reviews")

    total_elapsed = time.time() - total_t0

    stats = {
        "users":        len(users),
        "products":     len(products),
        "events":       len(events),
        "transactions": len(transactions) if len(transactions) > 0 else 0,
        "reviews":      len(reviews) if len(reviews) > 0 else 0,
        "total_elapsed_seconds": round(total_elapsed, 2),
        "throughput_events_per_sec": round(num_events / total_elapsed, 0),
    }
    gen.save_generation_report(stats)

    print(f"""
╔══════════════════════════════════════════════════════╗
║   DATA GENERATION COMPLETE                           ║
╠══════════════════════════════════════════════════════╣
║  Users:        {stats['users']:>12,}                         ║
║  Products:     {stats['products']:>12,}                         ║
║  Events:       {stats['events']:>12,}                         ║
║  Transactions: {stats['transactions']:>12,}                         ║
║  Reviews:      {stats['reviews']:>12,}                         ║
╠══════════════════════════════════════════════════════╣
║  Total time:   {total_elapsed:>10.2f}s                         ║
║  Throughput:   {stats['throughput_events_per_sec']:>10,.0f} events/sec             ║
╚══════════════════════════════════════════════════════╝
    """)


if __name__ == "__main__":
    main()
