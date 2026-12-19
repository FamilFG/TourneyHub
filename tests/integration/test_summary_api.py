"""Integration tests for GET /api/v1/tournaments/{id}/summary."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.infrastructure.repositories.user_repository import UserRepository
from tests.conftest import create_seeded_tournament, register_and_login


def test_pre_bracket_tournament_summary(client: TestClient) -> None:
    """Return zeroed match metrics and no leader before a bracket is generated."""
    _, org_headers = register_and_login(
        client, email="sum_pre_org@example.com", role="organizer"
    )
    _, cap_headers = register_and_login(
        client, email="sum_pre_cap@example.com", role="captain"
    )

    tournament_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        team_names=["Alpha", "Beta", "Gamma"],
        name="Pre-Bracket Cup",
        open_registration=True,
        generate_bracket=False,
    )

    res = client.get(f"/api/v1/tournaments/{tournament_id}/summary")
    assert res.status_code == 200, res.text
    assert res.json() == {
        "tournament_id": tournament_id,
        "tournament_name": "Pre-Bracket Cup",
        "format": "round_robin",
        "status": "registration",
        "total_teams": 3,
        "total_matches": 0,
        "completed_matches": 0,
        "remaining_matches": 0,
        "completion_pct": 0.0,
        "total_goals": 0,
        "avg_goals_per_match": 0.0,
        "walkover_count": 0,
        "leader_team_name": None,
        "leader_points": None,
    }


def test_round_robin_active_and_finished_summary_with_walkover(
    client: TestClient,
) -> None:
    """Aggregate progress, goals, walkovers, and leader accurately."""
    _, org_headers = register_and_login(
        client, email="sum_rr_org@example.com", role="organizer"
    )
    _, cap_headers = register_and_login(
        client, email="sum_rr_cap@example.com", role="captain"
    )

    tournament_id, team_ids, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        team_names=["Alpha", "Beta", "Gamma"],
        name="Summary League",
        tournament_format="round_robin",
        open_registration=True,
        generate_bracket=True,
    )

    matches_res = client.get(f"/api/v1/tournaments/{tournament_id}/matches")
    assert matches_res.status_code == 200, matches_res.text
    matches = matches_res.json()
    assert len(matches) == 3

    alpha_id = team_ids["Alpha"]
    alpha_matches = [
        m for m in matches if alpha_id in (m["home_team_id"], m["away_team_id"])
    ]
    other_match = next(
        m for m in matches if alpha_id not in (m["home_team_id"], m["away_team_id"])
    )
    assert len(alpha_matches) == 2

    # Report first Alpha match as a normal 3-1 win.
    first_match = alpha_matches[0]
    first_payload = (
        {"home_score": 3, "away_score": 1}
        if first_match["home_team_id"] == alpha_id
        else {"home_score": 1, "away_score": 3}
    )
    r1 = client.post(
        f"/api/v1/matches/{first_match['id']}/result",
        json=first_payload,
        headers=org_headers,
    )
    assert r1.status_code == 200, r1.text

    # Report second Alpha match as a 3-0 walkover win.
    second_match = alpha_matches[1]
    second_payload = (
        {
            "home_score": 3,
            "away_score": 0,
            "status": "walkover",
            "winner_id": alpha_id,
        }
        if second_match["home_team_id"] == alpha_id
        else {
            "home_score": 0,
            "away_score": 3,
            "status": "walkover",
            "winner_id": alpha_id,
        }
    )
    r2 = client.post(
        f"/api/v1/matches/{second_match['id']}/result",
        json=second_payload,
        headers=org_headers,
    )
    assert r2.status_code == 200, r2.text

    active_res = client.get(f"/api/v1/tournaments/{tournament_id}/summary")
    assert active_res.status_code == 200, active_res.text
    assert active_res.json() == {
        "tournament_id": tournament_id,
        "tournament_name": "Summary League",
        "format": "round_robin",
        "status": "in_progress",
        "total_teams": 3,
        "total_matches": 3,
        "completed_matches": 2,
        "remaining_matches": 1,
        "completion_pct": 66.7,
        "total_goals": 7,
        "avg_goals_per_match": 3.5,
        "walkover_count": 1,
        "leader_team_name": "Alpha",
        "leader_points": 6,
    }

    # Finish the remaining match with a 1-1 draw.
    r3 = client.post(
        f"/api/v1/matches/{other_match['id']}/result",
        json={"home_score": 1, "away_score": 1},
        headers=org_headers,
    )
    assert r3.status_code == 200, r3.text

    finished_res = client.get(f"/api/v1/tournaments/{tournament_id}/summary")
    assert finished_res.status_code == 200, finished_res.text
    assert finished_res.json() == {
        "tournament_id": tournament_id,
        "tournament_name": "Summary League",
        "format": "round_robin",
        "status": "finished",
        "total_teams": 3,
        "total_matches": 3,
        "completed_matches": 3,
        "remaining_matches": 0,
        "completion_pct": 100.0,
        "total_goals": 9,
        "avg_goals_per_match": 3.0,
        "walkover_count": 1,
        "leader_team_name": "Alpha",
        "leader_points": 6,
    }


def test_single_elimination_summary_excludes_automatic_byes(
    client: TestClient,
) -> None:
    """Exclude automatic bye matches from knockout summary totals."""
    _, org_headers = register_and_login(
        client, email="sum_se_org@example.com", role="organizer"
    )
    _, cap_headers = register_and_login(
        client, email="sum_se_cap@example.com", role="captain"
    )

    tournament_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        team_names=["Alpha", "Beta", "Gamma"],
        name="Knockout Summary Cup",
        tournament_format="single_elimination",
        open_registration=True,
        generate_bracket=True,
    )

    res = client.get(f"/api/v1/tournaments/{tournament_id}/summary")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total_teams"] == 3
    assert data["total_matches"] == 2
    assert data["completed_matches"] == 0
    assert data["remaining_matches"] == 2
    assert data["completion_pct"] == 0.0
    assert data["total_goals"] == 0
    assert data["avg_goals_per_match"] == 0.0
    assert data["walkover_count"] == 0


def test_summary_draft_visibility_and_not_found(
    client: TestClient,
    db_session: Session,
) -> None:
    """Enforce 403 on draft summaries for non-owners/anon and 404 when missing."""
    _, owner_headers = register_and_login(
        client, email="sum_draft_owner@example.com", role="organizer"
    )
    _, other_headers = register_and_login(
        client, email="sum_draft_other@example.com", role="organizer"
    )

    UserRepository(db_session).create(
        email="sum_draft_admin@example.com",
        password_hash=hash_password("strongpass1"),
        role="admin",
    )
    admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sum_draft_admin@example.com", "password": "strongpass1"},
    )
    assert admin_login.status_code == 200, admin_login.text
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    tournament_id, _, _ = create_seeded_tournament(
        client,
        owner_headers,
        other_headers,
        team_names=[],
        name="Private Draft Cup",
        open_registration=False,
    )

    # Anonymous and another organizer cannot read a private draft summary.
    assert client.get(f"/api/v1/tournaments/{tournament_id}/summary").status_code == 403
    assert (
        client.get(
            f"/api/v1/tournaments/{tournament_id}/summary",
            headers=other_headers,
        ).status_code
        == 403
    )

    # Owner and admin can read the private draft summary.
    owner_res = client.get(
        f"/api/v1/tournaments/{tournament_id}/summary",
        headers=owner_headers,
    )
    assert owner_res.status_code == 200, owner_res.text
    owner_data = owner_res.json()
    assert owner_data["status"] == "draft"
    assert owner_data["total_matches"] == 0
    assert owner_data["completion_pct"] == 0.0
    assert owner_data["leader_team_name"] is None
    assert owner_data["leader_points"] is None

    admin_res = client.get(
        f"/api/v1/tournaments/{tournament_id}/summary",
        headers=admin_headers,
    )
    assert admin_res.status_code == 200, admin_res.text
    assert admin_res.json()["tournament_id"] == tournament_id
    assert admin_res.json()["status"] == "draft"

    # Nonexistent tournament returns 404.
    assert client.get("/api/v1/tournaments/999999/summary").status_code == 404
