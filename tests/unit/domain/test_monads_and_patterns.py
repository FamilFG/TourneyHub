"""Unit tests for Command pattern, Observer pattern, and Monads (LC07 & LC08)."""

import pytest

from app.domain.commands.report_result import ReportResultCommand
from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus, TournamentStatus
from app.domain.exceptions import (
    DrawNotAllowedError,
    InvalidStateTransitionError,
    ValidationError,
)
from app.domain.monads import Left, ListMonad, Nothing, Right, Some, Writer
from app.domain.services.tournament_service import (
    BracketProgressionObserver,
    StandingsObserver,
    TournamentService,
)


def test_command_report_result_and_undo():
    match = MatchEntity(
        id=1,
        round_number=1,
        home_team_id=10,
        away_team_id=20,
    )
    cmd = ReportResultCommand(match, home_score=3, away_score=1)
    cmd.execute()

    #match is completed, home team wins
    assert match.status == MatchStatus.COMPLETED
    assert match.home_score == 3
    assert match.away_score == 1
    assert match.winner_id == 10

    #undo restores original state
    cmd.undo()
    assert match.status == MatchStatus.SCHEDULED
    assert match.home_score is None
    assert match.away_score is None
    assert match.winner_id is None


def test_command_rejects_draw_in_elimination():
    match = MatchEntity(id=1, round_number=1, home_team_id=1, away_team_id=2)
    cmd = ReportResultCommand(match, home_score=2, away_score=2, allow_draws=False)
    with pytest.raises(DrawNotAllowedError):
        cmd.execute()


def test_command_rejects_negative_score():
    match = MatchEntity(id=1, round_number=1, home_team_id=1, away_team_id=2)
    cmd = ReportResultCommand(match, home_score=-1, away_score=2)
    with pytest.raises(ValidationError):
        cmd.execute()


def test_observer_standings_updates_on_result():
    team1 = TeamEntity(id=1, name="Team 1")
    team2 = TeamEntity(id=2, name="Team 2")
    match = MatchEntity(id=1, round_number=1, home_team_id=1, away_team_id=2)

    service = TournamentService()
    observer = StandingsObserver(teams=[team1, team2], matches=[match])
    service.register_observer(observer)

    #report result and notify
    cmd = ReportResultCommand(match, home_score=2, away_score=0)
    cmd.execute()
    service.notify_match_completed(match)

    assert len(observer.latest_standings) == 2
    assert observer.latest_standings[0].team_id == 1
    assert observer.latest_standings[0].points == 3


def test_observer_bracket_progression():
    #round 1 match
    r1_match = MatchEntity(id=1, round_number=1, home_team_id=1, away_team_id=2)
    #round 2 empty match waiting for winner
    r2_match = MatchEntity(id=2, round_number=2, home_team_id=None, away_team_id=None)

    round1 = RoundEntity(round_number=1, name="Round 1", matches=[r1_match])
    round2 = RoundEntity(round_number=2, name="Final", matches=[r2_match])

    observer = BracketProgressionObserver(rounds=[round1, round2])

    #team 1 wins
    cmd = ReportResultCommand(r1_match, home_score=4, away_score=1)
    cmd.execute()

    observer.on_match_completed(r1_match)

    #winner team 1 automatically advances to round 2 home slot
    assert r2_match.home_team_id == 1


def test_tournament_service_state_transitions():
    service = TournamentService()

    #valid transition
    service.validate_transition(TournamentStatus.DRAFT, TournamentStatus.REGISTRATION)

    #invalid transition (cannot jump from draft to finished)
    with pytest.raises(InvalidStateTransitionError):
        service.validate_transition(TournamentStatus.DRAFT, TournamentStatus.FINISHED)


def test_monad_either():
    #test success path
    right: Right[str, int] = Right(10)
    mapped = right.map(lambda x: x * 2).bind(lambda x: Right(x + 5))
    assert mapped.is_right()
    assert mapped.value == 25

    #test failure path
    left: Left[str, int] = Left("validation failed")
    assert left.is_left()
    #map/bind should not modify Left
    assert left.map(lambda x: x * 2) is left
    assert left.bind(lambda x: Right(x)) is left


def test_monad_maybe():
    some: Some[str] = Some("Winner Team")
    assert some.is_some()
    assert some.get_or_else("Default") == "Winner Team"
    assert some.map(lambda s: s.upper()).get_or_else("") == "WINNER TEAM"

    nothing: Nothing[str] = Nothing()
    assert nothing.is_nothing()
    assert nothing.get_or_else("Default Winner") == "Default Winner"
    assert nothing.map(lambda s: s.upper()).is_nothing()


def test_monad_writer():
    writer: Writer[int] = Writer(0, ["initialized"])
    step1 = writer.tell("started tournament").map(lambda x: x + 10)
    step2 = step1.bind(lambda x: Writer(x * 2, ["doubled points"]))

    assert step2.value == 20
    assert step2.logs == ["initialized", "started tournament", "doubled points"]


def test_monad_list():
    monad = ListMonad([1, 2, 3])
    #map: double each item
    doubled = monad.map(lambda x: x * 2)
    assert doubled.to_list() == [2, 4, 6]

    #bind: pair each team with an opponent (Cartesian product)
    pairs = monad.bind(lambda x: ListMonad([f"Team {x} vs Team {y}" for y in [4, 5]]))
    assert len(pairs.to_list()) == 6
    assert pairs.to_list()[0] == "Team 1 vs Team 4"
