"""Regression tests covering security hardening, lifecycle guards, and business edge cases."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.endpoints import teams as teams_endpoint
from app.core.config import DEFAULT_INSECURE_SECRET_KEY, Settings
from app.core.security import hash_password, verify_password
from app.infrastructure.database.models.audit_log_model import AuditLogModel
from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.database.models.user_model import UserModel
from tests.conftest import create_seeded_tournament, register_and_login, register_user


def test_manual_tournament_status_bypass_and_locked_edit_rejected(
    client: TestClient,
) -> None:
    """Manual PATCH cannot jump to seeded/in_progress/finished or edit finished tournaments."""
    _, org_headers = register_and_login(client, "sm_org@example.com", role="organizer")
    _, cap_headers = register_and_login(client, "sm_cap@example.com", role="captain")

    tid, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        [],
        name="State Guard Cup",
        open_registration=False,
    )

    for forbidden_status in ("seeded", "in_progress", "finished"):
        res = client.patch(
            f"/api/v1/tournaments/{tid}",
            json={"status": forbidden_status},
            headers=org_headers,
        )
        assert res.status_code == 400

    assert (
        client.patch(
            f"/api/v1/tournaments/{tid}",
            json={"status": "registration"},
            headers=org_headers,
        ).status_code
        == 200
    )

    for forbidden_status in ("seeded", "in_progress", "finished"):
        res = client.patch(
            f"/api/v1/tournaments/{tid}",
            json={"status": forbidden_status},
            headers=org_headers,
        )
        assert res.status_code == 400

    assert client.post(f"/api/v1/tournaments/{tid}/cancel", headers=org_headers).status_code == 200
    locked_edit = client.patch(
        f"/api/v1/tournaments/{tid}",
        json={"name": "Renamed Cancelled Cup"},
        headers=org_headers,
    )
    assert locked_edit.status_code == 400


def test_delete_tournament_allowed_only_for_draft_and_cancelled(
    client: TestClient,
    db_session: Session,
) -> None:
    """DELETE /tournaments/{id} works for draft/cancelled, cleans audit logs, and blocks active."""
    _, org_headers = register_and_login(client, "del_org@example.com", role="organizer")
    _, cap_headers = register_and_login(client, "del_cap@example.com", role="captain")

    draft_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        [],
        name="Draft To Delete",
        open_registration=False,
    )
    assert client.delete(f"/api/v1/tournaments/{draft_id}", headers=org_headers).status_code == 204
    assert client.get(f"/api/v1/tournaments/{draft_id}", headers=org_headers).status_code == 404

    active_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Beta"],
        name="Active To Cancel Then Delete",
        generate_bracket=True,
    )
    blocked = client.delete(f"/api/v1/tournaments/{active_id}", headers=org_headers)
    assert blocked.status_code == 400

    assert client.post(f"/api/v1/tournaments/{active_id}/cancel", headers=org_headers).status_code == 200
    assert client.delete(f"/api/v1/tournaments/{active_id}", headers=org_headers).status_code == 204

    remaining_logs = list(
        db_session.scalars(
            select(AuditLogModel).where(AuditLogModel.tournament_id == active_id)
        )
    )
    assert remaining_logs == []


def test_team_rename_duplicates_locked_tournament_withdrawal_and_capacity(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Block duplicate team renames (409), locked renames (400), enforce capacity & withdrawal."""
    _, org_headers = register_and_login(client, "tbugs_org@example.com", role="organizer")
    _, cap1_headers = register_and_login(client, "tbugs_cap1@example.com", role="captain")
    _, cap2_headers = register_and_login(client, "tbugs_cap2@example.com", role="captain")

    tid, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap1_headers,
        ["Alpha"],
        name="Team Validation Cup",
        open_registration=True,
    )
    team2_res = client.post(
        f"/api/v1/tournaments/{tid}/teams",
        json={"name": "Bravo"},
        headers=cap2_headers,
    )
    assert team2_res.status_code == 201
    bravo_id = team2_res.json()["id"]

    dup_rename = client.patch(
        f"/api/v1/teams/{bravo_id}",
        json={"name": "alpha"},
        headers=cap2_headers,
    )
    assert dup_rename.status_code == 409

    monkeypatch.setattr(teams_endpoint, "MAX_TEAMS_PER_TOURNAMENT", 2)
    cap_res = client.post(
        f"/api/v1/tournaments/{tid}/teams",
        json={"name": "Charlie"},
        headers=cap1_headers,
    )
    assert cap_res.status_code == 400

    # Captain 1 cannot withdraw Captain 2's team (403); Captain 2 can (204).
    assert (
        client.delete(
            f"/api/v1/tournaments/{tid}/teams/{bravo_id}",
            headers=cap1_headers,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/tournaments/{tid}/teams/{bravo_id}",
            headers=cap2_headers,
        ).status_code
        == 204
    )

    # Re-register Bravo, generate bracket, complete tournament -> rename & withdrawal blocked.
    bravo2_id = client.post(
        f"/api/v1/tournaments/{tid}/teams",
        json={"name": "Bravo"},
        headers=cap2_headers,
    ).json()["id"]
    bracket = client.post(f"/api/v1/tournaments/{tid}/generate", headers=org_headers).json()
    assert (
        client.delete(
            f"/api/v1/tournaments/{tid}/teams/{bravo2_id}",
            headers=cap2_headers,
        ).status_code
        == 400
    )

    match = bracket["rounds"][0]["matches"][0]
    assert (
        client.post(
            f"/api/v1/matches/{match['id']}/result",
            json={"home_score": 2, "away_score": 1, "version": match["version"]},
            headers=org_headers,
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/v1/teams/{bravo2_id}",
            json={"name": "Bravo Post Finish"},
            headers=cap2_headers,
        ).status_code
        == 400
    )


