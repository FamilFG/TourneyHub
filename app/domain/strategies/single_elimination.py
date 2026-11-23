"""Single elimination knockout tournament strategy."""

import math

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import (
    BracketStrategy,
    advance_round_one_byes,
    build_knockout_round_one,
)


class SingleEliminationStrategy(BracketStrategy):
    """Generates a single-elimination knockout bracket with automatic bye handling."""

    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        if len(teams) < 2:
            raise ValidationError("single elimination needs at least 2 teams")

        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")

        total_teams = len(teams)
        bracket_size = 1 << (total_teams - 1).bit_length()
        total_rounds = int(math.log2(bracket_size))

        rounds: list[RoundEntity] = []
        matches_in_round = bracket_size // 2

        for round_idx in range(total_rounds):
            name = self._get_round_name(round_idx, total_rounds)
            has_next_round = round_idx < total_rounds - 1

            if round_idx == 0:
                round_matches = build_knockout_round_one(
                    teams=teams,
                    bracket_size=bracket_size,
                    has_next_round=has_next_round,
                )
            else:
                round_matches = [
                    MatchEntity(
                        id=None,
                        round_number=round_idx + 1,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                        winner_id=None,
                        next_match_index=(match_idx // 2) if has_next_round else None,
                        is_bye=False,
                    )
                    for match_idx in range(matches_in_round)
                ]

            rounds.append(
                RoundEntity(
                    round_number=round_idx + 1,
                    name=name,
                    matches=round_matches,
                )
            )
            matches_in_round //= 2

        advance_round_one_byes(rounds)
        return rounds

    def _get_round_name(self, round_idx: int, total_rounds: int) -> str:
        rounds_from_end = total_rounds - 1 - round_idx
        names = {
            0: "Final",
            1: "Semifinals",
            2: "Quarterfinals",
            3: "Round of 16",
        }
        return names.get(rounds_from_end, f"Round {round_idx + 1}")
