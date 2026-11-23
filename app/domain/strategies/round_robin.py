"""Round robin tournament scheduling strategy."""

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import BracketStrategy


class RoundRobinStrategy(BracketStrategy):
    #generates round robin schedule using circle method
    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        #must have at least 2 teams to play
        if len(teams) < 2:
            raise ValidationError("round robin needs at least 2 teams")

        #make sure there are no duplicate teams
        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            raise ValidationError("duplicate teams found in tournament")

        #copy list so we dont mutate original
        pool: list[TeamEntity | None] = list(teams)

        #if odd number of teams add a bye dummy team
        has_bye = len(pool) % 2 != 0
        if has_bye:
            pool.append(None)

        total_teams = len(pool)
        rounds_count = total_teams - 1
        matches_per_round = total_teams // 2

        rounds: list[RoundEntity] = []

        #run circle rotation
        for round_idx in range(rounds_count):
            round_matches: list[MatchEntity] = []

            for match_idx in range(matches_per_round):
                home = pool[match_idx]
                away = pool[total_teams - 1 - match_idx]

                #if one of them is the bye dummy, skip creating real match
                if home is None or away is None:
                    continue

                #alternate home and away so one team doesnt always play home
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

            #rotate all teams except the first one fixed at index 0
            pool = [pool[0]] + [pool[-1]] + pool[1:-1]

        return rounds
