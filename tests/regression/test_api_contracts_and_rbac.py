"""Regression tests for API observability headers, 404 contracts, and RBAC guards."""

from fastapi.testclient import TestClient

from app.core.version import APP_VERSION
from tests.conftest import register_and_login


def test_observability_headers_and_request_id_echo(client: TestClient) -> None:
    """Attach correlation, release channel, and app version headers on API responses."""
    for path in ("/api/v1/features", "/api/v1/tournaments"):
        res = client.get(path)
        assert res.status_code == 200, res.text
        assert res.headers.get("X-Request-ID")
        assert res.headers.get("X-Release-Channel")
        assert res.headers.get("X-App-Version") == APP_VERSION

        echoed = client.get(path, headers={"X-Request-ID": "trace-abc-123"})
        assert echoed.status_code == 200, echoed.text
        assert echoed.headers.get("X-Request-ID") == "trace-abc-123"
        assert echoed.headers.get("X-Release-Channel")
        assert echoed.headers.get("X-App-Version") == APP_VERSION


def test_unknown_routes_and_resources_return_json_404(client: TestClient) -> None:
    """Return structured JSON 404 responses for unknown routes and missing IDs."""
    for path in ("/api/v1/does-not-exist", "/api/v1/tournaments/999999"):
        res = client.get(path)
        assert res.status_code == 404, res.text
        assert res.headers["content-type"].startswith("application/json")
        body = res.json()
        assert isinstance(body, dict)
        assert "detail" in body


def test_rbac_boundaries_and_admin_registration_guard(client: TestClient) -> None:
    """Enforce strict auth/role checks on admin, tournament creation, and signup."""
    _, cap_headers = register_and_login(
        client, email="rbac_cap@example.com", role="captain"
    )
    _, org_headers = register_and_login(
        client, email="rbac_org@example.com", role="organizer"
    )

    assert client.get("/api/v1/admin/users").status_code == 401
    assert client.get("/api/v1/admin/users", headers=cap_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=org_headers).status_code == 403

    assert (
        client.post(
            "/api/v1/tournaments",
            json={"name": "Anon Cup", "format": "round_robin"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/tournaments",
            json={"name": "Captain Cup", "format": "round_robin"},
            headers=cap_headers,
        ).status_code
        == 403
    )

    admin_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "rbac_admin@example.com",
            "password": "strongpass1",
            "role": "admin",
        },
    )
    assert admin_reg.status_code == 422, admin_reg.text


def test_public_tournaments_pagination_slicing(client: TestClient) -> None:
    """Slice public tournaments list cleanly with non-overlapping limit/offset."""
    _, org_headers = register_and_login(
        client, email="page_org@example.com", role="organizer"
    )

    created_ids: list[int] = []
    for name in ("Cup One", "Cup Two", "Cup Three"):
        created = client.post(
            "/api/v1/tournaments",
            json={"name": name, "format": "round_robin"},
            headers=org_headers,
        )
        assert created.status_code == 201, created.text
        tournament_id = created.json()["id"]

        opened = client.patch(
            f"/api/v1/tournaments/{tournament_id}",
            json={"status": "registration"},
            headers=org_headers,
        )
        assert opened.status_code == 200, opened.text
        created_ids.append(tournament_id)

    page1_res = client.get("/api/v1/tournaments?limit=2&offset=0")
    assert page1_res.status_code == 200, page1_res.text
    page1 = page1_res.json()
    assert len(page1) == 2

    page2_res = client.get("/api/v1/tournaments?limit=2&offset=2")
    assert page2_res.status_code == 200, page2_res.text
    page2 = page2_res.json()
    assert len(page2) == 1

    page1_ids = {item["id"] for item in page1}
    page2_ids = {item["id"] for item in page2}
    assert page1_ids.isdisjoint(page2_ids)
    assert page1_ids | page2_ids == set(created_ids)
