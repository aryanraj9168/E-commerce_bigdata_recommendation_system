"""Integration tests for core API endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestSystemHealth:
    async def test_health_endpoint(self, client: AsyncClient):
        resp = await client.get("/api/v1/system/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "status"   in data
        assert "services" in data
        assert "timestamp" in data

    async def test_simple_health(self, client: AsyncClient):
        resp = await client.get("/api/v1/system/health/simple")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    async def test_root_endpoint(self, client: AsyncClient):
        resp = await client.get("/")
        assert resp.status_code == 200
        assert "name" in resp.json()
        assert "docs" in resp.json()


@pytest.mark.asyncio
class TestProductsAPI:
    async def test_list_products_unauthenticated(self, client: AsyncClient):
        """Product listing should be accessible without auth."""
        resp = await client.get("/api/v1/products")
        assert resp.status_code == 200
        data = resp.json()
        assert "items" in data
        assert "total" in data
        assert "page"  in data

    async def test_list_products_pagination(self, client: AsyncClient):
        resp = await client.get("/api/v1/products?page=1&size=5")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) <= 5
        assert data["size"] == 5

    async def test_list_products_by_category(self, client: AsyncClient):
        resp = await client.get("/api/v1/products?category=Electronics")
        assert resp.status_code == 200
        items = resp.json()["items"]
        for item in items:
            assert item["category"] == "Electronics"

    async def test_get_product_not_found(self, client: AsyncClient):
        resp = await client.get("/api/v1/products/NONEXISTENT_ID")
        assert resp.status_code == 404

    async def test_product_categories_list(self, client: AsyncClient):
        resp = await client.get("/api/v1/products/categories/list")
        assert resp.status_code == 200
        assert "categories" in resp.json()


@pytest.mark.asyncio
class TestRecommendationsAPI:
    async def test_recommendations_cold_start(self, client: AsyncClient, admin_token: str):
        """User with no history should get popularity-based recs."""
        resp = await client.get(
            "/api/v1/recommendations/U_NEW_USER_NO_HISTORY",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        # Either 200 with popularity recs, or 200 with empty list
        assert resp.status_code == 200
        data = resp.json()
        assert "user_id" in data
        assert "recommendations" in data
        assert isinstance(data["recommendations"], list)

    async def test_recommendations_top_k_limit(self, client: AsyncClient, admin_token: str):
        resp = await client.get(
            "/api/v1/recommendations/U0000001?top_k=5",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["recommendations"]) <= 5

    async def test_recommendations_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/v1/recommendations/U0000001")
        assert resp.status_code == 401

    async def test_similar_recommendations(self, client: AsyncClient, admin_token: str):
        resp = await client.get(
            "/api/v1/recommendations/U0000001/similar?top_k=5",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 200


@pytest.mark.asyncio
class TestAnalyticsAPI:
    async def test_overview_accessible(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/overview",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200
        assert "kpis" in resp.json()

    async def test_daily_revenue(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/revenue/daily?days=30",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200
        assert "data" in resp.json()

    async def test_monthly_revenue(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/revenue/monthly",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200

    async def test_categories_analytics(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/categories",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200

    async def test_top_products(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/products/top?limit=10",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200

    async def test_funnel_analytics(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/funnel",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200

    async def test_data_quality_report(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/analytics/quality",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "overall_score" in data
        assert "entities"      in data


@pytest.mark.asyncio
class TestSegmentsAPI:
    async def test_segments_summary(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/customers/segments",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "segments"       in data
        assert "total_clusters" in data

    async def test_segment_distribution(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/customers/segments/distribution",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200

    async def test_segment_customers_pagination(self, client: AsyncClient, analyst_token: str):
        resp = await client.get(
            "/api/v1/customers/segments/customers?cluster=0&page=1&size=10",
            headers={"Authorization": f"Bearer {analyst_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "data"  in data
        assert "total" in data
        assert "pages" in data


@pytest.mark.asyncio
class TestStreamingAPI:
    async def test_streaming_status(self, client: AsyncClient):
        resp = await client.get("/api/v1/streaming/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "active_users"       in data
        assert "events_per_second"  in data
        assert "kafka_connected"    in data

    async def test_event_feed_endpoint(self, client: AsyncClient):
        resp = await client.get("/api/v1/streaming/event-feed?limit=20")
        assert resp.status_code == 200
        assert "data" in resp.json()

    async def test_trending_products_endpoint(self, client: AsyncClient):
        resp = await client.get("/api/v1/streaming/trending?limit=10")
        assert resp.status_code == 200
        assert "data" in resp.json()


@pytest.mark.asyncio
class TestPipelineAPI:
    async def test_pipeline_status(self, client: AsyncClient, admin_token: str):
        resp = await client.get(
            "/api/v1/system/pipeline-status",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "pipeline"   in data
        assert "total_jobs" in data

    async def test_model_registry(self, client: AsyncClient, admin_token: str):
        resp = await client.get(
            "/api/v1/system/models",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "models" in data
        assert "count"  in data


@pytest.mark.asyncio
class TestUsersAPI:
    async def test_get_my_profile(self, client: AsyncClient, admin_token: str):
        resp = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "user_id"   in data
        assert "username"  in data
        assert "email"     in data
        assert "role"      in data

    async def test_list_users_requires_auth(self, client: AsyncClient):
        resp = await client.get("/api/v1/users")
        assert resp.status_code == 401

    async def test_user_not_found(self, client: AsyncClient, admin_token: str):
        resp = await client.get(
            "/api/v1/users/NONEXISTENT_USER_ID",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 404
