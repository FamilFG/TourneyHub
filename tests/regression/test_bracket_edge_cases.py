"""Regression tests for odd team counts, invalid states, optimistic locking, and corrections."""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import create_seeded_tournament, register_and_login


@pytest.mark.parametrize("team_count", [3, 5, 7])
def test_odd_team_counts_round_robin_and_single_elimination(
    client: TestClient, team_count: int
) -> None:
    """Verify odd team counts (3, 5, 7) generate valid brackets with no empty (None, None) slots."""
    org_headers = register_and_login(client, f"odd_org_{team_count}@example.com", role="organizer")[1]
    cap_headers = register_and_login(client, f"odd_cap_{team_count}@example.com", role="captain")[1]
    names = [f"Team_{i}" for i in range(1, team_count + 1)]

    rr_id, _, rr_bracket = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        names,
        name=f"RR Odd {team_count}",
        tournament_format="round_robin",
        generate_bracket=True,
    )
    assert rr_id > 0 and rr_bracket is not None
    rr_matches = [m for r in rr_bracket["rounds"] for m in r["matches"]]
    assert len(rr_matches) == team_count * (team_count - 1) // 2
    for match in rr_matches:
        assert match["home_team_id"] is not None
        assert match["away_team_id"] is not None

    se_id, _, se_bracket = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        names,
        name=f"SE Odd {team_count}",
        tournament_format="single_elimination",
        generate_bracket=True,
    )
    assert se_id > 0 and se_bracket is not None
    se_matches = [m for r in se_bracket["rounds"] for m in r["matches"]]
    assert len(se_matches) == team_count - 1
    for match in se_matches:
        if match["home_team_id"] is None and match["away_team_id"] is None:
            pytest.fail(f"Unexpected empty (None, None) match in SE with {team_count} teams")


def test_fewer_than_two_teams_duplicate_generation_and_invalid_transitions(
    client: TestClient,
) -> None:
    """Reject <2 teams (400), duplicate bracket generation (409), and invalid status jumps (400)."""
    org_headers = register_and_login(client, "edge_org@example.com", role="organizer")[1]
    cap_headers = register_and_login(client, "edge_cap@example.com", role="captain")[1]

    solo_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Lone Wolf"],
        name="Solo Tournament",
        tournament_format="single_elimination",
        open_registration=True,
        generate_bracket=False,
    )
    solo_gen = client.post(f"/api/v1/tournaments/{solo_id}/generate", headers=org_headers)
    assert solo_gen.status_code == 400

    pair_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Left", "Right"],
        name="Pair Tournament",
        tournament_format="round_robin",
        open_registration=True,
        generate_bracket=True,
    )
    dup_gen = client.post(f"/api/v1/tournaments/{pair_id}/generate", headers=org_headers)
    assert dup_gen.status_code == 409

    invalid_status = client.patch(
        f"/api/v1/tournaments/{pair_id}",
        json={"status": "registration"},
        headers=org_headers,
    )
    assert invalid_status.status_code == 400


def test_draw_rules_optimistic_locking_and_post_finish_correction_reset(
    client: TestClient,
) -> None:
    """Verify draw rules, stale-version 409 lock, and SF correction resetting Final & audit log."""
    org_headers = register_and_login(client, "reg_org@example.com", role="organizer")[1]
    cap_headers = register_and_login(client, "reg_cap@example.com", role="captain")[1]

    # Round Robin allows draws (200) and rejects stale version (409).
    rr_id, _, rr_bracket = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["R1", "R2"],
        name="RR Draw & Lock",
        tournament_format="round_robin",
        generate_bracket=True,
    )
    assert rr_id > 0 and rr_bracket is not None
    rr_match = rr_bracket["rounds"][0]["matches"][0]

    draw_res = client.post(
        f"/api/v1/matches/{rr_match['id']}/result",
        json={"home_score": 1, "away_score": 1, "version": rr_match["version"]},
        headers=org_headers,
    )
    assert draw_res.status_code == 200

    stale_patch = client.patch(
        f"/api/v1/matches/{rr_match['id']}/result",
        json={"home_score": 2, "away_score": 0, "reason": "Stale version check", "version": 1},
        headers=org_headers,
    )
    assert stale_patch.status_code == 409

    # Single Elimination rejects draws (400), finishes tournament, then resets Final on SF correction.
    se_id, team_ids, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["S1", "S2", "S3", "S4"],
        name="SE Correction Reset",
        tournament_format="single_elimination",
        generate_bracket=True,
    )
    se_bracket = client.get(f"/api/v1/tournaments/{se_id}/bracket").json()
    sf1, sf2 = se_bracket["rounds"][0]["matches"]
    final_match = se_bracket["rounds"][1]["matches"][0]

    se_draw = client.post(
        f"/api/v1/matches/{sf1['id']}/result",
        json={"home_score": 1, "away_score": 1, "version": sf1["version"]},
        headers=org_headers,
    )
    assert se_draw.status_code == 400

    assert (
        client.post(
            f"/api/v1/matches/{sf1['id']}/result",
            json={"home_score": 2, "away_score": 0, "version": sf1["version"]},
            headers=org_headers,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/v1/matches/{sf2['id']}/result",
            json={"home_score": 2, "away_score": 1, "version": sf2["version"]},
            headers=org_headers,
        ).status_code
        == 200
    )

    loaded_final = client.get(f"/api/v1/matches/{final_match['id']}").json()
    finish_res = client.post(
        f"/api/v1/matches/{final_match['id']}/result",
        json={"home_score": 3, "away_score": 1, "version": loaded_final["version"]},
        headers=org_headers,
    )
    assert finish_res.status_code == 200
    assert finish_res.json()["tournament_status"] == "finished"

    # Flip SF1 winner (S2 instead of S1) after tournament finished.
    corr = client.patch(
        f"/api/v1/matches/{sf1['id']}/result",
        json={
            "home_score": 0,
            "away_score": 3,
            "reason": "Eligibility ruling flipped SF1",
            "version": 2,
        },
        headers=org_headers,
    )
    assert corr.status_code == 200, corr.text
    corr_body = corr.json()
    assert corr_body["tournament_status"] == "in_progress"
    assert any("Reset downstream match" in entry for entry in corr_body["audit_log"])

    reset_final = client.get(f"/api/v1/matches/{final_match['id']}").json()
    assert reset_final["status"] == "scheduled"
    assert reset_final["home_team_id"] == team_ids["S2"]
    assert reset_final["home_score"] is None
    assert reset_final["away_score"] is None
    assert reset_final["winner_id"] is None