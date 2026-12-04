"""Smoke contract tests for core public and operational endpoints."""

from fastapi.testclient import TestClient

from app.core.version import APP_VERSION


def test_health_get_contract(client: TestClient) -> None:
    """GET /health returns 200 with status 'ok' and current APP_VERSION."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == APP_VERSION


def test_health_head_contract(client: TestClient) -> None:
    """HEAD /health returns 200 for UptimeRobot free monitor checks."""
    response = client.head("/health")
    assert response.status_code == 200


def test_ready_contract(client: TestClient) -> None:
    """GET /ready returns 200 with database 'up'."""
    response = client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["database"] == "up"


def test_features_contract(client: TestClient) -> None:
    """GET /api/v1/features returns 200 with all 4 boolean feature flags."""
    response = client.get("/api/v1/features")
    assert response.status_code == 200
    body = response.json()
    assert body["version"] == APP_VERSION

    expected_flags = {
        "what_if_simulation",
        "form_strength_simulation",
        "csv_export",
        "double_elimination",
    }
    features = body["features"]
    assert set(features.keys()) >= expected_flags
    assert all(isinstance(features[flag], bool) for flag in expected_flags)


def test_openapi_schema_contract(client: TestClient) -> None:
    """GET /openapi.json returns 200 with APP_VERSION and expected API tags."""
    response = client.get("/openapi.json")
    assert response.status_code == 200
    body = response.json()
    assert body["info"]["version"] == APP_VERSION

    tag_names = {tag["name"] for tag in body.get("tags", [])}
    assert {"auth", "tournaments", "matches", "simulations"}.issubset(tag_names)


def test_anonymous_tournaments_list_contract(client: TestClient) -> None:
    """Anonymous GET /api/v1/tournaments returns 200 and a JSON list."""
    response = client.get("/api/v1/tournaments")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
