"""Non-functional performance benchmark tests for the pure Python domain engine."""

import random
import time

from app.domain.entities import TeamEntity, TournamentEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus
from app.domain.services.bracket_service import BracketService
from app.domain.services.simulation_service import SimulationService
from app.domain.services.standings_service import StandingsService


def _build_teams(count: int) -> list[TeamEntity]:
    return [TeamEntity(id=idx, name=f"Team {idx:02d}") for idx in range(1, count + 1)]


def test_nfr_monte_carlo_round_robin_10k_iterations_under_threshold() -> None:
    """10,000 Round Robin simulations complete well within the 3s latency budget."""
    teams = _build_teams(4)
    tournament = TournamentEntity(
        id=1,
        name="Perf RR Cup",
        format=TournamentFormat.ROUND_ROBIN,
        status=TournamentStatus.IN_PROGRESS,
        organizer_id=1,
    )
    rounds = BracketService().generate(tournament.format, teams)
    matches = [m for r in rounds for m in r.matches]

    start = time.perf_counter()
    result = SimulationService().run_safe(
        tournament=tournament,
        teams=teams,
        matches=matches,
        iterations=10_000,
        rng=random.Random(42),
        strength_mode="equal",
    )
    elapsed = time.perf_counter() - start

    assert result.is_right()
    probs = result.value
    assert abs(sum(probs.values()) - 100.0) <= 0.5
    assert elapsed < 3.0, f"Expected < 3.0s, took {elapsed:.3f}s"


def test_nfr_monte_carlo_single_elimination_form_mode_under_threshold() -> None:
    """10,000 form-weighted Single Elimination simulations stay within budget."""
    teams = _build_teams(8)
    tournament = TournamentEntity(
        id=2,
        name="Perf SE Cup",
        format=TournamentFormat.SINGLE_ELIMINATION,
        status=TournamentStatus.IN_PROGRESS,
        organizer_id=1,
    )
    rounds = BracketService().generate(tournament.format, teams)
    matches = [m for r in rounds for m in r.matches]

    # Pre-complete one quarterfinal so form weighting exercises historical stats.
    first = matches[0]
    first.home_score = 3
    first.away_score = 0
    first.status = MatchStatus.COMPLETED
    first.winner_id = first.home_team_id

    start = time.perf_counter()
    result = SimulationService().run_safe(
        tournament=tournament,
        teams=teams,
        matches=matches,
        iterations=10_000,
        rng=random.Random(42),
        strength_mode="form",
    )
    elapsed = time.perf_counter() - start

    assert result.is_right()
    probs = result.value
    assert abs(sum(probs.values()) - 100.0) <= 0.5
    assert elapsed < 3.0, f"Expected < 3.0s, took {elapsed:.3f}s"


def test_nfr_large_round_robin_generation_and_standings_under_half_second() -> None:
    """Generating a 16-team Round Robin (120 matches) + standings takes < 0.5s."""
    teams = _build_teams(16)
    tournament = TournamentEntity(
        id=3,
        name="Perf 16-Team League",
        format=TournamentFormat.ROUND_ROBIN,
        status=TournamentStatus.IN_PROGRESS,
        organizer_id=1,
    )

    start = time.perf_counter()
    rounds = BracketService().generate(tournament.format, teams)
    matches = [m for r in rounds for m in r.matches]
    for idx, match in enumerate(matches):
        match.home_score = (idx % 4) + 1
        match.away_score = idx % 3
        match.status = MatchStatus.COMPLETED
    standings = StandingsService().calculate(teams, matches)
    elapsed = time.perf_counter() - start

    assert len(rounds) == 15
    assert len(matches) == 120
    assert len(standings) == 16
    assert elapsed < 0.5, f"Expected < 0.5s, took {elapsed:.3f}s"
