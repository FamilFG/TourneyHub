"""Unit tests for DoubleEliminationStrategy and BracketProgressionObserver."""

import pytest

from app.domain.commands.report_result import ReportResultCommand
from app.domain.entities import TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat
from app.domain.monads import Some
from app.domain.services.tournament_service import (
    BracketProgressionObserver,
    TournamentService,
)
from app.domain.strategies.double_elimination import DoubleEliminationStrategy


def _make_teams(count: int) -> list[TeamEntity]:
    return [TeamEntity(id=i + 1, name=f"Team {i + 1}") for i in range(count)]


@pytest.mark.parametrize(
    ("team_count", "expected_wb", "expected_lb"),
    [
        (2, 1, 0),
        (3, 2, 2),
        (4, 2, 2),
        (5, 3, 4),
        (6, 3, 4),
        (7, 3, 4),
        (8, 3, 4),
    ],
)
def test_double_elimination_round_counts(
    team_count: int, expected_wb: int, expected_lb: int
) -> None:
    rounds = DoubleEliminationStrategy().generate(_make_teams(team_count))
    wb = [r for r in rounds if r.bracket_side == "winners"]
    lb = [r for r in rounds if r.bracket_side == "losers"]
    gf = [r for r in rounds if r.bracket_side == "grand_final"]

    assert len(wb) == expected_wb
    assert len(lb) == expected_lb
    assert len(gf) == 1

    for rnd in rounds:
        for match in rnd.matches:
            if match.home_team_id is not None and match.away_team_id is not None:
                assert match.home_team_id != match.away_team_id


@pytest.mark.parametrize("team_count", [3, 4, 6, 8])
def test_double_elimination_full_playthrough(team_count: int) -> None:
    teams = _make_teams(team_count)
    rounds = DoubleEliminationStrategy().generate(teams)
    observer = BracketProgressionObserver(rounds)
    service = TournamentService()
    service.register_observer(observer)

    # Play all matches round-by-round until Grand Final is completed
    for rnd in rounds:
        for match in rnd.matches:
            if match.is_bye or match.status == MatchStatus.COMPLETED:
                continue
            if match.home_team_id is not None and match.away_team_id is not None:
                ReportResultCommand(
                    match=match,
                    home_score=2,
                    away_score=1,
                    allow_draws=False,
                ).execute()
                service.notify_match_completed(match)

    all_matches = [m for r in rounds for m in r.matches]
    gf_match = rounds[-1].matches[0]
    assert gf_match.status == MatchStatus.COMPLETED
    assert gf_match.winner_id is not None

    winner = service.get_tournament_winner(
        TournamentFormat.DOUBLE_ELIMINATION,
        teams,
        all_matches,
    )
    assert isinstance(winner, Some)
    assert winner.value == gf_match.winner_id


@pytest.mark.parametrize("team_count", [4, 8])
def test_double_elimination_simulation_probabilities_and_seed(team_count: int) -> None:
    import random

    from app.domain.entities import TournamentEntity
    from app.domain.enums import TournamentStatus
    from app.domain.services.simulation_service import SimulationService

    teams = _make_teams(team_count)
    rounds = DoubleEliminationStrategy().generate(teams)
    all_matches = [m for r in rounds for m in r.matches]
    tournament = TournamentEntity(
        id=1,
        name="DE Sim",
        format=TournamentFormat.DOUBLE_ELIMINATION,
        status=TournamentStatus.IN_PROGRESS,
        organizer_id=1,
    )

    sim = SimulationService()
    probs_a = sim.run(tournament, teams, all_matches, iterations=200, rng=random.Random(42))
    probs_b = sim.run(tournament, teams, all_matches, iterations=200, rng=random.Random(42))

    assert probs_a == probs_b
    assert abs(sum(probs_a.values()) - 100.0) <= 0.5
    assert all(p > 0.0 for p in probs_a.values())
