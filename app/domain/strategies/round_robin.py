"""Round robin tournament scheduling strategy."""

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.monads import ListMonad
from app.domain.strategies.bracket_strategy import BracketStrategy


class RoundRobinStrategy(BracketStrategy):
    """Generates round-robin schedules using the circle method (Berger rotation)."""

    def _validate_teams(self, teams: list[TeamEntity]) -> list[int]:
        if len(teams) < 2:
            raise ValidationError("round robin needs at least 2 teams")

        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")
        return team_ids

    def generate_pairings(self, teams: list[TeamEntity]) -> list[tuple[int, int]]:
        """Generate all unique unordered team ID pairings via ListMonad.bind."""
        team_ids = self._validate_teams(teams)
        return (
            ListMonad(list(enumerate(team_ids)))
            .bind(
                lambda item: ListMonad(
                    [(item[1], other_id) for other_id in team_ids[item[0] + 1 :]]
                )
            )
            .to_list()
        )

    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        self._validate_teams(teams)

        pool: list[TeamEntity | None] = list(teams)
        if len(pool) % 2 != 0:
            pool.append(None)

        total_teams = len(pool)
        rounds_count = total_teams - 1
        matches_per_round = total_teams // 2
        rounds: list[RoundEntity] = []

        for round_idx in range(rounds_count):
            round_matches: list[MatchEntity] = []

            for match_idx in range(matches_per_round):
                home = pool[match_idx]
                away = pool[total_teams - 1 - match_idx]
                if home is None or away is None:
                    continue

                if round_idx % 2 == 1:
                    home, away = away, home

                round_matches.append(
                    MatchEntity(
                        id=None,
                        round_number=round_idx + 1,
                        home_team_id=home.id,
                        away_team_id=away.id,
                        status=MatchStatus.SCHEDULED,
                    )
                )

            rounds.append(
                RoundEntity(
                    round_number=round_idx + 1,
                    name=f"Round {round_idx + 1}",
                    matches=round_matches,
                )
            )
            pool = [pool[0]] + [pool[-1]] + pool[1:-1]

        return rounds
