"""Self-contained API tests for auth, RBAC, tournaments, and team registration."""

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


def test_health_endpoint(client: TestClient) -> None:
    """Health check returns 200 OK."""
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_auth_and_profile_flow(client: TestClient) -> None:
    """Registration, duplicate conflict, login, profile, and admin protection."""
    headers = _register_and_login(client, "org@example.com", "strongpass1", "organizer")

    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "ORG@example.com", "password": "strongpass1", "role": "organizer"},
    )
    assert dup.status_code == 409

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "org@example.com"
    assert me.json()["role"] == "organizer"

    user_me = client.get("/api/v1/users/me", headers=headers)
    assert user_me.status_code == 200

    admin_list = client.get("/api/v1/admin/users", headers=headers)
    assert admin_list.status_code == 403


def test_tournament_and_team_registration_flow(client: TestClient) -> None:
    """End-to-end tournament lifecycle, visibility, RBAC, and team registration."""
    org_headers = _register_and_login(
        client,
        "organizer@example.com",
        "strongpass1",
        "organizer",
    )
    cap_headers = _register_and_login(
        client,
        "captain@example.com",
        "strongpass1",
        "captain",
    )

    # Captain cannot create tournaments
    forbidden = client.post(
        "/api/v1/tournaments",
        json={"name": "Spring Cup", "format": "round_robin"},
        headers=cap_headers,
    )
    assert forbidden.status_code == 403

    # Organizer creates draft tournament
    created = client.post(
        "/api/v1/tournaments",
        json={"name": "Spring Cup", "description": "Uni cup", "format": "round_robin"},
        headers=org_headers,
    )
    assert created.status_code == 201
    tournament_id = created.json()["id"]
    assert created.json()["status"] == "draft"

    # Spectator cannot see draft tournament
    assert client.get("/api/v1/tournaments").json() == []
    assert client.get(f"/api/v1/tournaments/{tournament_id}").status_code == 403

    # Captain cannot register before registration opens
    closed = client.post(
        f"/api/v1/tournaments/{tournament_id}/teams",
        json={"name": "FC Tigers"},
        headers=cap_headers,
    )
    assert closed.status_code == 400

    # Open registration; invalid jump to finished fails
    opened = client.patch(
        f"/api/v1/tournaments/{tournament_id}",
        json={"status": "registration"},
        headers=org_headers,
    )
    assert opened.status_code == 200
    assert opened.json()["status"] == "registration"

    bad_jump = client.patch(
        f"/api/v1/tournaments/{tournament_id}",
        json={"status": "finished"},
        headers=org_headers,
    )
    assert bad_jump.status_code == 400

    # Captain registers a team; duplicate name is rejected with 409
    team_res = client.post(
        f"/api/v1/tournaments/{tournament_id}/teams",
        json={"name": "FC Tigers"},
        headers=cap_headers,
    )
    assert team_res.status_code == 201
    team_id = team_res.json()["id"]

    dup_team = client.post(
        f"/api/v1/tournaments/{tournament_id}/teams",
        json={"name": "fc tigers"},
        headers=cap_headers,
    )
    assert dup_team.status_code == 409

    # Spectator can view open tournament and its teams
    public_list = client.get("/api/v1/tournaments")
    assert public_list.status_code == 200
    assert len(public_list.json()) == 1

    teams_res = client.get(f"/api/v1/tournaments/{tournament_id}/teams")
    assert teams_res.status_code == 200
    assert [t["name"] for t in teams_res.json()] == ["FC Tigers"]

    # Captain updates own team; organizer cannot update captain's team
    forbidden_team_patch = client.patch(
        f"/api/v1/teams/{team_id}",
        json={"name": "Hacked"},
        headers=org_headers,
    )
    assert forbidden_team_patch.status_code == 403

    updated_team = client.patch(
        f"/api/v1/teams/{team_id}",
        json={"name": "FC Lions"},
        headers=cap_headers,
    )
    assert updated_team.status_code == 200
    assert updated_team.json()["name"] == "FC Lions"

    # Organizer cancels tournament
    cancelled = client.post(
        f"/api/v1/tournaments/{tournament_id}/cancel",
        headers=org_headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_cors_preflight_allows_react_frontend(client: TestClient) -> None:
    """CORS preflight requests from local React/Vite origins are permitted."""
    res = client.options(
        "/api/v1/tournaments",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "http://localhost:5173"
