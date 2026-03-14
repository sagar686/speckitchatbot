"""
Test suite for application health and basic setup
"""
import pytest
from httpx import AsyncClient

from src.app import create_app


@pytest.mark.asyncio
class TestHealth:
    """Health check endpoint tests"""

    async def test_health_check(self, client: AsyncClient):
        """Test that health check endpoint returns 200"""
        response = await client.get("/api/health")
        assert response.status_code == 200

    async def test_health_check_response_format(self, client: AsyncClient):
        """Test that health check returns expected format"""
        response = await client.get("/api/health")
        data = response.json()

        assert "status" in data
        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data
        assert "environment" in data


@pytest.mark.asyncio
class TestApp:
    """Application setup tests"""

    async def test_app_creation(self):
        """Test that app can be created"""
        app = create_app()
        assert app is not None

    async def test_static_files_configured(self):
        """Test that static files are configured"""
        app = create_app()
        # Check that static files are in the routes
        routes = [route.path for route in app.routes]
        assert any("/static" in route for route in routes)
