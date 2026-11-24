"""Shared pytest fixtures and helpers for integration and regression suites."""

from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.infrastructure.database.models  # noqa: F401
from app.core.metrics import get_metrics
from app.infrastructure.cache.simulation_cache import get_simulation_cache
from app.infrastructure.database.base import Base
from app.infrastructure.database.session import get_db
from app.main import app


@pytest.fixture(autouse=True)
def _reset_caches_and_metrics() -> Generator[None, None, None]:
    """Reset in-memory simulation cache and Prometheus metrics before/after each test."""
    get_simulation_cache().clear()
    get_metrics().reset()
    yield
    get_simulation_cache().clear()
    get_metrics().reset()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated SQLite session per test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = session_local()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated test DB session."""

    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_user(
    client: TestClient,
    email: str,
    password: str = "strongpass1",
    role: str = "organizer",
):
    """Call the public registration endpoint and return the raw response."""
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "role": role},
    )


def register_and_login(
    client: TestClient,
    email: str,
    password: str = "strongpass1",
    role: str = "organizer",
) -> tuple[dict[str, Any], dict[str, str]]:
    """Register a user, log in, and return (user_dict, auth_headers)."""
    reg = register_user(client, email=email, password=password, role=role)
    assert reg.status_code == 201, reg.text

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    return reg.json(), {"Authorization": f"Bearer {token}"}


def create_seeded_tournament(
    client: TestClient,
    org_headers: dict[str, str],
    cap_headers: dict[str, str],
    team_names: list[str],
    *,
    name: str = "TourneyHub Cup",
    tournament_format: str = "round_robin",
    open_registration: bool = True,
    generate_bracket: bool = False,
) -> tuple[int, dict[str, int], dict[str, Any] | None]:
    """Create a tournament, optionally register teams and generate its bracket."""
    created = client.post(
        "/api/v1/tournaments",
        json={"name": name, "format": tournament_format},
        headers=org_headers,
    )
    assert created.status_code == 201, created.text
    tournament_id: int = created.json()["id"]

    team_ids: dict[str, int] = {}
    if open_registration:
        opened = client.patch(
            f"/api/v1/tournaments/{tournament_id}",
            json={"status": "registration"},
            headers=org_headers,
        )
        assert opened.status_code == 200, opened.text

        for team_name in team_names:
            reg = client.post(
                f"/api/v1/tournaments/{tournament_id}/teams",
                json={"name": team_name},
                headers=cap_headers,
            )
            assert reg.status_code == 201, reg.text
            team_ids[team_name] = reg.json()["id"]

    bracket: dict[str, Any] | None = None
    if generate_bracket:
        gen = client.post(
            f"/api/v1/tournaments/{tournament_id}/generate",
            headers=org_headers,
        )
        assert gen.status_code == 201, gen.text
        bracket = gen.json()

    return tournament_id, team_ids, bracket