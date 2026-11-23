"""Self-contained API tests for bracket generation and match endpoints."""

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
    """Register a user, log in, and return Authorization headers."""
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
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_tournament_with_teams(
    client: TestClient,
    org_headers: dict[str, str],
    cap_headers: dict[str, str],
    team_names: list[str],
    tournament_format: str = "round_robin",
    open_registration: bool = True,
) -> int:
    """Create a tournament, optionally open registration, and register teams."""
    created = client.post(
        "/api/v1/tournaments",
        json={"name": "Spring Cup", "format": tournament_format},
        headers=org_headers,
    )
    assert created.status_code == 201, created.text
    tournament_id = created.json()["id"]

    if open_registration:
        opened = client.patch(
            f"/api/v1/tournaments/{tournament_id}",
            json={"status": "registration"},
            headers=org_headers,
        )
        assert opened.status_code == 200, opened.text

        for name in team_names:
            reg = client.post(
                f"/api/v1/tournaments/{tournament_id}/teams",
                json={"name": name},
                headers=cap_headers,
            )
            assert reg.status_code == 201, reg.text

    return tournament_id


def test_generate_round_robin_even_teams_and_public_read(client: TestClient) -> None:
    """Organizer generates a 4-team Round Robin bracket and spectators read matches."""
    org_headers = _register_and_login(client, "org1@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "cap1@example.com", "strongpass1", "captain")
    tournament_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Beta", "Gamma", "Delta"],
    )

    generated = client.post(
        f"/api/v1/tournaments/{tournament_id}/generate",
        headers=org_headers,
    )
    assert generated.status_code == 201, generated.text
    body = generated.json()
    assert body["tournament_id"] == tournament_id
    assert body["format"] == "round_robin"
    assert body["status"] == "seeded"
    assert len(body["rounds"]) == 3

    all_matches = []
    for round_item in body["rounds"]:
        assert len(round_item["matches"]) == 2
        teams_in_round: list[int] = []
        for match in round_item["matches"]:
            teams_in_round.extend([match["home_team_id"], match["away_team_id"]])
            all_matches.append(match)
        assert len(teams_in_round) == len(set(teams_in_round))

    assert len(all_matches) == 6

    tournament_res = client.get(f"/api/v1/tournaments/{tournament_id}")
    assert tournament_res.status_code == 200
    assert tournament_res.json()["status"] == "seeded"

    public_matches = client.get(f"/api/v1/tournaments/{tournament_id}/matches")
    assert public_matches.status_code == 200
    assert len(public_matches.json()) == 6

    first_match_id = public_matches.json()[0]["id"]
    single_match = client.get(f"/api/v1/matches/{first_match_id}")
    assert single_match.status_code == 200
    assert single_match.json()["id"] == first_match_id
    assert single_match.json()["version"] == 1


def test_generate_round_robin_odd_teams_with_byes(client: TestClient) -> None:
    """Round Robin handles an odd number of teams cleanly with 1 bye per round."""
    org_headers = _register_and_login(client, "org2@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "cap2@example.com", "strongpass1", "captain")
    tournament_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        ["Team A", "Team B", "Team C"],
    )

    generated = client.post(
        f"/api/v1/tournaments/{tournament_id}/generate",
        headers=org_headers,
    )
    assert generated.status_code == 201, generated.text
    rounds = generated.json()["rounds"]
    assert len(rounds) == 3
    assert all(len(round_item["matches"]) == 1 for round_item in rounds)


def test_generate_bracket_permissions_and_edge_cases(client: TestClient) -> None:
    """RBAC, status checks, duplicate generation, and missing match handling."""
    org_headers = _register_and_login(client, "org3@example.com", "strongpass1", "organizer")
    other_org = _register_and_login(client, "other@example.com", "strongpass1", "organizer")
    cap_headers = _register_and_login(client, "cap3@example.com", "strongpass1", "captain")

    draft_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        [],
        open_registration=False,
    )
    assert client.post(f"/api/v1/tournaments/{draft_id}/generate").status_code == 401
    assert (
        client.post(f"/api/v1/tournaments/{draft_id}/generate", headers=cap_headers).status_code
        == 403
    )
    assert (
        client.post(f"/api/v1/tournaments/{draft_id}/generate", headers=other_org).status_code
        == 403
    )
    assert (
        client.post(f"/api/v1/tournaments/{draft_id}/generate", headers=org_headers).status_code
        == 400
    )
    assert client.post("/api/v1/tournaments/9999/generate", headers=org_headers).status_code == 404

    one_team_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        ["Solo FC"],
    )
    too_few = client.post(
        f"/api/v1/tournaments/{one_team_id}/generate",
        headers=org_headers,
    )
    assert too_few.status_code == 400

    valid_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        ["North", "South"],
    )
    first_gen = client.post(
        f"/api/v1/tournaments/{valid_id}/generate",
        headers=org_headers,
    )
    assert first_gen.status_code == 201
    dup_gen = client.post(
        f"/api/v1/tournaments/{valid_id}/generate",
        headers=org_headers,
    )
    assert dup_gen.status_code == 409

    single_elim_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        ["East", "West"],
        tournament_format="single_elimination",
    )
    single_elim_res = client.post(
        f"/api/v1/tournaments/{single_elim_id}/generate",
        headers=org_headers,
    )
    assert single_elim_res.status_code == 201

    double_elim_id = _create_tournament_with_teams(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Beta"],
        tournament_format="double_elimination",
    )
    double_elim_res = client.post(
        f"/api/v1/tournaments/{double_elim_id}/generate",
        headers=org_headers,
    )
    assert double_elim_res.status_code == 201
    assert len(double_elim_res.json()["rounds"]) >= 2

    assert client.get("/api/v1/matches/9999").status_code == 404
