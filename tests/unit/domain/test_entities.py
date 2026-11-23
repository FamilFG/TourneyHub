"""Base unit tests for core domain entities and enums."""

import pytest

from app.domain.entities import MatchEntity, StandingEntity, TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus, UserRole
from app.domain.exceptions import DrawNotAllowedError, ValidationError


def test_user_and_tournament_enums():
    #make sure string representations match the exact database and API expectations
    assert UserRole.ORGANIZER == "organizer"
    assert UserRole.CAPTAIN == "captain"
    assert TournamentFormat.ROUND_ROBIN == "round_robin"
    assert TournamentStatus.DRAFT == "draft"
    assert MatchStatus.SCHEDULED == "scheduled"


def test_team_entity_creation():
    team = TeamEntity(id=1, name="Baku FC", captain_id=42)
    assert team.id == 1
    assert team.name == "Baku FC"
    assert team.captain_id == 42


def test_match_entity_defaults():
    match = MatchEntity(
        id=None,
        round_number=1,
        home_team_id=1,
        away_team_id=2,
    )
    #default status should always be scheduled
    assert match.status == MatchStatus.SCHEDULED
    assert match.home_score is None
    assert match.away_score is None
    assert match.is_bye is False


def test_standing_entity_defaults():
    standing = StandingEntity(team_id=1, team_name="Baku FC")
    assert standing.played == 0
    assert standing.points == 0
    assert standing.goal_difference == 0


def test_domain_exceptions_can_be_raised():
    with pytest.raises(ValidationError):
        raise ValidationError("Need at least 2 teams")

    with pytest.raises(DrawNotAllowedError):
        raise DrawNotAllowedError("No draws in elimination")
