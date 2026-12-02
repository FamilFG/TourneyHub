"""Tests for readiness probes, correlation headers, release channel, and feature toggles."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings, normalize_database_url
from app.core.version import APP_VERSION
from app.infrastructure.database.session import get_db
from app.main import app, create_app
from tests.conftest import create_seeded_tournament, register_and_login


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Generator[None, None, None]:
    """Ensure cached Settings reflect per-test environment overrides cleanly."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_health_readiness_and_observability_headers(client: TestClient) -> None:
    """Verify /health, /ready, X-Request-ID echo/generation, and release headers."""
    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["release_channel"] == "stable"
    assert body["version"] == APP_VERSION
    assert health.headers["X-Release-Channel"] == "stable"
    assert health.headers["X-App-Version"] == APP_VERSION
    assert len(health.headers["X-Request-ID"]) == 32

    traced = client.get("/health", headers={"X-Request-ID": "demo-trace-123"})
    assert traced.status_code == 200
    assert traced.headers["X-Request-ID"] == "demo-trace-123"

    ready = client.get("/ready")
    assert ready.status_code == 200
    ready_body = ready.json()
    assert ready_body["status"] == "ready"
    assert ready_body["database"] == "up"
    assert ready_body["version"] == APP_VERSION

    head_health = client.head("/health")
    assert head_health.status_code == 200
    assert head_health.headers["X-App-Version"] == APP_VERSION

    head_ready = client.head("/ready")
    assert head_ready.status_code == 200


def test_readiness_returns_503_when_database_unavailable(client: TestClient) -> None:
    """Verify /ready reports 503 not_ready cleanly if DB connectivity fails."""

    class _FailingSession:
        def execute(self, *_args: object, **_kwargs: object) -> None:
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    previous_override = app.dependency_overrides.get(get_db)

    def _override_failing_db() -> Generator[_FailingSession, None, None]:
        yield _FailingSession()

    app.dependency_overrides[get_db] = _override_failing_db
    try:
        res = client.get("/ready")
    finally:
        if previous_override is not None:
            app.dependency_overrides[get_db] = previous_override
        else:
            app.dependency_overrides.pop(get_db, None)

    assert res.status_code == 503
    assert res.json() == {
        "status": "not_ready",
        "database": "down",
        "detail": "Database connectivity check failed",
    }


