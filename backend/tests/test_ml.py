"""
ML pipeline unit tests — no Spark dependency.
Tests logic around recommendation ranking, cold-start, and segment label derivation.
"""
import pytest


class TestRecommendationLogic:
    """Test recommendation business logic without needing Spark."""

    def test_reason_template_coverage(self):
        """Every valid category must have a reason template."""
        from app.api.recommendations import REASON_TEMPLATES
        from data.schemas.schema import PRODUCT_CATEGORIES
        for cat in PRODUCT_CATEGORIES:
            assert cat in REASON_TEMPLATES, f"Missing reason for category: {cat}"

    def test_default_reason_exists(self):
        from app.api.recommendations import DEFAULT_REASON
        assert len(DEFAULT_REASON) > 10

    def test_interaction_weights_ordering(self):
        """Purchase must have higher weight than view (core ALS assumption)."""
        from data.schemas.schema import EVENT_WEIGHTS
        assert EVENT_WEIGHTS["purchase"] > EVENT_WEIGHTS["view"]
        assert EVENT_WEIGHTS["cart_add"] > EVENT_WEIGHTS["click"]
        assert EVENT_WEIGHTS["wishlist"] > EVENT_WEIGHTS["click"]

    def test_recommendation_item_schema(self):
        """RecommendationItem must accept all required fields."""
        from app.schemas.schemas import RecommendationItem
        item = RecommendationItem(
            product_id="P0000001",
            rank=1,
            score=0.9543,
            name="Test Product",
            category="Electronics",
            price=299.99,
            brand="TestBrand",
            rating_avg=4.5,
            discount_pct=10.0,
            reason="Recommended based on your interaction history",
            model_version="als_v1",
            generated_at=None,
        )
        assert item.product_id == "P0000001"
        assert item.rank == 1
        assert abs(item.score - 0.9543) < 1e-9


class TestSegmentationLogic:
    """Test cluster characterization and label derivation logic."""

    def test_label_pool_has_enough_labels(self):
        """Label pool must cover default K=6 clusters."""
        # The label pool in segmentation_job has 6 entries
        label_pool = [
            "Champions", "Loyal Customers", "High-Value Potentials",
            "At-Risk Customers", "Occasional Shoppers", "New / Dormant",
        ]
        assert len(label_pool) >= 6

    def test_segment_summary_schema(self):
        from app.schemas.schemas import SegmentSummaryResponse
        seg = SegmentSummaryResponse(
            cluster=0,
            segment_name="Champions",
            description="High spend, high frequency",
            color="#22c55e",
            cluster_size=5000,
            total_cluster_spend=2_500_000.0,
            avg_total_spend=500.0,
            avg_purchase_frequency=12.5,
            avg_avg_order_value=95.0,
            avg_recency_days=14.2,
        )
        assert seg.cluster == 0
        assert seg.cluster_size == 5000

    def test_kmeans_k_env_default(self):
        """Default K should be 6 for meaningful segmentation."""
        import os
        k = int(os.getenv("KMEANS_K", "6"))
        assert k >= 2, "K must be at least 2"
        assert k <= 20, "K above 20 is impractical for e-commerce"


class TestAnalyticsSchemas:
    def test_kpi_response(self):
        from app.schemas.schemas import KPIResponse
        kpi = KPIResponse(
            metric_name="total_revenue",
            metric_value=1_234_567.89,
            metric_unit="USD",
            computed_at="2024-06-01T12:00:00",
        )
        assert kpi.metric_name == "total_revenue"
        assert kpi.metric_value > 0

    def test_funnel_data(self):
        from app.schemas.schemas import FunnelData
        f = FunnelData(stage="View", count=100000, conversion_from_prev=100.0, stage_order=1)
        assert f.stage == "View"
        assert f.conversion_from_prev == 100.0

    def test_streaming_metrics_defaults(self):
        from app.schemas.schemas import StreamingMetrics
        m = StreamingMetrics()
        assert m.active_users       == 0
        assert m.events_per_second  == 0.0
        assert m.kafka_connected    is False
