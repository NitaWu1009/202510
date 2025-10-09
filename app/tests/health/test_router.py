import pytest
from fastapi.testclient import TestClient

from app.health.router import router as health_router


@pytest.fixture
def app_with_health_router(app):
    """
    Create a FastAPI test application with the health router included.

    Args:
        app: The FastAPI application fixture.

    Returns:
        FastAPI: A FastAPI application instance with the health router.
    """
    app.include_router(health_router)
    return app


@pytest.fixture
def client_with_health_router(app_with_health_router):
    """
    Create a test client for the FastAPI application with the health router.

    Args:
        app_with_health_router: The FastAPI application fixture with the health router.

    Returns:
        TestClient: A test client for making requests to the application.
    """
    return TestClient(app_with_health_router)


def test_liveliness_endpoint(client_with_health_router):
    """Test the liveliness endpoint returns the expected response."""
    response = client_with_health_router.get("/liveliness")

    assert response.status_code == 200
    assert response.json() == {"status": "pass"}
    assert response.headers["content-type"] == "application/health+json"
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["http_status"] == "200"


def test_readiness_endpoint(client_with_health_router):
    """Test the readiness endpoint returns the expected response."""
    response = client_with_health_router.get("/readiness")

    assert response.status_code == 200
    assert response.json() == {"status": "pass"}
    assert response.headers["content-type"] == "application/health+json"
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["http_status"] == "200"
