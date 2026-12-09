"""
Unit tests for data quality logic used in the Spark cleaning job.
These tests run locally without Spark by testing the pure Python logic.
"""
import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../data'))


class TestDataQualityTracker:
    """Test the DataQualityTracker logic (pure Python — no Spark needed)."""

    def test_quality_score_perfect(self):
        from bigdata.spark.cleaning_job import DataQualityTracker
        t = DataQualityTracker("users")
        t.update(raw_count=1000, valid_count=1000, rejected_count=0)
        t.compute_quality_score()
        assert t.metrics["quality_score"] == 100.0

    def test_quality_score_partial(self):
        from bigdata.spark.cleaning_job import DataQualityTracker
        t = DataQualityTracker("events")
        t.update(raw_count=1000, valid_count=970, rejected_count=30)
        t.compute_quality_score()
        assert t.metrics["quality_score"] == 97.0

    def test_quality_score_zero_raw(self):
        from bigdata.spark.cleaning_job import DataQualityTracker
        t = DataQualityTracker("empty")
        t.update(raw_count=0, valid_count=0)
        t.compute_quality_score()
        assert t.metrics["quality_score"] == 0.0

    def test_tracker_update_cumulative(self):
        from bigdata.spark.cleaning_job import DataQualityTracker
        t = DataQualityTracker("transactions")
        t.update(duplicates_removed=50)
        t.update(invalid_ids=t.metrics["invalid_ids"] + 20)
        assert t.metrics["duplicates_removed"] == 50
        assert t.metrics["invalid_ids"] == 20


class TestDataGenerator:
    """Test that the data generator produces valid, reproducible data."""

    def setup_method(self):
        import sys, os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../'))
        from data.generator.generate_data import ECommerceDataGenerator
        self.gen = ECommerceDataGenerator(
            num_users=100, num_products=50, num_events=500,
            seed=42, output_dir="/tmp/test_data", inject_dirty=False,
        )

    def test_users_count(self):
        users = self.gen.generate_users()
        assert len(users) == 100

    def test_users_columns(self):
        users = self.gen.generate_users()
        required = ["user_id", "username", "email", "age", "region", "account_type"]
        for col in required:
            assert col in users.columns, f"Missing column: {col}"

    def test_user_ids_unique(self):
        users = self.gen.generate_users()
        assert users["user_id"].nunique() == len(users)

    def test_products_count(self):
        products = self.gen.generate_products()
        assert len(products) == 50

    def test_products_prices_positive(self):
        products = self.gen.generate_products()
        # Without dirty injection, all prices should be positive
        assert (products["price"] > 0).all()

    def test_events_count(self):
        users    = self.gen.generate_users()
        products = self.gen.generate_products()
        prod_cats = products.set_index("product_id")["category"].to_dict()
        events = self.gen.generate_events(
            users["user_id"].tolist(),
            products["product_id"].tolist(),
            prod_cats,
        )
        assert len(events) == 500

    def test_events_valid_types(self):
        users    = self.gen.generate_users()
        products = self.gen.generate_products()
        prod_cats = products.set_index("product_id")["category"].to_dict()
        events = self.gen.generate_events(
            users["user_id"].tolist(), products["product_id"].tolist(), prod_cats
        )
        valid_types = {"view","click","search","wishlist","cart_add","cart_remove","purchase","review"}
        assert set(events["event_type"].unique()).issubset(valid_types)

    def test_reproducibility(self):
        """Same seed must produce identical user IDs."""
        from data.generator.generate_data import ECommerceDataGenerator
        g1 = ECommerceDataGenerator(50, 20, 100, seed=99, output_dir="/tmp/t1", inject_dirty=False)
        g2 = ECommerceDataGenerator(50, 20, 100, seed=99, output_dir="/tmp/t2", inject_dirty=False)
        u1 = g1.generate_users()["user_id"].tolist()
        u2 = g2.generate_users()["user_id"].tolist()
        assert u1 == u2

    def test_dirty_injection_adds_duplicates(self):
        from data.generator.generate_data import ECommerceDataGenerator
        clean_gen = ECommerceDataGenerator(200, 50, 500, seed=42, output_dir="/tmp/clean", inject_dirty=False)
        dirty_gen = ECommerceDataGenerator(200, 50, 500, seed=42, output_dir="/tmp/dirty", inject_dirty=True)
        clean_users = clean_gen.generate_users()
        dirty_users = dirty_gen.generate_users()
        # Dirty data must have more rows due to duplicate injection
        assert len(dirty_users) > len(clean_users)

    def test_reviews_fraction(self):
        import pandas as pd
        users    = self.gen.generate_users()
        products = self.gen.generate_products()
        prod_cats = products.set_index("product_id")["category"].to_dict()
        events = self.gen.generate_events(users["user_id"].tolist(), products["product_id"].tolist(), prod_cats)
        txns = self.gen.generate_transactions(events, products)
        if len(txns) > 0:
            reviews = self.gen.generate_reviews(txns, fraction=0.15)
            assert len(reviews) <= len(txns[txns["status"] == "completed"])

    def test_ratings_range(self):
        users    = self.gen.generate_users()
        products = self.gen.generate_products()
        prod_cats = products.set_index("product_id")["category"].to_dict()
        events   = self.gen.generate_events(users["user_id"].tolist(), products["product_id"].tolist(), prod_cats)
        txns     = self.gen.generate_transactions(events, products)
        if len(txns) > 0:
            reviews = self.gen.generate_reviews(txns, fraction=0.20)
            if len(reviews) > 0:
                assert reviews["rating"].between(1, 5).all()


class TestSchemaDefinitions:
    """Test schema constants are consistent."""

    def test_event_probabilities_sum_to_one(self):
        from data.schemas.schema import EVENT_PROBABILITIES
        total = sum(EVENT_PROBABILITIES.values())
        assert abs(total - 1.0) < 1e-9

    def test_device_probabilities_sum_to_one(self):
        from data.schemas.schema import DEVICE_PROBABILITIES
        total = sum(DEVICE_PROBABILITIES)
        assert abs(total - 1.0) < 1e-9

    def test_all_categories_have_price_ranges(self):
        from data.schemas.schema import PRODUCT_CATEGORIES, CATEGORY_PRICE_RANGES
        for cat in PRODUCT_CATEGORIES:
            assert cat in CATEGORY_PRICE_RANGES, f"{cat} missing from CATEGORY_PRICE_RANGES"
            low, high = CATEGORY_PRICE_RANGES[cat]
            assert low > 0
            assert high > low

    def test_event_weights_all_positive(self):
        from data.schemas.schema import EVENT_WEIGHTS
        for event, weight in EVENT_WEIGHTS.items():
            assert weight > 0, f"Event weight for {event} must be positive"
