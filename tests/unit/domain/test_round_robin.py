"""Unit tests for round robin scheduling."""

import pytest

from app.domain.entities import TeamEntity
from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.services.bracket_service import BracketService
from app.domain.strategies.round_robin import RoundRobinStrategy


def test_round_robin_even_teams():
    strategy = RoundRobinStrategy()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
        TeamEntity(id=3, name="Team 3"),
        TeamEntity(id=4, name="Team 4"),
    ]

    rounds = strategy.generate(teams)

    #for 4 teams, should be 3 rounds
    assert len(rounds) == 3

    #total matches must be n * (n - 1) // 2 = 6
    all_matches = [m for r in rounds for m in r.matches]
    assert len(all_matches) == 6

    #ensure no team plays twice in same round
    for r in rounds:
        teams_in_round = []
        for m in r.matches:
            teams_in_round.extend([m.home_team_id, m.away_team_id])
        assert len(teams_in_round) == len(set(teams_in_round))


def test_round_robin_odd_teams_with_byes():
    strategy = RoundRobinStrategy()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
        TeamEntity(id=3, name="Team 3"),
    ]

    rounds = strategy.generate(teams)

    #for 3 teams with bye, should be 3 rounds
    assert len(rounds) == 3

    #total real matches = 3 * 2 // 2 = 3
    all_matches = [m for r in rounds for m in r.matches]
    assert len(all_matches) == 3

    #in each round exactly one match happens (the 3rd team rests)
    for r in rounds:
        assert len(r.matches) == 1


def test_round_robin_rejects_single_team():
    strategy = RoundRobinStrategy()
    with pytest.raises(ValidationError):
        strategy.generate([TeamEntity(id=1, name="Solo Team")])


def test_round_robin_rejects_duplicates():
    strategy = RoundRobinStrategy()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=1, name="Duplicate Team"),
    ]
    with pytest.raises(ValidationError):
        strategy.generate(teams)


def test_bracket_service_round_robin():
    service = BracketService()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
    ]
    rounds = service.generate(TournamentFormat.ROUND_ROBIN, teams)
    assert len(rounds) == 1
    assert len(rounds[0].matches) == 1
