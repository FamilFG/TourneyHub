"""Double elimination tournament strategy with winners and losers brackets."""

import math

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import BracketStrategy


class DoubleEliminationStrategy(BracketStrategy):
    #generates double elimination brackets with winners and losers paths
    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        #needs at least 2 teams
        if len(teams) < 2:
            raise ValidationError("double elimination needs at least 2 teams")

        #check duplicates
        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")

        total_teams = len(teams)
        bracket_size = 1 << (total_teams - 1).bit_length()
        wb_rounds = int(math.log2(bracket_size))

        seeded_pool: list[TeamEntity | None] = list(teams)
        byes_needed = bracket_size - total_teams
        for _ in range(byes_needed):
            seeded_pool.append(None)

        rounds: list[RoundEntity] = []

        #1. winners bracket rounds
        matches_in_round = bracket_size // 2
        for r_idx in range(wb_rounds):
            wb_matches: list[MatchEntity] = []
            name = f"Winners Bracket - Round {r_idx + 1}"
            if r_idx == wb_rounds - 1:
                name = "Winners Bracket Final"

            for m_idx in range(matches_in_round):
                if r_idx == 0:
                    home = seeded_pool[m_idx * 2]
                    away = seeded_pool[m_idx * 2 + 1]
                    is_bye = (home is None) or (away is None)
                    winner_id = None
                    status = MatchStatus.SCHEDULED

                    if is_bye:
                        real_team = home if home is not None else away
                        winner_id = real_team.id if real_team else None
                        status = MatchStatus.COMPLETED

                    wb_matches.append(
                        MatchEntity(
                            id=None,
                            round_number=r_idx + 1,
                            home_team_id=home.id if home else None,
                            away_team_id=away.id if away else None,
                            status=status,
                            winner_id=winner_id,
                            is_bye=is_bye,
                        )
                    )
                else:
                    wb_matches.append(
                        MatchEntity(
                            id=None,
                            round_number=r_idx + 1,
                            home_team_id=None,
                            away_team_id=None,
                            status=MatchStatus.SCHEDULED,
                            winner_id=None,
                            is_bye=False,
                        )
                    )

            rounds.append(RoundEntity(round_number=r_idx + 1, name=name, matches=wb_matches))
            matches_in_round //= 2

        #2. losers bracket preliminary round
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

        #3. grand final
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
