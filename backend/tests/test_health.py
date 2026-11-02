"""Tests for health monitoring and diagnostics endpoint."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_healthcheck_returns_200(async_client: AsyncClient) -> None:
    """Verifies that the /api/v1/health endpoint responds with HTTP 200 and valid schema."""
    response = await async_client.get("/api/v1/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "healthy"
    assert "subsystems" in payload
    assert payload["subsystems"]["database"] == "connected"
    assert payload["subsystems"]["model_engine"] == "ready"
    assert "hardware_acceleration" in payload["subsystems"]
    assert "cuda_available" in payload["subsystems"]["hardware_acceleration"]
    assert "version" in payload
    assert "timestamp" in payload


@pytest.mark.asyncio
async def test_root_endpoint_returns_metadata(async_client: AsyncClient) -> None:
    """Verifies that the root endpoint returns project identity and documentation paths."""
    response = await async_client.get("/")
    assert response.status_code == 200

    payload = response.json()
    assert "project" in payload
    assert "version" in payload
    assert payload["documentation"] == "/docs"

