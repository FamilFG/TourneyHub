"""Property-based and edge-case tests for the pure Python domain engine."""

import random

import pytest

from app.domain.commands.report_result import ReportResultCommand
from app.domain.entities import MatchEntity, TeamEntity, TournamentEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus
from app.domain.services.bracket_service import BracketService
from app.domain.services.simulation_service import SimulationService
from app.domain.services.standings_service import StandingsService
from app.domain.services.tournament_service import (
    BracketProgressionObserver,
    TournamentService,
)
from app.domain.strategies.double_elimination import DoubleEliminationStrategy
from app.domain.strategies.round_robin import RoundRobinStrategy
from app.domain.strategies.single_elimination import SingleEliminationStrategy


@pytest.mark.parametrize("team_count", range(2, 13))
def test_round_robin_invariants_across_team_counts(team_count: int) -> None:
    """Round Robin always yields n*(n-1)/2 matches and no team plays twice per round."""
    teams = [TeamEntity(id=i, name=f"Team {i}") for i in range(1, team_count + 1)]
    strategy = RoundRobinStrategy()
    rounds = strategy.generate(teams)

    all_matches = [m for r in rounds for m in r.matches]
    assert len(all_matches) == team_count * (team_count - 1) // 2

    seen_pairs: set[tuple[int, int]] = set()
    for r in rounds:
        round_team_ids: list[int] = []
        for m in r.matches:
            assert m.home_team_id is not None and m.away_team_id is not None
            assert m.home_team_id != m.away_team_id
            round_team_ids.extend([m.home_team_id, m.away_team_id])
            pair = (
                min(m.home_team_id, m.away_team_id),
                max(m.home_team_id, m.away_team_id),
            )
            seen_pairs.add(pair)
        assert len(round_team_ids) == len(set(round_team_ids))

    expected_pairs = {
        (min(a, b), max(a, b)) for a, b in strategy.generate_pairings(teams)
    }
    assert seen_pairs == expected_pairs


@pytest.mark.parametrize("team_count", range(2, 13))
def test_single_elimination_invariants_across_team_counts(team_count: int) -> None:
    """Single Elimination always yields n-1 real matches, zero empty pairs, and a champion."""
    teams = [TeamEntity(id=i, name=f"Team {i}") for i in range(1, team_count + 1)]
    rounds = SingleEliminationStrategy().generate(teams)

    all_matches = [m for r in rounds for m in r.matches]
    real_matches = [m for m in all_matches if not m.is_bye]
    assert len(real_matches) == team_count - 1

    # No match should ever have both teams missing in Round 1.
    for r1_match in rounds[0].matches:
        assert not (r1_match.home_team_id is None and r1_match.away_team_id is None)

    # Play out the entire bracket using BracketProgressionObserver to reach a Final winner.
    observer = BracketProgressionObserver(rounds)
    for r in rounds:
        for m in r.matches:
            if m.is_bye:
                continue
            assert m.home_team_id is not None and m.away_team_id is not None
            cmd = ReportResultCommand(m, home_score=2, away_score=1, allow_draws=False)
            cmd.execute()
            observer.on_match_completed(m)

    final_match = rounds[-1].matches[0]
    assert final_match.winner_id in {t.id for t in teams}


@pytest.mark.parametrize("team_count", range(2, 9))
def test_double_elimination_has_no_empty_round_one_pairs(team_count: int) -> None:
    """Double Elimination Round 1 assigns every slot cleanly without (None, None) pairs."""
    teams = [TeamEntity(id=i, name=f"Team {i}") for i in range(1, team_count + 1)]
    rounds = DoubleEliminationStrategy().generate(teams)
    assert len(rounds) >= (2 if team_count == 2 else 3)
    for r1_match in rounds[0].matches:
        assert not (r1_match.home_team_id is None and r1_match.away_team_id is None)