def test_get_team_respects_draft_visibility(client: TestClient, db_session: Session) -> None:
    """GET /teams/{id} hides teams belonging only to private draft tournaments."""
    org_user, org_headers = register_and_login(client, "draft_t_org@example.com", role="organizer")
    cap_user, cap_headers = register_and_login(client, "draft_t_cap@example.com", role="captain")

    tournament = TournamentModel(
        name="Secret Draft Event",
        format="round_robin",
        status="draft",
        organizer_id=org_user["id"],
    )
    team = TeamModel(name="Hidden Roster", captain_id=cap_user["id"])
    tournament.teams.append(team)
    db_session.add(tournament)
    db_session.commit()
    db_session.refresh(team)

    assert client.get(f"/api/v1/teams/{team.id}").status_code == 403
    assert client.get(f"/api/v1/teams/{team.id}", headers=cap_headers).status_code == 403
    assert client.get(f"/api/v1/teams/{team.id}", headers=org_headers).status_code == 200


def test_whitespace_names_and_bcrypt_72_byte_passwords_return_422(
    client: TestClient,
) -> None:
    """Blank names and >72 UTF-8 byte passwords fail cleanly with 422 instead of 500."""
    _, org_headers = register_and_login(client, "ws_org@example.com", role="organizer")
    _, cap_headers = register_and_login(client, "ws_cap@example.com", role="captain")

    assert (
        client.post(
            "/api/v1/tournaments",
            json={"name": "   ", "format": "round_robin"},
            headers=org_headers,
        ).status_code
        == 422
    )

    tid, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        [],
        name="Valid Cup",
        open_registration=True,
    )
    assert (
        client.post(
            f"/api/v1/tournaments/{tid}/teams",
            json={"name": "  "},
            headers=cap_headers,
        ).status_code
        == 422
    )

    long_ascii = "a" * 73
    long_cyrillic = "д" * 40  # 80 UTF-8 bytes despite 40 chars
    for oversized_value in (long_ascii, long_cyrillic):
        assert register_user(client, "pw_ascii@example.com", password=oversized_value).status_code == 422
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"email": "ws_org@example.com", "password": oversized_value},  # ggignore
            ).status_code
            == 422
        )
        assert (
            client.patch(
                "/api/v1/users/me",
                json={"password": oversized_value},  # ggignore
                headers=org_headers,
            ).status_code
            == 422
        )

    assert verify_password(long_ascii, "not-a-valid-bcrypt-hash") is False


def test_production_secret_key_guard_enforced() -> None:
    """Production environment refuses default or short SECRET_KEY on startup."""
    insecure_default = Settings(
        _env_file=None,
        environment="production",
        secret_key=DEFAULT_INSECURE_SECRET_KEY,
    )
    with pytest.raises(RuntimeError, match="Insecure SECRET_KEY"):
        insecure_default.validate_production_security()

    too_short = Settings(_env_file=None, environment="production", secret_key="short-secret")
    with pytest.raises(RuntimeError, match="Insecure SECRET_KEY"):
        too_short.validate_production_security()

    strong = Settings(
        _env_file=None,
        environment="production",
        secret_key="local-test-placeholder-" * 2,
    )
    strong.validate_production_security()


def test_jwt_revoked_on_password_change_and_public_routes_tolerate_stale_token(
    client: TestClient,
) -> None:
    """Changing password invalidates prior JWTs (401), while public routes still load (200)."""
    _, headers = register_and_login(client, "pw_rotate@example.com", password="oldpassword1")
    old_token = headers["Authorization"].split()[1]

    changed = client.patch(
        "/api/v1/users/me",
        json={"password": "newpassword1"},
        headers=headers,
    )
    assert changed.status_code == 200

    # Protected route rejects revoked token.
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_token}"}).status_code
        == 401
    )

    # Public spectator routes silently downgrade stale/invalid Bearer tokens to anonymous.
    assert (
        client.get(
            "/api/v1/tournaments",
            headers={"Authorization": f"Bearer {old_token}"},
        ).status_code
        == 200
    )

    # Logging in with new password yields a working fresh token.
    fresh = client.post(
        "/api/v1/auth/login",
        json={"email": "pw_rotate@example.com", "password": "newpassword1"},
    )
    assert fresh.status_code == 200
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {fresh.json()['access_token']}"},
        ).status_code
        == 200
    )


