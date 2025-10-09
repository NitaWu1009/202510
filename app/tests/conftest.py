"""
This file contains pytest fixtures that can be used across all tests.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.fixture
def app():
    """
    Create a FastAPI test application.

    Returns:
        FastAPI: A FastAPI application instance for testing.
    """
    app = FastAPI()
    return app


@pytest.fixture
def client(app):
    """
    Create a test client for the FastAPI application.

    Args:
        app: The FastAPI application fixture.

    Returns:
        TestClient: A test client for making requests to the application.
    """
    return TestClient(app)
