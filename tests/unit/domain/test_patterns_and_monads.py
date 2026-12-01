"""Unit tests for walkover validation, Command undo/correction, and LIVE match transitions."""

import pytest

from app.domain.commands.report_result import ReportResultCommand
from app.domain.entities import MatchEntity, TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat
from app.domain.exceptions import (
    DrawNotAllowedError,
    InvalidStateTransitionError,
    ValidationError,
)
from app.domain.monads import Nothing
from app.domain.services.standings_service import StandingsService
from app.domain.services.tournament_service import TournamentService


def test_walkover_rejects_contradictory_score() -> None:
    match = MatchEntity(id=1, round_number=1, home_team_id=10, away_team_id=20)
    cmd = ReportResultCommand(
        match=match,
        home_score=0,
        away_score=5,
        result_status=MatchStatus.WALKOVER,
        winner_id=10,
    )
    with pytest.raises(ValidationError, match="lower than opponent score"):
        cmd.execute()


def test_walkover_accepts_valid_scores_and_supports_undo() -> None:
    match = MatchEntity(id=1, round_number=1, home_team_id=10, away_team_id=20)
    cmd = ReportResultCommand(
        match=match,
        home_score=3,
        away_score=0,
        result_status=MatchStatus.WALKOVER,
        winner_id=10,
    )
    cmd.execute()
    assert match.status == MatchStatus.WALKOVER
    assert match.winner_id == 10

    cmd.undo()
    assert match.status == MatchStatus.SCHEDULED
    assert match.home_score is None
    assert match.winner_id is None


def test_correct_with_audit_logs_undo_and_replacement() -> None:
    match = MatchEntity(
        id=7,
        round_number=1,
        home_team_id=1,
        away_team_id=2,
        home_score=1,
        away_score=0,
        status=MatchStatus.COMPLETED,
        winner_id=1,
    )
    writer = ReportResultCommand.correct_with_audit(
        match=match,
        home_score=2,
        away_score=3,
        allow_draws=False,
    )
    assert writer.value.winner_id == 2
    assert len(writer.logs) == 2
    assert "Undid result for match 7" in writer.logs[0]
    assert "Reported match 7: 2-3 (winner=2)" in writer.logs[1]


def test_correct_with_audit_is_atomic_on_invalid_replacement() -> None:
    match = MatchEntity(
        id=8,
        round_number=1,
        home_team_id=1,
        away_team_id=2,
        home_score=2,
        away_score=1,
        status=MatchStatus.COMPLETED,
        winner_id=1,
    )
    with pytest.raises(DrawNotAllowedError):
        ReportResultCommand.correct_with_audit(
            match=match,
            home_score=1,
            away_score=1,
            allow_draws=False,
        )

    assert match.home_score == 2
    assert match.away_score == 1
    assert match.status == MatchStatus.COMPLETED
    assert match.winner_id == 1


def test_start_match_valid_and_invalid_transitions() -> None:
    service = TournamentService()
    live_match = MatchEntity(id=1, round_number=1, home_team_id=1, away_team_id=2)
    writer = service.start_match(live_match)
    assert writer.value.status == MatchStatus.LIVE

    with pytest.raises(InvalidStateTransitionError):
        service.start_match(live_match)

    bye_match = MatchEntity(
        id=2,
        round_number=1,
        home_team_id=1,
        away_team_id=None,
        status=MatchStatus.COMPLETED,
        winner_id=1,
        is_bye=True,
    )
    with pytest.raises(ValidationError):
        service.start_match(bye_match)

    tbd_match = MatchEntity(id=3, round_number=2, home_team_id=1, away_team_id=None)
    with pytest.raises(ValidationError):
        service.start_match(tbd_match)


def test_live_match_excluded_from_standings_and_winner() -> None:
    teams = [TeamEntity(id=1, name="A"), TeamEntity(id=2, name="B")]
    live_match = MatchEntity(
        id=1,
        round_number=1,
        home_team_id=1,
        away_team_id=2,
        status=MatchStatus.LIVE,
    )
    standings = StandingsService().calculate(teams, [live_match])
    assert all(s.played == 0 for s in standings)

    winner = TournamentService().get_tournament_winner(
        TournamentFormat.SINGLE_ELIMINATION,
        teams,
        [live_match],
    )
    assert isinstance(winner, Nothing)
