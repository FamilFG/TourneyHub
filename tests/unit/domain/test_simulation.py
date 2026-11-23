"""Unit tests for Monte Carlo simulation service."""

import random

from app.domain.entities import MatchEntity, TeamEntity, TournamentEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus
from app.domain.services.simulation_service import SimulationService


def test_simulation_already_finished_tournament():
    service = SimulationService()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
    ]
    tournament = TournamentEntity(
        id=1,
        name="Finished Cup",
        format=TournamentFormat.ROUND_ROBIN,
        status=TournamentStatus.FINISHED,
        organizer_id=1,
    )
    #team 1 already beat team 2
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            home_score=3,
            away_score=0,
            status=MatchStatus.COMPLETED,
            winner_id=1,
        )
    ]

    probs = service.run(tournament, teams, matches, iterations=500)
    #team 1 must have 100% win probability and team 2 must have 0%
    assert probs[1] == 100.0
    assert probs[2] == 0.0


def test_simulation_reproducibility_with_seed():
    service = SimulationService()
    teams = [
        TeamEntity(id=1, name="Team A"),
        TeamEntity(id=2, name="Team B"),
    ]
    tournament = TournamentEntity(
        id=1,
        name="Test Cup",
        format=TournamentFormat.ROUND_ROBIN,
        status=TournamentStatus.IN_PROGRESS,
        organizer_id=1,
    )
    #unplayed match
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            status=MatchStatus.SCHEDULED,
        )
    ]

    #run twice with same fixed seed
    rng1 = random.Random(42)
    probs1 = service.run(tournament, teams, matches, iterations=1000, rng=rng1)

    rng2 = random.Random(42)
    probs2 = service.run(tournament, teams, matches, iterations=1000, rng=rng2)

    #results must be completely identical
    assert probs1 == probs2
    #total probabilities sum to approximately 100%
    total_pct = sum(probs1.values())
    assert 99.0 <= total_pct <= 101.0
