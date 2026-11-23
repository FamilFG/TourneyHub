"""Unit tests for bracket factory and strategy pattern refactoring."""

import pytest

from app.domain.entities import TeamEntity
from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.services.bracket_factory import BracketFactory
from app.domain.services.bracket_service import BracketService
from app.domain.strategies.bracket_strategy import BracketStrategy
from app.domain.strategies.double_elimination import DoubleEliminationStrategy
from app.domain.strategies.round_robin import RoundRobinStrategy
from app.domain.strategies.single_elimination import SingleEliminationStrategy


def test_factory_returns_round_robin():
    strategy = BracketFactory.get_strategy(TournamentFormat.ROUND_ROBIN)
    assert isinstance(strategy, BracketStrategy)
    assert isinstance(strategy, RoundRobinStrategy)


def test_factory_returns_single_elimination():
    strategy = BracketFactory.get_strategy(TournamentFormat.SINGLE_ELIMINATION)
    assert isinstance(strategy, BracketStrategy)
    assert isinstance(strategy, SingleEliminationStrategy)


def test_factory_returns_double_elimination():
    strategy = BracketFactory.get_strategy(TournamentFormat.DOUBLE_ELIMINATION)
    assert isinstance(strategy, BracketStrategy)
    assert isinstance(strategy, DoubleEliminationStrategy)


def test_factory_rejects_unsupported_format():
    with pytest.raises(ValidationError):
        #invalid custom format
        BracketFactory.get_strategy("unsupported_format")  # type: ignore[arg-type]


def test_refactored_bracket_service_runs_all():
    service = BracketService()
    teams = [
        TeamEntity(id=1, name="Team 1"),
        TeamEntity(id=2, name="Team 2"),
    ]

    #runs round robin cleanly
    rr_rounds = service.generate(TournamentFormat.ROUND_ROBIN, teams)
    assert len(rr_rounds) == 1

    #runs single elimination cleanly
    se_rounds = service.generate(TournamentFormat.SINGLE_ELIMINATION, teams)
    assert len(se_rounds) == 1
    assert se_rounds[0].name == "Final"

    #runs double elimination cleanly
    de_rounds = service.generate(TournamentFormat.DOUBLE_ELIMINATION, teams)
    assert len(de_rounds) >= 2
