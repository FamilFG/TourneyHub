"""Single elimination knockout tournament strategy."""

import math

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import BracketStrategy


class SingleEliminationStrategy(BracketStrategy):
    #generates knockout bracket for single elimination
    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        #knockout needs at least 2 teams
        if len(teams) < 2:
            raise ValidationError("single elimination needs at least 2 teams")

        #check duplicates
        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")

        total_teams = len(teams)

        #find the next power of 2 (e.g. 3 -> 4, 5 -> 8)
        bracket_size = 1 << (total_teams - 1).bit_length()
        total_rounds = int(math.log2(bracket_size))

        #pad with byes if count isnt power of 2
        seeded_pool: list[TeamEntity | None] = list(teams)
        byes_needed = bracket_size - total_teams
        for _ in range(byes_needed):
            seeded_pool.append(None)

        rounds: list[RoundEntity] = []

        #first build the structure of all rounds
        matches_in_round = bracket_size // 2

        for round_idx in range(total_rounds):
            round_matches: list[MatchEntity] = []

            #pick friendly round name based on remaining teams
            name = self._get_round_name(round_idx, total_rounds, matches_in_round)

            for match_idx in range(matches_in_round):
                if round_idx == 0:
                    #round 1 takes teams from the seeded pool
                    home = seeded_pool[match_idx * 2]
                    away = seeded_pool[match_idx * 2 + 1]

                    #if one team is None, its a bye match
                    is_bye = (home is None) or (away is None)
                    winner_id = None
                    status = MatchStatus.SCHEDULED

                    if is_bye:
                        #the real team gets a free pass to round 2
                        real_team = home if home is not None else away
                        winner_id = real_team.id if real_team else None
                        status = MatchStatus.COMPLETED

                    round_matches.append(
                        MatchEntity(
                            id=None,
                            round_number=round_idx + 1,
                            home_team_id=home.id if home else None,
                            away_team_id=away.id if away else None,
                            status=status,
                            winner_id=winner_id,
                            is_bye=is_bye,
                        )
                    )
                else:
                    #later rounds start empty, winners advance into them
                    round_matches.append(
                        MatchEntity(
                            id=None,
                            round_number=round_idx + 1,
                            home_team_id=None,
                            away_team_id=None,
                            status=MatchStatus.SCHEDULED,
                            winner_id=None,
                            is_bye=False,
                        )
                    )

            rounds.append(
                RoundEntity(
                    round_number=round_idx + 1,
                    name=name,
                    matches=round_matches,
                )
            )

            #next round has half as many matches
            matches_in_round //= 2

        #link round 1 bye winners directly into round 2 slots
        if total_rounds > 1:
            for i, r1_match in enumerate(rounds[0].matches):
                if r1_match.is_bye and r1_match.winner_id is not None:
                    next_match_idx = i // 2
                    target_match = rounds[1].matches[next_match_idx]

                    #even index takes home slot, odd takes away slot
                    if i % 2 == 0:
                        target_match.home_team_id = r1_match.winner_id
                    else:
                        target_match.away_team_id = r1_match.winner_id

        return rounds

    #helper to give clean names like Final, Semifinals etc
    def _get_round_name(self, round_idx: int, total_rounds: int, matches_count: int) -> str:
        rounds_from_end = total_rounds - 1 - round_idx

        if rounds_from_end == 0:
            return "Final"
        elif rounds_from_end == 1:
            return "Semifinals"
        elif rounds_from_end == 2:
            return "Quarterfinals"
        else:
            return f"Round {round_idx + 1}"
