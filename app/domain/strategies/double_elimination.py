"""Double elimination tournament strategy with winners and losers brackets."""

import math

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import (
    BracketStrategy,
    advance_round_one_byes,
    build_knockout_round_one,
)


class DoubleEliminationStrategy(BracketStrategy):
    """Generates double-elimination brackets with winners, losers, and grand final rounds."""

    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        if len(teams) < 2:
            raise ValidationError("double elimination needs at least 2 teams")

        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")

        total_teams = len(teams)
        bracket_size = 1 << (total_teams - 1).bit_length()
        wb_rounds = int(math.log2(bracket_size))

        rounds: list[RoundEntity] = []
        matches_in_round = bracket_size // 2

        for r_idx in range(wb_rounds):
            name = (
                "Winners Bracket Final"
                if r_idx == wb_rounds - 1
                else f"Winners Bracket - Round {r_idx + 1}"
            )
            has_next_wb = r_idx < wb_rounds - 1

            if r_idx == 0:
                wb_matches = build_knockout_round_one(
                    teams=teams,
                    bracket_size=bracket_size,
                    has_next_round=has_next_wb,
                )
            else:
                wb_matches = [
                    MatchEntity(
                        id=None,
                        round_number=r_idx + 1,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                        winner_id=None,
                        next_match_index=(m_idx // 2) if has_next_wb else None,
                        is_bye=False,
                    )
                    for m_idx in range(matches_in_round)
                ]

            rounds.append(RoundEntity(round_number=r_idx + 1, name=name, matches=wb_matches))
            matches_in_round //= 2

        if wb_rounds > 1:
            advance_round_one_byes(rounds[:wb_rounds])

        lb_round_number = wb_rounds + 1
        rounds.append(
            RoundEntity(
                round_number=lb_round_number,
                name="Losers Bracket - Round 1",
                matches=[
                    MatchEntity(
                        id=None,
                        round_number=lb_round_number,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                    )
                ],
            )
        )

        gf_round_number = lb_round_number + 1
        rounds.append(
            RoundEntity(
                round_number=gf_round_number,
                name="Grand Final",
                matches=[
                    MatchEntity(
                        id=None,
                        round_number=gf_round_number,
                        home_team_id=None,
                        away_team_id=None,
                        status=MatchStatus.SCHEDULED,
                    )
                ],
            )
        )

        return rounds
