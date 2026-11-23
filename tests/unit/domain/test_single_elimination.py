"""Unit tests for single elimination knockout brackets."""

import pytest

from app.domain.entities import TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.services.bracket_service import BracketService
from app.domain.strategies.single_elimination import SingleEliminationStrategy


def test_single_elimination_power_of_two():
    strategy = SingleEliminationStrategy()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
        TeamEntity(id=3, name="Team 3"),
        TeamEntity(id=4, name="Team 4"),
    ]

    rounds = strategy.generate(teams)

    #4 teams -> Semifinals and Final (2 rounds)
    assert len(rounds) == 2
    assert rounds[0].name == "Semifinals"
    assert rounds[1].name == "Final"

    #round 1 has 2 matches, round 2 has 1 match = 3 total matches (n - 1)
    assert len(rounds[0].matches) == 2
    assert len(rounds[1].matches) == 1

    #round 1 matches should have teams assigned
    assert rounds[0].matches[0].home_team_id == 1
    assert rounds[0].matches[0].away_team_id == 2
    assert rounds[0].matches[1].home_team_id == 3
    assert rounds[0].matches[1].away_team_id == 4

    #final match teams start empty waiting for winners
    assert rounds[1].matches[0].home_team_id is None
    assert rounds[1].matches[0].away_team_id is None


def test_single_elimination_odd_teams_with_byes():
    strategy = SingleEliminationStrategy()
    #3 teams -> padded to 4 bracket size, 1 bye
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
        TeamEntity(id=3, name="Team 3"),
    ]

    rounds = strategy.generate(teams)

    assert len(rounds) == 2
    #round 1 match 1 is real (team 1 vs team 2)
    m1 = rounds[0].matches[0]
    assert m1.is_bye is False
    assert m1.status == MatchStatus.SCHEDULED

    #round 1 match 2 is a bye (team 3 vs None)
    m2 = rounds[0].matches[1]
    assert m2.is_bye is True
    assert m2.winner_id == 3
    assert m2.status == MatchStatus.COMPLETED

    #team 3 should automatically advance to the final
    final_match = rounds[1].matches[0]
    assert final_match.away_team_id == 3


def test_single_elimination_eight_teams():
    strategy = SingleEliminationStrategy()
    teams = [TeamEntity(id=i, name=f"Team {i}") for i in range(1, 9)]

    rounds = strategy.generate(teams)

    #8 teams -> 3 rounds (Quarterfinals, Semifinals, Final)
    assert len(rounds) == 3
    assert rounds[0].name == "Quarterfinals"
    assert rounds[1].name == "Semifinals"
    assert rounds[2].name == "Final"

    total_matches = sum(len(r.matches) for r in rounds)
    assert total_matches == 7  # 8 - 1 = 7 matches


def test_single_elimination_validation():
    strategy = SingleEliminationStrategy()

    #reject single team
    with pytest.raises(ValidationError):
        strategy.generate([TeamEntity(id=1, name="Solo Team")])

    #reject duplicate teams
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=1, name="Duplicate Team"),
    ]
    with pytest.raises(ValidationError):
        strategy.generate(teams)


def test_bracket_service_single_elimination():
    service = BracketService()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
    ]
    rounds = service.generate(TournamentFormat.SINGLE_ELIMINATION, teams)
    assert len(rounds) == 1
    assert rounds[0].name == "Final"
    assert len(rounds[0].matches) == 1
