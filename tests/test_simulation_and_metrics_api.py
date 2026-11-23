"""API tests for Monte Carlo simulation endpoints, caching, history, and Prometheus metrics."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.infrastructure.database.models
from app.core.metrics import get_metrics
from app.infrastructure.cache.simulation_cache import get_simulation_cache
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import get_db
from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Provide an isolated TestClient with clean simulation cache and metrics."""
    get_simulation_cache().clear()
    get_metrics().reset()

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    get_simulation_cache().clear()
    get_metrics().reset()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _register_and_login(
    client: TestClient,
    email: str,
    password: str,
    role: str,
) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "role": role},
    )
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _create_seeded_tournament(
    client: TestClient,
    org_headers: dict[str, str],
    cap_headers: dict[str, str],
    team_names: list[str],
    tournament_format: str = "round_robin",
) -> tuple[int, dict[str, int], dict]:
    created = client.post(
        "/api/v1/tournaments",
        json={"name": "Analytics Cup", "format": tournament_format},
        headers=org_headers,
    )
    assert created.status_code == 201, created.text
    tournament_id = created.json()["id"]

    opened = client.patch(
        f"/api/v1/tournaments/{tournament_id}",
        json={"status": "registration"},
        headers=org_headers,
    )
    assert opened.status_code == 200

    team_ids: dict[str, int] = {}
    for name in team_names:
        reg = client.post(
            f"/api/v1/tournaments/{tournament_id}/teams",
            json={"name": name},
            headers=cap_headers,
        )
        assert reg.status_code == 201, reg.text
        team_ids[name] = reg.json()["id"]

    gen = client.post(
        f"/api/v1/tournaments/{tournament_id}/generate",
        headers=org_headers,
    )
    assert gen.status_code == 201, gen.text
    return tournament_id, team_ids, gen.json()


def test_simulation_reproducibility_caching_history_and_invalidation(
    client: TestClient,
) -> None:
    """Seeded POST simulation is reproducible, cached for spectators, and tracks history."""
    org_headers = _register_and_login(client, "sim_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "sim_cap@example.com", "strongpass1", "captain")
    tournament_id, _team_ids, bracket = _create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Beta", "Gamma"],
        "round_robin",
    )

    sim1 = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 500, "seed": 42},
        headers=org_headers,
    )
    assert sim1.status_code == 200, sim1.text
    body1 = sim1.json()
    assert body1["is_estimate"] is True
    assert body1["cached"] is False
    assert body1["iterations"] == 500
    assert body1["seed"] == 42
    assert body1["completed_matches"] == 0
    assert body1["remaining_matches"] == 3
    assert len(body1["history"]) == 1
    assert 99.0 <= sum(item["win_probability"] for item in body1["probabilities"]) <= 101.0

    # Same seed yields identical probabilities.
    sim2 = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 500, "seed": 42},
        headers=org_headers,
    )
    assert sim2.status_code == 200
    assert sim2.json()["probabilities"] == body1["probabilities"]

    # Public spectator GET returns cached simulation without recomputation.
    spectator_get = client.get(f"/api/v1/tournaments/{tournament_id}/simulation")
    assert spectator_get.status_code == 200
    assert spectator_get.json()["cached"] is True
    assert spectator_get.json()["probabilities"] == body1["probabilities"]

    # Reporting a match invalidates cache; next GET recomputes with 1 completed match in history.
    m1 = bracket["rounds"][0]["matches"][0]
    res = client.post(
        f"/api/v1/matches/{m1['id']}/result",
        json={"home_score": 3, "away_score": 0, "version": m1["version"]},
        headers=org_headers,
    )
    assert res.status_code == 200

    after_match = client.get(f"/api/v1/tournaments/{tournament_id}/simulation")
    assert after_match.status_code == 200
    after_body = after_match.json()
    assert after_body["cached"] is False
    assert after_body["completed_matches"] == 1
    assert after_body["remaining_matches"] == 2
    assert len(after_body["history"]) == 2
    assert [pt["completed_matches"] for pt in after_body["history"]] == [0, 1]


def test_simulation_single_elimination_finished_and_metrics(client: TestClient) -> None:
    """Single elimination simulation finishes at 100% winner and Prometheus exposes metrics."""
    org_headers = _register_and_login(client, "sem_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "sem_cap@example.com", "strongpass1", "captain")
    tournament_id, _team_ids, bracket = _create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["North", "South"],
        "single_elimination",
    )

    final_match = bracket["rounds"][0]["matches"][0]
    res = client.post(
        f"/api/v1/matches/{final_match['id']}/result",
        json={"home_score": 2, "away_score": 0, "version": final_match["version"]},
        headers=org_headers,
    )
    assert res.status_code == 200

    # Empty POST body defaults to 10,000 iterations.
    finished_sim = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        headers=org_headers,
    )
    assert finished_sim.status_code == 200, finished_sim.text
    sim_body = finished_sim.json()
    assert sim_body["iterations"] == 10_000
    assert sim_body["remaining_matches"] == 0
    winner_id = final_match["home_team_id"]
    probs_map = {p["team_id"]: p["win_probability"] for p in sim_body["probabilities"]}
    assert probs_map[winner_id] == 100.0

    # Prometheus /metrics endpoint exposes HTTP, match-result, and simulation metrics.
    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    text = metrics_res.text
    assert "tourneyhub_http_requests_total" in text
    assert 'tourneyhub_matches_reported_total{action="report"} 1' in text
    assert 'tourneyhub_simulation_runs_total{format="single_elimination"} 1' in text
    assert "tourneyhub_simulation_duration_seconds_sum" in text


def test_simulation_rbac_and_validation_errors(client: TestClient) -> None:
    """Draft tournaments, ungenerated brackets, unauth POSTs, and invalid bounds are rejected."""
    org_headers = _register_and_login(client, "simv_org@example.com", "strongpass1", "organizer")

    draft = client.post(
        "/api/v1/tournaments",
        json={"name": "Draft Cup", "format": "round_robin"},
        headers=org_headers,
    )
    draft_id = draft.json()["id"]

    # Unauthenticated POST -> 401; spectator GET on draft -> 403.
    assert client.post(f"/api/v1/tournaments/{draft_id}/simulation").status_code == 401
    assert client.get(f"/api/v1/tournaments/{draft_id}/simulation").status_code == 403

    # Owner cannot simulate draft/registration tournament -> 400.
    assert (
        client.post(
            f"/api/v1/tournaments/{draft_id}/simulation",
            headers=org_headers,
        ).status_code
        == 400
    )

    # Iterations > 50,000 -> 422.
    assert (
        client.post(
            f"/api/v1/tournaments/{draft_id}/simulation",
            json={"iterations": 100_000},
            headers=org_headers,
        ).status_code
        == 422
    )