def test_anonymous_what_if_cap_and_csv_formula_sanitization_and_readonly_standings(
    client: TestClient,
) -> None:
    """Enforce anonymous what-if cap, neutralize CSV formulas, and keep GET standings read-only."""
    _, org_headers = register_and_login(client, "sec_org@example.com", role="organizer")
    _, cap_headers = register_and_login(client, "sec_cap@example.com", role="captain")

    tid, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["=HYPERLINK(\"http://evil\",\"Click\")"],
        name="Security & CSV Cup",
        open_registration=True,
    )

    # Read-only standings during registration must not freeze at 1 team.
    first_standings = client.get(f"/api/v1/tournaments/{tid}/standings")
    assert first_standings.status_code == 200
    assert len(first_standings.json()) == 1

    assert (
        client.post(
            f"/api/v1/tournaments/{tid}/teams",
            json={"name": "@SUM(1,2)"},
            headers=cap_headers,
        ).status_code
        == 201
    )
    second_standings = client.get(f"/api/v1/tournaments/{tid}/standings")
    assert second_standings.status_code == 200
    assert len(second_standings.json()) == 2

    bracket = client.post(f"/api/v1/tournaments/{tid}/generate", headers=org_headers).json()
    match = bracket["rounds"][0]["matches"][0]

    # Contradictory walkover score rejected cleanly via API (400).
    bad_wo = client.post(
        f"/api/v1/matches/{match['id']}/result",
        json={
            "home_score": 0,
            "away_score": 5,
            "status": "walkover",
            "winner_id": match["home_team_id"],
            "version": match["version"],
        },
        headers=org_headers,
    )
    assert bad_wo.status_code == 400

    # Anonymous what-if capped at 10,000 iterations.
    too_big = client.post(
        f"/api/v1/tournaments/{tid}/simulation/what-if",
        json={
            "hypothetical_results": [{"match_id": match["id"], "home_score": 2, "away_score": 1}],
            "iterations": 50_000,
        },
    )
    assert too_big.status_code == 400

    ok_what_if = client.post(
        f"/api/v1/tournaments/{tid}/simulation/what-if",
        json={
            "hypothetical_results": [{"match_id": match["id"], "home_score": 2, "away_score": 1}],
            "iterations": 200,
            "seed": 42,
        },
    )
    assert ok_what_if.status_code == 200

    # CSV exports prefix spreadsheet formula triggers with an apostrophe.
    standings_csv = client.get(f"/api/v1/tournaments/{tid}/export?resource=standings")
    assert standings_csv.status_code == 200
    assert "'=HYPERLINK" in standings_csv.text
    assert "'@SUM(1,2)" in standings_csv.text

    matches_csv = client.get(f"/api/v1/tournaments/{tid}/export?resource=matches")
    assert matches_csv.status_code == 200
    assert "'=HYPERLINK" in matches_csv.text


def test_start_match_live_endpoint_and_pagination(
    client: TestClient,
    db_session: Session,
) -> None:
    """POST /matches/{id}/start transitions scheduled -> live and pagination params work."""
    admin_user = UserModel(
        email="pg_admin@example.com",
        password_hash=hash_password("strongpass1"),
        role="admin",
    )
    db_session.add(admin_user)
    db_session.commit()
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": "pg_admin@example.com", "password": "strongpass1"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    _, org_headers = register_and_login(client, "pg_org@example.com", role="organizer")
    _, cap_headers = register_and_login(client, "pg_cap@example.com", role="captain")

    tid, _, bracket = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Live Home", "Live Away"],
        name="Live Transition Cup",
        generate_bracket=True,
    )
    assert bracket is not None
    match = bracket["rounds"][0]["matches"][0]

    started = client.post(f"/api/v1/matches/{match['id']}/start", headers=org_headers)
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "live"
    assert started.json()["version"] == match["version"] + 1

    t_res = client.get(f"/api/v1/tournaments/{tid}").json()
    assert t_res["status"] == "in_progress"

    # Starting an already live match fails (400); reporting final result succeeds (200).
    assert client.post(f"/api/v1/matches/{match['id']}/start", headers=org_headers).status_code == 400
    finished = client.post(
        f"/api/v1/matches/{match['id']}/result",
        json={"home_score": 2, "away_score": 1, "version": started.json()["version"]},
        headers=org_headers,
    )
    assert finished.status_code == 200, finished.text
    assert finished.json()["tournament_status"] == "finished"

    # Pagination limit/offset works on tournaments and admin users.
    paged_users = client.get("/api/v1/admin/users?limit=2&offset=1", headers=admin_headers)
    assert paged_users.status_code == 200
    assert len(paged_users.json()) == 2

    paged_tournaments = client.get("/api/v1/tournaments?limit=1&offset=0")
    assert paged_tournaments.status_code == 200
    assert len(paged_tournaments.json()) == 1
