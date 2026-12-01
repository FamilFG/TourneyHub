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
        strength_mode: str = "equal",
    ) -> Either[ValidationError, dict[int, float]]:
        """Validate simulation preconditions and return Either an error or probabilities."""
        if len(teams) < 2:
            return Left(ValidationError("simulation requires at least 2 teams"))
        if iterations <= 0:
            return Left(ValidationError("simulation iterations must be positive"))
        if not matches:
            return Left(ValidationError("cannot simulate tournament with no matches"))
        if strength_mode not in ("equal", "form"):
            return Left(ValidationError("strength_mode must be 'equal' or 'form'"))

        return Right(
            self.run(
                tournament=tournament,
                teams=teams,
                matches=matches,
                iterations=iterations,
                rng=rng,
                strength_mode=strength_mode,
            )
        )

    def run(
        self,
        tournament: TournamentEntity,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        iterations: int = 10_000,
        rng: random.Random | None = None,
        strength_mode: str = "equal",
    ) -> dict[int, float]:
        """Run N simulations of remaining matches and return win percentages per team."""
        if strength_mode not in ("equal", "form"):
            raise ValidationError("strength_mode must be 'equal' or 'form'")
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

        strengths = (
            self._compute_team_strengths(teams, matches)
            if strength_mode == "form"
            else None
        )

        for _ in range(iterations):
            if tournament.format == TournamentFormat.DOUBLE_ELIMINATION:
                winner_id = self._simulate_double_elimination(
                    matches,
                    generator,
                    strengths=strengths,
                )
            elif is_knockout:
                winner_id = self._simulate_knockout(matches, generator, strengths=strengths)
            else:
                winner_id = self._simulate_round_robin(
                    teams,
                    matches,
                    unplayed_matches,
                    generator,
                    strengths=strengths,
                )

            if winner_id is not None and winner_id in wins_count:
                wins_count[winner_id] += 1

        return {
            team_id: round((count / iterations) * 100.0, 2)
            for team_id, count in wins_count.items()
        }

    def _compute_team_strengths(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
    ) -> dict[int, float]:
        """Estimate relative team strength from completed matches in the tournament."""
        completed_matches = [
            m
            for m in matches
            if m.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) and not m.is_bye
        ]
        standings = self._standings_service.calculate(teams, completed_matches)
        strengths: dict[int, float] = {team.id: 1.0 for team in teams}
        for row in standings:
            if row.played == 0:
                strengths[row.team_id] = 1.0
            else:
                points_rate = row.points / (row.played * 3.0)
                gd_factor = max(-0.5, min(0.5, row.goal_difference / (row.played * 4.0)))
                strengths[row.team_id] = max(0.35, 1.0 + points_rate + gd_factor)
        return strengths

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
        home_strength: float = 1.0,
        away_strength: float = 1.0,
    ) -> tuple[int, int]:
        if home_strength == away_strength:
            home_goals = generator.randint(0, 4)
            away_goals = generator.randint(0, 4)
            if not allow_draws:
                while home_goals == away_goals:
                    home_goals = generator.randint(0, 4)
                    away_goals = generator.randint(0, 4)
            return home_goals, away_goals

        home_share = home_strength / (home_strength + away_strength)
        draw_prob = 0.22 * (1.0 - abs(home_share - 0.5)) if allow_draws else 0.0
        roll = generator.random()
        if roll < draw_prob:
            goals = generator.randint(0, 3)
            return goals, goals

        adj = (roll - draw_prob) / (1.0 - draw_prob)
        if adj < home_share:
            away_goals = generator.randint(0, 2)
            home_goals = away_goals + generator.randint(1, 3)
            return home_goals, away_goals

        home_goals = generator.randint(0, 2)
        away_goals = home_goals + generator.randint(1, 3)
        return home_goals, away_goals

    def _simulate_round_robin(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        unplayed_matches: list[MatchEntity],
        generator: random.Random,
        strengths: dict[int, float] | None = None,
    ) -> int | None:
        simulated_matches: list[MatchEntity] = [
            m
            for m in matches
            if m.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) or m.is_bye
        ]

        for m in unplayed_matches:
            home_strength = (
                strengths.get(m.home_team_id, 1.0)
                if strengths is not None and m.home_team_id is not None
                else 1.0
            )
            away_strength = (
                strengths.get(m.away_team_id, 1.0)
                if strengths is not None and m.away_team_id is not None
                else 1.0
            )
            home_goals, away_goals = self._simulate_score(
                generator,
                allow_draws=True,
                home_strength=home_strength,
                away_strength=away_strength,
            )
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
        strengths: dict[int, float] | None = None,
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
                        home_strength = (
                            strengths.get(sim_match.home_team_id, 1.0)
                            if strengths is not None
                            else 1.0
                        )
                        away_strength = (
                            strengths.get(sim_match.away_team_id, 1.0)
                            if strengths is not None
                            else 1.0
                        )
                        home_goals, away_goals = self._simulate_score(
                            generator,
                            allow_draws=False,
                            home_strength=home_strength,
                            away_strength=away_strength,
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

    def _simulate_double_elimination(
        self,
        matches: list[MatchEntity],
        rng: random.Random,
        strengths: dict[int, float] | None = None,
    ) -> int | None:
        if not matches:
            return None

        from dataclasses import replace

        from app.domain.entities import RoundEntity
        from app.domain.services.tournament_service import BracketProgressionObserver
        from app.domain.strategies.double_elimination import DoubleEliminationStrategy

        rounds_by_number: dict[int, list[MatchEntity]] = {}
        for match in matches:
            cloned = replace(match)
            rounds_by_number.setdefault(cloned.round_number, []).append(cloned)

        ordered_numbers = sorted(rounds_by_number.keys())
        sim_rounds = [
            RoundEntity(
                round_number=r_num,
                name=f"Round {r_num}",
                matches=rounds_by_number[r_num],
                bracket_side=rounds_by_number[r_num][0].bracket_side,
            )
            for r_num in ordered_numbers
        ]
        DoubleEliminationStrategy.wire_routing(sim_rounds)
        observer = BracketProgressionObserver(sim_rounds)

        for rnd in sim_rounds:
            for match in rnd.matches:
                if match.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) or match.is_bye:
                    if match.winner_id is not None:
                        observer.on_match_completed(match)
                    continue

                if match.home_team_id is not None and match.away_team_id is not None:
                    home_strength = (
                        strengths.get(match.home_team_id, 1.0)
                        if strengths is not None
                        else 1.0
                    )
                    away_strength = (
                        strengths.get(match.away_team_id, 1.0)
                        if strengths is not None
                        else 1.0
                    )
                    home_goals, away_goals = self._simulate_score(
                        rng,
                        allow_draws=False,
                        home_strength=home_strength,
                        away_strength=away_strength,
                    )
                    match.home_score = home_goals
                    match.away_score = away_goals
                    match.winner_id = (
                        match.home_team_id
                        if home_goals > away_goals
                        else match.away_team_id
                    )
                    match.status = MatchStatus.COMPLETED
                    observer.on_match_completed(match)
                elif match.home_team_id is not None or match.away_team_id is not None:
                    match.winner_id = match.home_team_id or match.away_team_id
                    match.status = MatchStatus.COMPLETED
                    observer.on_match_completed(match)

        final_matches = sim_rounds[-1].matches
        return final_matches[0].winner_id if final_matches else None
