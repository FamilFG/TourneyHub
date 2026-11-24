"""Integration tests for tournament visibility, state transitions, teams, and cancellation."""

from fastapi.testclient import TestClient

from tests.conftest import create_seeded_tournament, register_and_login


def test_draft_visibility_and_lifecycle_transitions(client: TestClient) -> None:
    """Draft tournaments are hidden (403) from public/other users, visible to owner, and cancellable."""
    _, owner_headers = register_and_login(
        client, email="t_owner@example.com", role="organizer"
    )
    _, other_org_headers = register_and_login(
        client, email="t_other_org@example.com", role="organizer"
    )

    tournament_id, _, _ = create_seeded_tournament(
        client,
        owner_headers,
        other_org_headers,
        team_names=[],
        name="Draft Invitational",
        open_registration=False,
    )

    # Unauthenticated and other organizer cannot read draft tournament.
    assert client.get(f"/api/v1/tournaments/{tournament_id}").status_code == 403
    assert (
        client.get(f"/api/v1/tournaments/{tournament_id}", headers=other_org_headers).status_code
        == 403
    )

    # Owner can view draft tournament.
    owner_view = client.get(f"/api/v1/tournaments/{tournament_id}", headers=owner_headers)
    assert owner_view.status_code == 200
    assert owner_view.json()["status"] == "draft"

    # Invalid jump draft -> finished is rejected (400).
    invalid_jump = client.patch(
        f"/api/v1/tournaments/{tournament_id}",
        json={"status": "finished"},
        headers=owner_headers,
    )
    assert invalid_jump.status_code == 400

    # Open registration then cancel.
    opened = client.patch(
        f"/api/v1/tournaments/{tournament_id}",
        json={"status": "registration"},
        headers=owner_headers,
    )
    assert opened.status_code == 200
    assert opened.json()["status"] == "registration"

    cancelled = client.post(
        f"/api/v1/tournaments/{tournament_id}/cancel",
        headers=owner_headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_team_registration_duplicates_and_captain_ownership(client: TestClient) -> None:
    """Verify duplicate team rejection (409) and captain-only team update permissions."""
    _, org_headers = register_and_login(
        client, email="tm_org@example.com", role="organizer"
    )
    _, cap_headers = register_and_login(
        client, email="tm_cap@example.com", role="captain"
    )

    tournament_id, team_ids, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        team_names=["Falcon United"],
        name="Team Rules Cup",
        open_registration=True,
    )
    team_id = team_ids["Falcon United"]

    dup = client.post(
        f"/api/v1/tournaments/{tournament_id}/teams",
        json={"name": "falcon united"},
        headers=cap_headers,
    )
    assert dup.status_code == 409

    # Organizer cannot update a team owned by captain (403); captain can (200).
    org_patch = client.patch(
        f"/api/v1/teams/{team_id}",
        json={"name": "Organizer Override"},
        headers=org_headers,
    )
    assert org_patch.status_code == 403

    cap_patch = client.patch(
        f"/api/v1/teams/{team_id}",
        json={"name": "Falcon United Pro"},
        headers=cap_headers,
    )
    assert cap_patch.status_code == 200
    assert cap_patch.json()["name"] == "Falcon United Pro"