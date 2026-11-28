"""API tests for form/what-if simulations, persistent audit logs, CSV export, and OpenAPI."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.infrastructure.database.models
from app.core.metrics import get_metrics
from app.core.version import APP_VERSION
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


def _create_generated_tournament(
    client: TestClient,
    org_headers: dict[str, str],
    cap_headers: dict[str, str],
    team_names: list[str],
    tournament_format: str = "round_robin",
    name: str = "Spring Showcase Cup",
) -> tuple[int, dict[str, int], dict]:
    created = client.post(
        "/api/v1/tournaments",
        json={"name": name, "format": tournament_format},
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
    for team_name in team_names:
        reg = client.post(
            f"/api/v1/tournaments/{tournament_id}/teams",
            json={"name": team_name},
            headers=cap_headers,
        )
        assert reg.status_code == 201, reg.text
        team_ids[team_name] = reg.json()["id"]

    gen = client.post(
        f"/api/v1/tournaments/{tournament_id}/generate",
        headers=org_headers,
    )
    assert gen.status_code == 201, gen.text
    return tournament_id, team_ids, gen.json()


def test_form_strength_mode_simulation_and_validation(client: TestClient) -> None:
    """Form-weighted simulation gives higher odds to dominant leaders vs equal mode."""
    org_headers = _register_and_login(client, "form_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "form_cap@example.com", "strongpass1", "captain")
    tournament_id, team_ids, bracket = _create_generated_tournament(
        client,
        org_headers,
        cap_headers,
        ["Sharks", "Bears", "Eagles", "Wolves"],
        tournament_format="round_robin",
    )

    sharks_id = team_ids["Sharks"]
    all_matches = [m for r in bracket["rounds"] for m in r["matches"]]

    # Give Sharks two dominant wins so form mode weights Sharks clearly higher.
    sharks_matches = [
        m
        for m in all_matches
        if sharks_id in (m["home_team_id"], m["away_team_id"])
    ][:2]
    for match in sharks_matches:
        home_win = match["home_team_id"] == sharks_id
        res = client.post(
            f"/api/v1/matches/{match['id']}/result",
            json={
                "home_score": 4 if home_win else 0,
                "away_score": 0 if home_win else 4,
                "version": match["version"],
            },
            headers=org_headers,
        )
        assert res.status_code == 200, res.text

    equal_res = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 800, "seed": 99, "strength_mode": "equal"},
        headers=org_headers,
    )
    assert equal_res.status_code == 200
    assert equal_res.json()["strength_mode"] == "equal"

    form_res = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 800, "seed": 99, "strength_mode": "form"},
        headers=org_headers,
    )
    assert form_res.status_code == 200
    form_body = form_res.json()
    assert form_body["strength_mode"] == "form"
    assert "Form-weighted" in form_body["assumptions"]

    equal_sharks = {p["team_id"]: p["win_probability"] for p in equal_res.json()["probabilities"]}[
        sharks_id
    ]
    form_sharks = {p["team_id"]: p["win_probability"] for p in form_body["probabilities"]}[
        sharks_id
    ]
    assert form_sharks > equal_sharks

    bad_mode = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 500, "strength_mode": "invalid"},
        headers=org_headers,
    )
    assert bad_mode.status_code == 422


def test_what_if_simulation_read_only_and_validation(client: TestClient) -> None:
    """What-if simulation works for spectators, leaves DB unchanged, and validates inputs."""
    org_headers = _register_and_login(client, "wi_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "wi_cap@example.com", "strongpass1", "captain")
    tournament_id, team_ids, bracket = _create_generated_tournament(
        client,
        org_headers,
        cap_headers,
        ["Apex", "Blade", "Crest", "Drift"],
        tournament_format="single_elimination",
    )

    sf1 = bracket["rounds"][0]["matches"][0]
    winner_team_id = sf1["home_team_id"]
    loser_team_id = sf1["away_team_id"]

    # Spectator (no Authorization header) runs read-only what-if simulation.
    what_if = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation/what-if",
        json={
            "hypothetical_results": [
                {"match_id": sf1["id"], "home_score": 3, "away_score": 0},
            ],
            "iterations": 400,
            "seed": 17,
        },
    )
    assert what_if.status_code == 200, what_if.text
    body = what_if.json()
    assert body["is_estimate"] is True
    assert len(body["applied_scenarios"]) == 1

    comparison = {row["team_id"]: row for row in body["comparison"]}
    assert comparison[loser_team_id]["scenario_probability"] == 0.0
    assert comparison[loser_team_id]["delta"] < 0.0
    assert comparison[winner_team_id]["delta"] > 0.0

    # Confirm DB match was NOT modified by what-if simulation.
    persisted_match = client.get(f"/api/v1/matches/{sf1['id']}").json()
    assert persisted_match["status"] == "scheduled"
    assert persisted_match["home_score"] is None
    assert persisted_match["version"] == 1

    # Single elimination rejects hypothetical draw (400).
    draw_res = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation/what-if",
        json={
            "hypothetical_results": [
                {"match_id": sf1["id"], "home_score": 1, "away_score": 1},
            ],
            "iterations": 200,
        },
    )
    assert draw_res.status_code == 400

    # Unknown match ID -> 404.
    missing_res = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation/what-if",
        json={
            "hypothetical_results": [
                {"match_id": 99999, "home_score": 1, "away_score": 0},
            ],
            "iterations": 200,
        },
    )
    assert missing_res.status_code == 404

    # Completed match cannot be used in what-if -> 400.
    real_res = client.post(
        f"/api/v1/matches/{sf1['id']}/result",
        json={"home_score": 2, "away_score": 0, "version": sf1["version"]},
        headers=org_headers,
    )
    assert real_res.status_code == 200
    already_done = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation/what-if",
        json={
            "hypothetical_results": [
                {"match_id": sf1["id"], "home_score": 0, "away_score": 1},
            ],
            "iterations": 200,
        },
    )
    assert already_done.status_code == 400
    assert set(team_ids.values()) == set(comparison.keys())


def test_persistent_audit_log_and_csv_export(client: TestClient) -> None:
    """Audit log persists bracket/result/correction events and CSV export downloads cleanly."""
    org_headers = _register_and_login(client, "aud_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "aud_cap@example.com", "strongpass1", "captain")

    # Draft tournament blocks spectator audit log and CSV export with 403.
    draft = client.post(
        "/api/v1/tournaments",
        json={"name": "Hidden Cup", "format": "round_robin"},
        headers=org_headers,
    ).json()
    assert client.get(f"/api/v1/tournaments/{draft['id']}/audit-log").status_code == 403
    assert client.get(f"/api/v1/tournaments/{draft['id']}/export").status_code == 403

    tournament_id, _, bracket = _create_generated_tournament(
        client,
        org_headers,
        cap_headers,
        ["Red", "Blue", "Green", "Gold"],
        tournament_format="single_elimination",
        name="Audit & Export Cup",
    )
    sf1, sf2 = bracket["rounds"][0]["matches"]
    final_match = bracket["rounds"][1]["matches"][0]

    assert (
        client.post(
            f"/api/v1/matches/{sf1['id']}/result",
            json={"home_score": 2, "away_score": 0, "version": sf1["version"]},
            headers=org_headers,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/matches/{sf2['id']}/result",
            json={"home_score": 1, "away_score": 0, "version": sf2["version"]},
            headers=org_headers,
        ).status_code
        == 200
    )
    loaded_final = client.get(f"/api/v1/matches/{final_match['id']}").json()
    assert (
        client.post(
            f"/api/v1/matches/{final_match['id']}/result",
            json={"home_score": 3, "away_score": 1, "version": loaded_final["version"]},
            headers=org_headers,
        ).status_code
        == 200
    )

    corr = client.patch(
        f"/api/v1/matches/{sf1['id']}/result",
        json={
            "home_score": 0,
            "away_score": 2,
            "reason": "Video review correction",
            "version": 2,
        },
        headers=org_headers,
    )
    assert corr.status_code == 200

    audit_res = client.get(f"/api/v1/tournaments/{tournament_id}/audit-log")
    assert audit_res.status_code == 200, audit_res.text
    entries = audit_res.json()
    actions = {entry["action"] for entry in entries}
    assert {"bracket_generated", "result_reported", "result_corrected"}.issubset(actions)
    assert any("Video review correction" in entry["message"] for entry in entries)
    assert any("Reset downstream match" in entry["message"] for entry in entries)

    standings_csv = client.get(
        f"/api/v1/tournaments/{tournament_id}/export?resource=standings"
    )
    assert standings_csv.status_code == 200
    assert standings_csv.headers["content-type"].startswith("text/csv")
    assert "attachment;" in standings_csv.headers["content-disposition"]
    assert "position,team_id,team_name,played" in standings_csv.text
    assert "Red" in standings_csv.text

    matches_csv = client.get(
        f"/api/v1/tournaments/{tournament_id}/export?resource=matches"
    )
    assert matches_csv.status_code == 200
    assert "round_number,round_name,match_id,home_team" in matches_csv.text
    assert "Final" in matches_csv.text


def test_openapi_metadata_updated(client: TestClient) -> None:
    """OpenAPI schema exposes enriched API version and tag metadata."""
    res = client.get("/openapi.json")
    assert res.status_code == 200
    spec = res.json()
    assert spec["info"]["version"] == APP_VERSION
    tag_names = {tag["name"] for tag in spec["tags"]}
    assert {"features", "tournaments", "simulations", "matches", "standings"}.issubset(
        tag_names
    )
