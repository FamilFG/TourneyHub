"""Integration tests for GET /api/v1/tournaments/{id}/snapshot."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.infrastructure.repositories.user_repository import UserRepository
from tests.conftest import create_seeded_tournament, register_and_login


def test_populated_round_robin_snapshot_export(client: TestClient) -> None:
    """Export full tournament JSON archive with teams, rounds, standings, and audit."""
    _, org_headers = register_and_login(
        client, email="snap_rr_org@example.com", role="organizer"
    )
    _, cap_headers = register_and_login(
        client, email="snap_rr_cap@example.com", role="captain"
    )

    tournament_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        team_names=["Alpha", "Beta", "Gamma"],
        name="Snapshot League",
        tournament_format="round_robin",
        open_registration=True,
        generate_bracket=True,
    )

    matches_res = client.get(f"/api/v1/tournaments/{tournament_id}/matches")
    assert matches_res.status_code == 200, matches_res.text
    matches = matches_res.json()
    assert len(matches) == 3

    report_res = client.post(
        f"/api/v1/matches/{matches[0]['id']}/result",
        json={"home_score": 2, "away_score": 0},
        headers=org_headers,
    )
    assert report_res.status_code == 200, report_res.text

    res = client.get(f"/api/v1/tournaments/{tournament_id}/snapshot")
    assert res.status_code == 200, res.text
    assert res.headers["content-type"].startswith("application/json")
    disposition = res.headers["content-disposition"]
    assert "attachment" in disposition
    assert f"tourneyhub-{tournament_id}-snapshot.json" in disposition

    body = res.json()
    assert body["tournament"]["id"] == tournament_id
    assert body["tournament"]["name"] == "Snapshot League"
    assert body["tournament"]["format"] == "round_robin"
    assert body["tournament"]["status"] == "in_progress"

    assert len(body["teams"]) == 3
    assert {team["name"] for team in body["teams"]} == {"Alpha", "Beta", "Gamma"}

    assert len(body["rounds"]) == 3
    assert sum(len(rnd["matches"]) for rnd in body["rounds"]) == 3

    assert len(body["standings"]) == 3
    leader = body["standings"][0]
    assert set(leader.keys()) == {
        "position",
        "team_id",
        "team_name",
        "played",
        "wins",
        "draws",
        "losses",
        "goals_for",
        "goals_against",
        "goal_difference",
        "points",
    }
    assert leader["position"] == 1
    assert leader["team_name"] is not None
    assert leader["played"] == 1
    assert leader["wins"] == 1
    assert leader["draws"] == 0
    assert leader["losses"] == 0
    assert leader["goals_for"] == 2
    assert leader["goals_against"] == 0
    assert leader["goal_difference"] == 2
    assert leader["points"] == 3

    assert body["audit_log_count"] >= 1


def test_pre_bracket_open_tournament_snapshot(client: TestClient) -> None:
    """Return empty rounds and standings cleanly before bracket generation."""
    _, org_headers = register_and_login(
        client, email="snap_pre_org@example.com", role="organizer"
    )
    _, cap_headers = register_and_login(
        client, email="snap_pre_cap@example.com", role="captain"
    )

    tournament_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        team_names=["Alpha", "Beta"],
        name="Pre-Bracket Snapshot",
        open_registration=True,
        generate_bracket=False,
    )

    res = client.get(f"/api/v1/tournaments/{tournament_id}/snapshot")
    assert res.status_code == 200, res.text
    assert res.headers["content-type"].startswith("application/json")
    assert (
        f"tourneyhub-{tournament_id}-snapshot.json"
        in res.headers["content-disposition"]
    )

    body = res.json()
    assert body["tournament"]["status"] == "registration"
    assert len(body["teams"]) == 2
    assert body["rounds"] == []
    assert body["standings"] == []
    assert body["audit_log_count"] == 0


def test_snapshot_draft_visibility_and_not_found(
    client: TestClient,
    db_session: Session,
) -> None:
    """Enforce 403 on draft snapshots for non-owners/anon and 404 when missing."""
    _, owner_headers = register_and_login(
        client, email="snap_draft_owner@example.com", role="organizer"
    )
    _, other_headers = register_and_login(
        client, email="snap_draft_other@example.com", role="organizer"
    )

    UserRepository(db_session).create(
        email="snap_draft_admin@example.com",
        password_hash=hash_password("strongpass1"),
        role="admin",
    )
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "snap_draft_admin@example.com", "password": "strongpass1"},
    )
    assert admin_login.status_code == 200, admin_login.text
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    tournament_id, _, _ = create_seeded_tournament(
        client,
        owner_headers,
        other_headers,
        team_names=[],
        name="Private Snapshot Draft",
        open_registration=False,
    )

    # Anonymous and another organizer cannot export a private draft snapshot.
    assert (
        client.get(f"/api/v1/tournaments/{tournament_id}/snapshot").status_code == 403
    )
    assert (
        client.get(
            f"/api/v1/tournaments/{tournament_id}/snapshot",
            headers=other_headers,
        ).status_code
        == 403
    )

    # Owner and admin can export the private draft snapshot.
    owner_res = client.get(
        f"/api/v1/tournaments/{tournament_id}/snapshot",
        headers=owner_headers,
    )
    assert owner_res.status_code == 200, owner_res.text
    owner_body = owner_res.json()
    assert owner_body["tournament"]["status"] == "draft"
    assert owner_body["rounds"] == []

    admin_res = client.get(
        f"/api/v1/tournaments/{tournament_id}/snapshot",
        headers=admin_headers,
    )
    assert admin_res.status_code == 200, admin_res.text
    assert admin_res.json()["tournament"]["id"] == tournament_id

    # Nonexistent tournament returns 404.
    assert client.get("/api/v1/tournaments/999999/snapshot").status_code == 404
