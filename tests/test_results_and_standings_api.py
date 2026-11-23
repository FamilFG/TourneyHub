"""Self-contained API tests for match results, correction, standings, and bracket views."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.infrastructure.database.models
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import get_db
from app.main import app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Provide a TestClient backed by an isolated in-memory SQLite database."""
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


def _setup_seeded_tournament(
    client: TestClient,
    org_headers: dict[str, str],
    cap_headers: dict[str, str],
    team_names: list[str],
    tournament_format: str,
) -> tuple[int, dict[str, int], dict]:
    created = client.post(
        "/api/v1/tournaments",
        json={"name": f"{tournament_format} Cup", "format": tournament_format},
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


def test_round_robin_results_standings_and_correction(client: TestClient) -> None:
    """Full Round Robin flow: report results, draws, standings tie-break, and PATCH correction."""
    org_headers = _register_and_login(client, "rr_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "rr_cap@example.com", "strongpass1", "captain")
    tournament_id, team_ids, bracket = _setup_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Beta", "Gamma"],
        "round_robin",
    )

    matches = [m for r in bracket["rounds"] for m in r["matches"]]
    assert len(matches) == 3

    # Match 1: first team beats second 2-0 -> tournament transitions to in_progress.
    m1 = matches[0]
    r1 = client.post(
        f"/api/v1/matches/{m1['id']}/result",
        json={"home_score": 2, "away_score": 0, "version": m1["version"]},
        headers=org_headers,
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["tournament_status"] == "in_progress"
    assert r1.json()["match"]["version"] == 2
    assert r1.json()["match"]["winner_id"] == m1["home_team_id"]
    assert len(r1.json()["audit_log"]) >= 1

    # Match 2: draw 1-1 allowed in Round Robin.
    m2 = matches[1]
    r2 = client.post(
        f"/api/v1/matches/{m2['id']}/result",
        json={"home_score": 1, "away_score": 1, "version": m2["version"]},
        headers=org_headers,
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["match"]["winner_id"] is None
    assert r2.json()["tournament_status"] == "in_progress"

    # Match 3: walkover finishes the Round Robin tournament.
    m3 = matches[2]
    r3 = client.post(
        f"/api/v1/matches/{m3['id']}/result",
        json={
            "home_score": 0,
            "away_score": 0,
            "status": "walkover",
            "winner_id": m3["away_team_id"],
            "version": m3["version"],
        },
        headers=org_headers,
    )
    assert r3.status_code == 200, r3.text
    assert r3.json()["match"]["status"] == "walkover"
    assert r3.json()["tournament_status"] == "finished"

    # Public spectator reads standings without authentication.
    standings_res = client.get(f"/api/v1/tournaments/{tournament_id}/standings")
    assert standings_res.status_code == 200, standings_res.text
    standings = standings_res.json()
    assert len(standings) == 3
    assert [row["position"] for row in standings] == [1, 2, 3]
    assert all(row["team_name"] in team_ids for row in standings)

    # Correct Match 1 via PATCH so the away team wins 0-3 instead of home 2-0.
    corr = client.patch(
        f"/api/v1/matches/{m1['id']}/result",
        json={
            "home_score": 0,
            "away_score": 3,
            "reason": "Official score sheet typo",
            "version": 2,
        },
        headers=org_headers,
    )
    assert corr.status_code == 200, corr.text
    assert corr.json()["match"]["version"] == 3
    assert corr.json()["match"]["winner_id"] == m1["away_team_id"]
    assert corr.json()["tournament_status"] == "finished"
    assert any("Official score sheet typo" in log for log in corr.json()["audit_log"])

    updated_standings = client.get(f"/api/v1/tournaments/{tournament_id}/standings").json()
    away_row = next(r for r in updated_standings if r["team_id"] == m1["away_team_id"])
    assert away_row["goals_for"] >= 3


def test_single_elimination_progression_and_cascade_correction(client: TestClient) -> None:
    """Single elimination advances winners to Final and resets Final on SF correction."""
    org_headers = _register_and_login(client, "se_org@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "se_cap@example.com", "strongpass1", "captain")
    tournament_id, team_ids, _bracket = _setup_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["North", "South", "East", "West"],
        "single_elimination",
    )

    # Spectator can read full bracket structure.
    bracket_res = client.get(f"/api/v1/tournaments/{tournament_id}/bracket")
    assert bracket_res.status_code == 200
    rounds = bracket_res.json()["rounds"]
    assert len(rounds) == 2
    assert rounds[0]["name"] == "Semifinals"
    assert rounds[1]["name"] == "Final"

    sf1, sf2 = rounds[0]["matches"]
    final_match = rounds[1]["matches"][0]

    # Draws are forbidden in elimination matches.
    draw_err = client.post(
        f"/api/v1/matches/{sf1['id']}/result",
        json={"home_score": 2, "away_score": 2, "version": sf1["version"]},
        headers=org_headers,
    )
    assert draw_err.status_code == 400

    # Report SF1 (North beats South 2-1) and SF2 (East beats West 3-0).
    res_sf1 = client.post(
        f"/api/v1/matches/{sf1['id']}/result",
        json={"home_score": 2, "away_score": 1, "version": sf1["version"]},
        headers=org_headers,
    )
    assert res_sf1.status_code == 200
    assert any("Advanced winner" in log for log in res_sf1.json()["audit_log"])

    res_sf2 = client.post(
        f"/api/v1/matches/{sf2['id']}/result",
        json={"home_score": 3, "away_score": 0, "version": sf2["version"]},
        headers=org_headers,
    )
    assert res_sf2.status_code == 200

    # Reload Final and verify both finalists were populated.
    final_loaded = client.get(f"/api/v1/matches/{final_match['id']}").json()
    assert final_loaded["home_team_id"] == team_ids["North"]
    assert final_loaded["away_team_id"] == team_ids["East"]

    # Play Final (North beats East 1-0 -> tournament finished).
    res_final = client.post(
        f"/api/v1/matches/{final_match['id']}/result",
        json={"home_score": 1, "away_score": 0, "version": final_loaded["version"]},
        headers=org_headers,
    )
    assert res_final.status_code == 200
    assert res_final.json()["tournament_status"] == "finished"

    # Correct SF1 so South beats North 1-4 -> Final must reset and put South vs East.
    corr_sf1 = client.patch(
        f"/api/v1/matches/{sf1['id']}/result",
        json={
            "home_score": 1,
            "away_score": 4,
            "reason": "Video review reversed SF1 outcome",
            "version": 2,
        },
        headers=org_headers,
    )
    assert corr_sf1.status_code == 200, corr_sf1.text
    assert corr_sf1.json()["tournament_status"] == "in_progress"
    assert any("Reset downstream match" in log for log in corr_sf1.json()["audit_log"])

    reset_final = client.get(f"/api/v1/matches/{final_match['id']}").json()
    assert reset_final["status"] == "scheduled"
    assert reset_final["home_team_id"] == team_ids["South"]
    assert reset_final["away_team_id"] == team_ids["East"]
    assert reset_final["home_score"] is None
    assert reset_final["away_score"] is None
    assert reset_final["winner_id"] is None
    assert reset_final["version"] == 3


def test_optimistic_locking_rbac_and_validation_errors(client: TestClient) -> None:
    """Verify 409 optimistic locking, RBAC enforcement, walkover rules, and 403 draft reads."""
    org_headers = _register_and_login(client, "lock_org@example.com", "strongpass1", "organizer")
    other_org = _register_and_login(client, "lock_other@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "lock_cap@example.com", "strongpass1", "captain")

    # Draft tournament bracket/standings are hidden from spectators (403).
    draft = client.post(
        "/api/v1/tournaments",
        json={"name": "Hidden Cup", "format": "round_robin"},
        headers=org_headers,
    )
    draft_id = draft.json()["id"]
    assert client.get(f"/api/v1/tournaments/{draft_id}/bracket").status_code == 403
    assert client.get(f"/api/v1/tournaments/{draft_id}/standings").status_code == 403

    _tournament_id, _, bracket = _setup_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Red", "Blue"],
        "round_robin",
    )
    match = bracket["rounds"][0]["matches"][0]
    match_id = match["id"]

    # Unauthenticated / Captain / Other Organizer cannot submit or correct results.
    assert (
        client.post(
            f"/api/v1/matches/{match_id}/result",
            json={"home_score": 1, "away_score": 0},
        ).status_code
        == 401
    )
    assert (
        client.post(
            f"/api/v1/matches/{match_id}/result",
            json={"home_score": 1, "away_score": 0},
            headers=cap_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/matches/{match_id}/result",
            json={"home_score": 1, "away_score": 0},
            headers=other_org,
        ).status_code
        == 403
    )

    # Stale version on POST returns 409 Conflict.
    stale_post = client.post(
        f"/api/v1/matches/{match_id}/result",
        json={"home_score": 1, "away_score": 0, "version": 99},
        headers=org_headers,
    )
    assert stale_post.status_code == 409

    # Invalid walkover winner_id returns 400.
    bad_walkover = client.post(
        f"/api/v1/matches/{match_id}/result",
        json={"home_score": 0, "away_score": 0, "status": "walkover", "winner_id": 99999},
        headers=org_headers,
    )
    assert bad_walkover.status_code == 400

    # Valid POST succeeds and increments version from 1 -> 2.
    ok_post = client.post(
        f"/api/v1/matches/{match_id}/result",
        json={"home_score": 2, "away_score": 1, "version": 1},
        headers=org_headers,
    )
    assert ok_post.status_code == 200
    assert ok_post.json()["match"]["version"] == 2

    # Duplicate POST on an already-completed match returns 409.
    dup_post = client.post(
        f"/api/v1/matches/{match_id}/result",
        json={"home_score": 3, "away_score": 0, "version": 2},
        headers=org_headers,
    )
    assert dup_post.status_code == 409

    # Stale version (1 instead of 2) on PATCH returns 409 Conflict.
    stale_patch = client.patch(
        f"/api/v1/matches/{match_id}/result",
        json={"home_score": 0, "away_score": 1, "reason": "Late edit", "version": 1},
        headers=org_headers,
    )
    assert stale_patch.status_code == 409

    # Missing match returns 404.
    assert (
        client.post(
            "/api/v1/matches/9999/result",
            json={"home_score": 1, "away_score": 0},
            headers=org_headers,
        ).status_code
        == 404
    )
