"""Monte Carlo simulation service for estimating tournament outcomes."""

import random
from collections import defaultdict

from app.domain.entities import MatchEntity, TeamEntity, TournamentEntity
from app.domain.enums import MatchStatus, TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.monads import Either, Left, Right
from app.domain.services.standings_service import StandingsService


class SimulationService:
    """Monte Carlo simulator running N iterations to estimate tournament win odds."""

    def __init__(self, standings_service: StandingsService | None = None) -> None:
        self._standings_service = standings_service or StandingsService()

    def run_safe(
        self,
        tournament: TournamentEntity,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        iterations: int = 10_000,
        rng: random.Random | None = None,
    ) -> Either[ValidationError, dict[int, float]]:
        """Validate simulation preconditions and return Either an error or probabilities."""
        if len(teams) < 2:
            return Left(ValidationError("simulation requires at least 2 teams"))
        if iterations <= 0:
            return Left(ValidationError("simulation iterations must be positive"))
        if not matches:
            return Left(ValidationError("cannot simulate tournament with no matches"))

        return Right(
            self.run(
                tournament=tournament,
                teams=teams,
                matches=matches,
                iterations=iterations,
                rng=rng,
            )
        )

    def run(
        self,
        tournament: TournamentEntity,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        iterations: int = 10_000,
        rng: random.Random | None = None,
    ) -> dict[int, float]:
        """Run N simulations of remaining matches and return win percentages per team."""
        if not teams:
            return {}

        generator = rng if rng is not None else random.Random()
        wins_count: dict[int, int] = {t.id: 0 for t in teams}
        is_knockout = tournament.format in (
            TournamentFormat.SINGLE_ELIMINATION,
            TournamentFormat.DOUBLE_ELIMINATION,
        )

        unplayed_matches = [
            m
            for m in matches
            if m.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) and not m.is_bye
        ]

        if not unplayed_matches:
            winner_id = self._resolve_finished_winner(tournament, teams, matches)
            if winner_id is not None:
                return {t.id: (100.0 if t.id == winner_id else 0.0) for t in teams}
            return {t.id: 0.0 for t in teams}

        for _ in range(iterations):
            if is_knockout:
                winner_id = self._simulate_knockout(matches, generator)
            else:
                winner_id = self._simulate_round_robin(
                    teams,
                    matches,
                    unplayed_matches,
                    generator,
                )

            if winner_id is not None and winner_id in wins_count:
                wins_count[winner_id] += 1

        return {
            team_id: round((count / iterations) * 100.0, 2)
            for team_id, count in wins_count.items()
        }

    def _resolve_finished_winner(
        self,
        tournament: TournamentEntity,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
    ) -> int | None:
        if tournament.format in (
            TournamentFormat.SINGLE_ELIMINATION,
            TournamentFormat.DOUBLE_ELIMINATION,
        ) and matches:
            final_match = max(matches, key=lambda m: (m.round_number, m.id or 0))
            if final_match.winner_id is not None:
                return final_match.winner_id

        actual_standings = self._standings_service.calculate(teams, matches)
        if actual_standings:
            return actual_standings[0].team_id
        return None

    def _simulate_score(
        self,
        generator: random.Random,
        allow_draws: bool,
    ) -> tuple[int, int]:
        home_goals = generator.randint(0, 4)
        away_goals = generator.randint(0, 4)
        if not allow_draws:
            while home_goals == away_goals:
                home_goals = generator.randint(0, 4)
                away_goals = generator.randint(0, 4)
        return home_goals, away_goals

    def _simulate_round_robin(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        unplayed_matches: list[MatchEntity],
        generator: random.Random,
    ) -> int | None:
        simulated_matches: list[MatchEntity] = [
            m
            for m in matches
            if m.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) or m.is_bye
        ]

        for m in unplayed_matches:
            home_goals, away_goals = self._simulate_score(generator, allow_draws=True)
            winner = (
                m.home_team_id
                if home_goals > away_goals
                else (m.away_team_id if away_goals > home_goals else None)
            )
            simulated_matches.append(
                MatchEntity(
                    id=m.id,
                    round_number=m.round_number,
                    home_team_id=m.home_team_id,
                    away_team_id=m.away_team_id,
                    home_score=home_goals,
                    away_score=away_goals,
                    status=MatchStatus.COMPLETED,
                    winner_id=winner,
                )
            )

        standings = self._standings_service.calculate(teams, simulated_matches)
        if standings:
            return standings[0].team_id
        return None

    def _simulate_knockout(
        self,
        matches: list[MatchEntity],
        generator: random.Random,
    ) -> int | None:
        if not matches:
            return None

        by_round: dict[int, list[MatchEntity]] = defaultdict(list)
        for m in matches:
            by_round[m.round_number].append(
                MatchEntity(
                    id=m.id,
                    round_number=m.round_number,
                    home_team_id=m.home_team_id,
                    away_team_id=m.away_team_id,
                    home_score=m.home_score,
                    away_score=m.away_score,
                    status=m.status,
                    winner_id=m.winner_id,
                    next_match_index=m.next_match_index,
                    is_bye=m.is_bye,
                )
            )

        ordered_rounds = [by_round[rn] for rn in sorted(by_round.keys())]

        for r_idx, round_matches in enumerate(ordered_rounds):
            has_next = r_idx < len(ordered_rounds) - 1
            for m_idx, sim_match in enumerate(round_matches):
                if (
                    not sim_match.is_bye
                    and sim_match.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER)
                ):
                    if sim_match.home_team_id is not None and sim_match.away_team_id is not None:
                        home_goals, away_goals = self._simulate_score(
                            generator,
                            allow_draws=False,
                        )
                        sim_match.home_score = home_goals
                        sim_match.away_score = away_goals
                        sim_match.status = MatchStatus.COMPLETED
                        sim_match.winner_id = (
                            sim_match.home_team_id
                            if home_goals > away_goals
                            else sim_match.away_team_id
                        )
                    elif sim_match.home_team_id is not None or sim_match.away_team_id is not None:
                        sim_match.status = MatchStatus.COMPLETED
                        sim_match.winner_id = (
                            sim_match.home_team_id
                            if sim_match.home_team_id is not None
                            else sim_match.away_team_id
                        )

                if has_next and sim_match.winner_id is not None:
                    next_idx = (
                        sim_match.next_match_index
                        if sim_match.next_match_index is not None
                        else m_idx // 2
                    )
                    next_round = ordered_rounds[r_idx + 1]
                    if next_idx < len(next_round):
                        target = next_round[next_idx]
                        if m_idx % 2 == 0 and target.home_team_id is None:
                            target.home_team_id = sim_match.winner_id
                        elif m_idx % 2 == 1 and target.away_team_id is None:
                            target.away_team_id = sim_match.winner_id

        final_matches = ordered_rounds[-1]
        if final_matches:
            return final_matches[0].winner_id
        return None
