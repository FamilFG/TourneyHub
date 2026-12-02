"""Integration tests for Round Robin & Single Elimination match flows and simulation cache."""

from fastapi.testclient import TestClient

from tests.conftest import create_seeded_tournament, register_and_login


def test_round_robin_full_flow_standings_and_simulation_cache(client: TestClient) -> None:
    """4-team Round Robin: 6 matches -> finished -> standings -> simulation cached & history."""
    org_headers = register_and_login(client, "rr_flow_org@example.com", role="organizer")[1]
    cap_headers = register_and_login(client, "rr_flow_cap@example.com", role="captain")[1]

    tournament_id, _, bracket = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Team A", "Team B", "Team C", "Team D"],
        name="RR Full Flow",
        tournament_format="round_robin",
        generate_bracket=True,
    )
    assert bracket is not None
    matches = [m for r in bracket["rounds"] for m in r["matches"]]
    assert len(matches) == 6

    last_status = ""
    for idx, match in enumerate(matches):
        res = client.post(
            f"/api/v1/matches/{match['id']}/result",
            json={
                "home_score": 2 if idx % 2 == 0 else 1,
                "away_score": 1 if idx % 2 == 0 else 2,
                "version": match["version"],
            },
            headers=org_headers,
        )
        assert res.status_code == 200, res.text
        last_status = res.json()["tournament_status"]

    assert last_status == "finished"

    standings = client.get(f"/api/v1/tournaments/{tournament_id}/standings")
    assert standings.status_code == 200
    rows = standings.json()
    assert len(rows) == 4
    assert [row["position"] for row in rows] == [1, 2, 3, 4]

    sim_post = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 200, "seed": 7},
        headers=org_headers,
    )
    assert sim_post.status_code == 200, sim_post.text
    assert sim_post.json()["cached"] is False

    sim_get = client.get(f"/api/v1/tournaments/{tournament_id}/simulation")
    assert sim_get.status_code == 200, sim_get.text
    assert sim_get.json()["cached"] is True
    assert len(sim_get.json()["history"]) >= 1


def test_single_elimination_full_flow_and_winner_simulation(client: TestClient) -> None:
    """4-team Single Elimination: Semifinals -> Final -> finished -> 100% winner probability."""
    org_headers = register_and_login(client, "se_flow_org@example.com", role="organizer")[1]
    cap_headers = register_and_login(client, "se_flow_cap@example.com", role="captain")[1]

    tournament_id, team_ids, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Apex", "Vortex", "Titan", "Pulse"],
        name="SE Full Flow",
        tournament_format="single_elimination",
        generate_bracket=True,
    )

    bracket = client.get(f"/api/v1/tournaments/{tournament_id}/bracket").json()
    sf1, sf2 = bracket["rounds"][0]["matches"]
    final_match = bracket["rounds"][1]["matches"][0]

    r_sf1 = client.post(
        f"/api/v1/matches/{sf1['id']}/result",
        json={"home_score": 2, "away_score": 0, "version": sf1["version"]},
        headers=org_headers,
    )
    assert r_sf1.status_code == 200

    r_sf2 = client.post(
        f"/api/v1/matches/{sf2['id']}/result",
        json={"home_score": 3, "away_score": 1, "version": sf2["version"]},
        headers=org_headers,
    )
    assert r_sf2.status_code == 200

    loaded_final = client.get(f"/api/v1/matches/{final_match['id']}").json()
    assert loaded_final["home_team_id"] == team_ids["Apex"]
    assert loaded_final["away_team_id"] == team_ids["Titan"]

    r_final = client.post(
        f"/api/v1/matches/{final_match['id']}/result",
        json={"home_score": 4, "away_score": 2, "version": loaded_final["version"]},
        headers=org_headers,
    )
    assert r_final.status_code == 200
    assert r_final.json()["tournament_status"] == "finished"

    sim_res = client.post(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        json={"iterations": 200, "seed": 11},
        headers=org_headers,
    )
    assert sim_res.status_code == 200, sim_res.text
    probs = {item["team_id"]: item["win_probability"] for item in sim_res.json()["probabilities"]}
    assert probs[team_ids["Apex"]] == 100.0