def test_features_endpoint_exposes_runtime_flags_and_canary_channel(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify /api/v1/features reflects runtime environment and release channel."""
    default_res = client.get("/api/v1/features")
    assert default_res.status_code == 200
    default_body = default_res.json()
    assert default_body["release_channel"] == "stable"
    assert default_body["version"] == APP_VERSION
    assert default_body["features"] == {
        "what_if_simulation": True,
        "form_strength_simulation": True,
        "csv_export": True,
        "double_elimination": True,
    }

    monkeypatch.setenv("RELEASE_CHANNEL", "canary")
    monkeypatch.setenv("FEATURE_CSV_EXPORT", "false")
    get_settings.cache_clear()

    canary_res = client.get("/api/v1/features")
    assert canary_res.status_code == 200
    canary_body = canary_res.json()
    assert canary_body["release_channel"] == "canary"
    assert canary_body["features"]["csv_export"] is False
    assert canary_res.headers["X-Release-Channel"] == "canary"


def test_feature_toggles_gate_double_elimination_export_and_simulations(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Disabling individual feature toggles returns 503 without disrupting core flows."""
    _, org_headers = register_and_login(
        client, "toggle_org@example.com", "strongpass1", "organizer"
    )
    _, cap_headers = register_and_login(
        client, "toggle_cap@example.com", "strongpass1", "captain"
    )

    # 1. Disable double_elimination -> double_elimination blocked (503), round_robin works (201).
    monkeypatch.setenv("FEATURE_DOUBLE_ELIMINATION", "false")
    get_settings.cache_clear()
    blocked_de = client.post(
        "/api/v1/tournaments",
        json={"name": "Disabled DE Cup", "format": "double_elimination"},
        headers=org_headers,
    )
    assert blocked_de.status_code == 503
    assert "double_elimination" in blocked_de.json()["detail"]

    tournament_id, _, bracket = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Beta", "Gamma", "Delta"],
        tournament_format="round_robin",
        generate_bracket=True,
    )
    assert bracket is not None
    first_match = bracket["rounds"][0]["matches"][0]

    # 2. Disable csv_export -> export returns 503.
    monkeypatch.setenv("FEATURE_CSV_EXPORT", "false")
    get_settings.cache_clear()
    blocked_csv = client.get(f"/api/v1/tournaments/{tournament_id}/export")
    assert blocked_csv.status_code == 503
    assert "csv_export" in blocked_csv.json()["detail"]

    # 3. Disable form_strength_simulation -> form blocked (503), equal still works (200).
    monkeypatch.setenv("FEATURE_FORM_STRENGTH_SIMULATION", "false")
    get_settings.cache_clear()
    blocked_form = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 200, "seed": 42, "strength_mode": "form"},
        headers=org_headers,
    )
    assert blocked_form.status_code == 503
    assert "form_strength_simulation" in blocked_form.json()["detail"]

    equal_ok = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 200, "seed": 42, "strength_mode": "equal"},
        headers=org_headers,
    )
    assert equal_ok.status_code == 200

    blocked_what_if_form = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation/what-if",
        json={
            "hypothetical_results": [
                {"match_id": first_match["id"], "home_score": 2, "away_score": 1}
            ],
            "iterations": 200,
            "strength_mode": "form",
        },
    )
    assert blocked_what_if_form.status_code == 503

    # 4. Disable what_if_simulation -> what-if returns 503 even with strength_mode="equal".
    monkeypatch.setenv("FEATURE_WHAT_IF_SIMULATION", "false")
    get_settings.cache_clear()
    blocked_what_if = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation/what-if",
        json={
            "hypothetical_results": [
                {"match_id": first_match["id"], "home_score": 2, "away_score": 1}
            ],
            "iterations": 200,
            "strength_mode": "equal",
        },
    )
    assert blocked_what_if.status_code == 503
    assert "what_if_simulation" in blocked_what_if.json()["detail"]


def test_normalize_database_url_converts_platform_postgres_schemes() -> None:
    """Verify Render-style postgres:// and postgresql:// URLs normalize to psycopg3."""
    assert (
        normalize_database_url("postgres://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert (
        normalize_database_url("postgresql+psycopg://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert normalize_database_url("sqlite:///./tourneyhub.db") == "sqlite:///./tourneyhub.db"


def test_single_container_spa_serving_handles_assets_and_api_404(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When SERVE_FRONTEND=true, unknown UI routes fall back to index.html and /api/* 404s."""
    assets_dir = tmp_path / "assets"
    assets_dir.mkdir()
    (tmp_path / "index.html").write_text("<html><body><div id='root'>SPA</div></body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('ok');", encoding="utf-8")

    monkeypatch.setenv("SERVE_FRONTEND", "true")
    monkeypatch.setenv("FRONTEND_DIST_DIR", str(tmp_path))
    get_settings.cache_clear()

    spa_app = create_app()
    with TestClient(spa_app) as spa_client:
        root_res = spa_client.get("/")
        assert root_res.status_code == 200
        assert "<div id='root'>SPA</div>" in root_res.text

        deep_link = spa_client.get("/tournaments/6")
        assert deep_link.status_code == 200
        assert "<div id='root'>SPA</div>" in deep_link.text

        asset_res = spa_client.get("/assets/app.js")
        assert asset_res.status_code == 200
        assert "console.log('ok');" in asset_res.text

        api_missing = spa_client.get("/api/v1/does-not-exist")
        assert api_missing.status_code == 404
        assert api_missing.json() == {"detail": "Not Found"}
