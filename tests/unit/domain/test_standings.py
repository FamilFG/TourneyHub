"""Unit tests for standings calculation, tie breakers, and cache decorator."""

from app.domain.entities import MatchEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.services.standings_service import (
    CachedStandingsService,
    StandingsService,
)
from app.domain.strategies.goal_difference import GoalDifferenceTieBreaker
from app.domain.strategies.head_to_head import HeadToHeadTieBreaker


def test_standings_basic_calculation():
    service = StandingsService()
    teams = [
        TeamEntity(id=1, name="Baku FC"),
        TeamEntity(id=2, name="Qarabag"),
    ]
    #baku beats qarabag 2-1
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            home_score=2,
            away_score=1,
            status=MatchStatus.COMPLETED,
            winner_id=1,
        )
    ]

    standings = service.calculate(teams, matches)

    assert len(standings) == 2
    #baku is 1st with 3 points
    assert standings[0].team_id == 1
    assert standings[0].points == 3
    assert standings[0].goals_for == 2
    assert standings[0].goals_against == 1
    assert standings[0].goal_difference == 1
    assert standings[0].position == 1

    #qarabag is 2nd with 0 points
    assert standings[1].team_id == 2
    assert standings[1].points == 0
    assert standings[1].goal_difference == -1
    assert standings[1].position == 2


def test_standings_draw_points():
    service = StandingsService()
    teams = [
        TeamEntity(id=1, name="Team A"),
        TeamEntity(id=2, name="Team B"),
    ]
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            home_score=1,
            away_score=1,
            status=MatchStatus.COMPLETED,
        )
    ]

    standings = service.calculate(teams, matches)

    #both get 1 point
    assert standings[0].points == 1
    assert standings[1].points == 1
    assert standings[0].draws == 1
    assert standings[1].draws == 1


def test_standings_goal_difference_tie_breaker():
    service = StandingsService()
    teams = [
        TeamEntity(id=1, name="Team A"),
        TeamEntity(id=2, name="Team B"),
        TeamEntity(id=3, name="Team C"),
    ]
    #both team A and B win one match, but A scores more goals
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=3,
            home_score=5,
            away_score=0,
            status=MatchStatus.COMPLETED,
        ),
        MatchEntity(
            id=2,
            round_number=2,
            home_team_id=2,
            away_team_id=3,
            home_score=1,
            away_score=0,
            status=MatchStatus.COMPLETED,
        ),
    ]

    standings = service.calculate(teams, matches)

    #team A has GD +5, team B has GD +1 -> team A must be 1st
    assert standings[0].team_id == 1
    assert standings[0].goal_difference == 5
    assert standings[1].team_id == 2
    assert standings[1].goal_difference == 1


def test_standings_head_to_head_tie_breaker():
    gd = GoalDifferenceTieBreaker()
    h2h = HeadToHeadTieBreaker()

    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
    ]
    #direct match: team 1 beats team 2
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            home_score=3,
            away_score=2,
            status=MatchStatus.COMPLETED,
        )
    ]

    service = StandingsService()
    standings = service.calculate(teams, matches, tie_breakers=[gd, h2h])

    assert standings[0].team_id == 1
    assert standings[1].team_id == 2


def test_cached_standings_service_decorator():
    inner_service = StandingsService()
    cached_service = CachedStandingsService(inner_service)

    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
    ]
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            home_score=2,
            away_score=0,
            status=MatchStatus.COMPLETED,
        )
    ]

    #first call calculates and caches
    result1 = cached_service.calculate(teams, matches)
    assert result1[0].points == 3

    #second call with same matches returns identical cached reference
    result2 = cached_service.calculate(teams, matches)
    assert result1 is result2

    #clearing cache forces recalculation
    cached_service.clear_cache()
    result3 = cached_service.calculate(teams, matches)
    assert result3 is not result1
    assert result3[0].points == 3