def test_double_elimination_end_to_end_api_flow_and_cascade(client: TestClient) -> None:
    """4-team Double Elimination: WB+LB progression, mid-sim odds, cascade reset, and finish."""
    org_headers = register_and_login(client, "de_flow_org@example.com", role="organizer")[1]
    cap_headers = register_and_login(client, "de_flow_cap@example.com", role="captain")[1]

    tournament_id, _, _ = create_seeded_tournament(
        client,
        org_headers,
        cap_headers,
        ["Alpha", "Bravo", "Charlie", "Delta"],
        name="DE Full Flow",
        tournament_format="double_elimination",
        generate_bracket=True,
    )

    bracket = client.get(f"/api/v1/tournaments/{tournament_id}/bracket").json()
    # 4-team DE: WB R1 (0), WB Final (1), LB R1 (2), LB Final (3), Grand Final (4)
    assert len(bracket["rounds"]) == 5
    wb_r1_m1, wb_r1_m2 = bracket["rounds"][0]["matches"]

    r_wb1 = client.post(
        f"/api/v1/matches/{wb_r1_m1['id']}/result",
        json={"home_score": 2, "away_score": 0, "version": wb_r1_m1["version"]},
        headers=org_headers,
    )
    assert r_wb1.status_code == 200
    wb1_logs = r_wb1.json()["audit_log"]
    wb_final_id = bracket["rounds"][1]["matches"][0]["id"]
    lb_r1_id = bracket["rounds"][2]["matches"][0]["id"]
    assert f"Advanced winner {wb_r1_m1['home_team_id']} to downstream match {wb_final_id}" in wb1_logs
    assert f"Dropped loser {wb_r1_m1['away_team_id']} to Losers Bracket match {lb_r1_id}" in wb1_logs

    assert client.post(
        f"/api/v1/matches/{wb_r1_m2['id']}/result",
        json={"home_score": 3, "away_score": 1, "version": wb_r1_m2["version"]},
        headers=org_headers,
    ).status_code == 200

    # Mid-tournament GET /simulation must see LB teams with > 0% odds
    mid_sim = client.get(
        f"/api/v1/tournaments/{tournament_id}/simulation",
        headers=org_headers,
    )
    assert mid_sim.status_code == 200, mid_sim.text
    mid_probs = {item["team_id"]: item["win_probability"] for item in mid_sim.json()["probabilities"]}
    assert all(p > 0.0 for p in mid_probs.values())

    # Play WB Final & LB R1, then test cascade reset when correcting WB R1 M1
    bracket = client.get(f"/api/v1/tournaments/{tournament_id}/bracket").json()
    wb_final = bracket["rounds"][1]["matches"][0]
    lb_r1 = bracket["rounds"][2]["matches"][0]
    assert wb_final["home_team_id"] is not None and wb_final["away_team_id"] is not None
    assert lb_r1["home_team_id"] is not None and lb_r1["away_team_id"] is not None

    assert client.post(
        f"/api/v1/matches/{wb_final['id']}/result",
        json={"home_score": 1, "away_score": 0, "version": wb_final["version"]},
        headers=org_headers,
    ).status_code == 200
    assert client.post(
        f"/api/v1/matches/{lb_r1['id']}/result",
        json={"home_score": 2, "away_score": 1, "version": lb_r1["version"]},
        headers=org_headers,
    ).status_code == 200

    # Correct WB R1 M1 to flip winner -> both WB Final and LB R1 must reset to scheduled
    wb_r1_m1_latest = client.get(f"/api/v1/matches/{wb_r1_m1['id']}").json()
    corr = client.patch(
        f"/api/v1/matches/{wb_r1_m1['id']}/result",
        json={
            "home_score": 0,
            "away_score": 2,
            "reason": "Fix score",
            "version": wb_r1_m1_latest["version"],
        },
        headers=org_headers,
    )
    assert corr.status_code == 200, corr.text
    assert client.get(f"/api/v1/matches/{wb_final['id']}").json()["status"] == "scheduled"
    assert client.get(f"/api/v1/matches/{lb_r1['id']}").json()["status"] == "scheduled"

    # Finish remaining rounds through Grand Final
    for r_idx in (1, 2, 3, 4):
        rnd_matches = client.get(f"/api/v1/tournaments/{tournament_id}/bracket").json()["rounds"][r_idx]["matches"]
        for m in rnd_matches:
            res = client.post(
                f"/api/v1/matches/{m['id']}/result",
                json={"home_score": 2, "away_score": 1, "version": m["version"]},
                headers=org_headers,
            )
            assert res.status_code == 200, res.text

    final_tournament = client.get(f"/api/v1/tournaments/{tournament_id}").json()
    assert final_tournament["status"] == "finished"