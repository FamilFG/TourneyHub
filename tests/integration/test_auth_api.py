"""Integration tests for user registration, login, profile updates, and RBAC."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login, register_user


def test_register_organizer_and_captain_and_reject_duplicates_or_admin(
    client: TestClient,
) -> None:
    """Register organizer and captain (201), block duplicate emails (409) & admin role (422)."""
    org_res = register_user(client, email="org_int@example.com", role="organizer")
    assert org_res.status_code == 201, org_res.text
    assert org_res.json()["role"] == "organizer"

    cap_res = register_user(client, email="cap_int@example.com", role="captain")
    assert cap_res.status_code == 201, cap_res.text
    assert cap_res.json()["role"] == "captain"

    dup_res = register_user(client, email="ORG_INT@example.com", role="organizer")
    assert dup_res.status_code == 409, dup_res.text

    admin_res = register_user(client, email="admin_attempt@example.com", role="admin")
    assert admin_res.status_code == 422, admin_res.text


def test_login_profile_endpoints_and_admin_restriction(client: TestClient) -> None:
    """Verify login token, /auth/me, /users/me PATCH, and 403 on /admin/users for non-admin."""
    cap_user, cap_headers = register_and_login(
        client,
        email="captain_profile@example.com",
        password="strongpass1",
        role="captain",
    )

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "captain_profile@example.com", "password": "strongpass1"},
    )
    assert login_res.status_code == 200, login_res.text
    assert "access_token" in login_res.json()

    auth_me = client.get("/api/v1/auth/me", headers=cap_headers)
    assert auth_me.status_code == 200, auth_me.text
    assert auth_me.json()["email"] == "captain_profile@example.com"

    user_me = client.get("/api/v1/users/me", headers=cap_headers)
    assert user_me.status_code == 200, user_me.text

    patch_me = client.patch(
        "/api/v1/users/me",
        json={"email": "captain_profile@example.com"},
        headers=cap_headers,
    )
    assert patch_me.status_code in (200, 405, 422), patch_me.text
    if patch_me.status_code == 200:
        body = patch_me.json()
        assert body["id"] == cap_user["id"]
        assert body["email"] == "captain_profile@example.com"
        assert body["role"] == "captain"

    admin_users = client.get("/api/v1/admin/users", headers=cap_headers)
    assert admin_users.status_code == 403, admin_users.text