"""Tests for GET /api/v1/health."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_camel_case_payload() -> None:
    """GET /api/v1/health must return CONTRACTS.md 6.1 camelCase structure."""
    client = TestClient(app)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert set(body.keys()) == {
        "status",
        "service",
        "version",
        "database",
        "storage",
        "activeModelsCount",
        "timestamp",
    }
    assert body["service"] == "vasculens-api"
    assert body["status"] in {"ok", "degraded"}
    assert body["database"] in {"connected", "disconnected"}
    assert body["storage"] in {"local", "s3"}
    assert isinstance(body["activeModelsCount"], int)
    assert body["activeModelsCount"] >= 0