def test_true_head_to_head_tie_breaker_between_tied_teams() -> None:
    """When two teams tie on points and GD, direct head-to-head overrides goals_for."""
    teams = [
        TeamEntity(id=1, name="Alpha"),
        TeamEntity(id=2, name="Beta"),
        TeamEntity(id=3, name="Gamma"),
        TeamEntity(id=4, name="Delta"),
    ]
    # Delta: 3 pts, GD +1 | Alpha: 3 pts, GD 0, GF 1 | Beta: 3 pts, GD 0, GF 3 | Gamma: 3 pts, GD -1
    # Alpha beat Beta 1-0 directly, so Alpha must rank ahead of Beta despite lower goals_for.
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            home_score=1,
            away_score=0,
            status=MatchStatus.COMPLETED,
            winner_id=1,
        ),
        MatchEntity(
            id=2,
            round_number=1,
            home_team_id=3,
            away_team_id=1,
            home_score=1,
            away_score=0,
            status=MatchStatus.COMPLETED,
            winner_id=3,
        ),
        MatchEntity(
            id=3,
            round_number=2,
            home_team_id=2,
            away_team_id=4,
            home_score=3,
            away_score=2,
            status=MatchStatus.COMPLETED,
            winner_id=2,
        ),
        MatchEntity(
            id=4,
            round_number=2,
            home_team_id=4,
            away_team_id=3,
            home_score=2,
            away_score=0,
            status=MatchStatus.COMPLETED,
            winner_id=4,
        ),
    ]

    service = StandingsService()
    standings = service.calculate(teams, matches)
    assert [s.team_id for s in standings] == [4, 1, 2, 3]

    # Determinism: shuffled match input must yield identical standings.
    standings_reversed = service.calculate(teams, list(reversed(matches)))
    assert standings_reversed == standings


def test_standings_supports_walkover_matches() -> None:
    """Walkover awards 3 points and a win to winner_id."""
    teams = [TeamEntity(id=1, name="Team A"), TeamEntity(id=2, name="Team B")]
    matches = [
        MatchEntity(
            id=1,
            round_number=1,
            home_team_id=1,
            away_team_id=2,
            status=MatchStatus.WALKOVER,
            winner_id=2,
        )
    ]
    standings = StandingsService().calculate(teams, matches)
    assert standings[0].team_id == 2
    assert standings[0].points == 3
    assert standings[0].wins == 1
    assert standings[1].team_id == 1
    assert standings[1].losses == 1


def test_simulation_single_elimination_and_convergence() -> None:
    """Single elimination simulation propagates winners, is reproducible, and converges."""
    teams = [
        TeamEntity(id=1, name="One"),
        TeamEntity(id=2, name="Two"),
        TeamEntity(id=3, name="Three"),
    ]
    tournament = TournamentEntity(
        id=10,
        name="Knockout",
        format=TournamentFormat.SINGLE_ELIMINATION,
        status=TournamentStatus.IN_PROGRESS,
        organizer_id=1,
    )
    rounds = SingleEliminationStrategy().generate(teams)
    matches = [m for r in rounds for m in r.matches]

    sim = SimulationService()
    p1 = sim.run(tournament, teams, matches, iterations=1000, rng=random.Random(7))
    p2 = sim.run(tournament, teams, matches, iterations=1000, rng=random.Random(7))
    assert p1 == p2
    assert 99.0 <= sum(p1.values()) <= 101.0
    # Team 3 has a Round 1 bye so its win chance (~50%) exceeds Team 1/2 (~25%).
    assert p1[3] > p1[1]

    # Large N convergence around theoretical 50% for Team 3.
    p_large = sim.run(tournament, teams, matches, iterations=5000, rng=random.Random(99))
    assert abs(p_large[3] - 50.0) < 4.0

    # Invalid simulation request wrapped cleanly in Left via Either.
    invalid = sim.run_safe(tournament, teams, [], iterations=100)
    assert invalid.is_left()


def test_wired_monads_across_domain_services_and_commands() -> None:
    """BracketService, ReportResultCommand, and TournamentService use monads end-to-end."""
    bracket_service = BracketService()
    teams = [TeamEntity(id=1, name="A"), TeamEntity(id=2, name="B")]

    assert bracket_service.generate_safe(TournamentFormat.ROUND_ROBIN, [teams[0]]).is_left()
    safe_ok = bracket_service.generate_safe(TournamentFormat.ROUND_ROBIN, teams)
    assert safe_ok.is_right()

    audited = bracket_service.generate_with_audit(TournamentFormat.SINGLE_ELIMINATION, teams)
    assert len(audited.value) == 1
    assert len(audited.logs) == 1

    match = audited.value[0].matches[0]
    match.id = 42
    t_service = TournamentService()
    assert t_service.get_next_match_for_team(1, [match]).is_some()
    assert t_service.get_tournament_winner(
        TournamentFormat.SINGLE_ELIMINATION,
        teams,
        [match],
    ).is_nothing()

    cmd = ReportResultCommand(match, home_score=2, away_score=1, allow_draws=False)
    exec_writer = cmd.execute_with_audit()
    assert len(exec_writer.logs) == 1
    assert t_service.get_tournament_winner(
        TournamentFormat.SINGLE_ELIMINATION,
        teams,
        [match],
    ).get_or_else(-1) == 1

    undo_writer = cmd.undo_with_audit()
    assert match.status == MatchStatus.SCHEDULED
    assert len(undo_writer.logs) == 1
