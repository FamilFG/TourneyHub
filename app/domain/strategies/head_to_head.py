"""Head-to-head tie breaker strategy."""

from typing import Any

from app.domain.entities import MatchEntity, StandingEntity
from app.domain.enums import MatchStatus
from app.domain.strategies.tie_breaker_strategy import TieBreakerStrategy


class HeadToHeadTieBreaker(TieBreakerStrategy):
    #ranks teams by points and goal difference in direct matches between them
    def sort_key(self, standing: StandingEntity, matches: list[MatchEntity]) -> Any:
        team_id = standing.team_id
        h2h_points = 0
        h2h_gd = 0

        for match in matches:
            if match.status != MatchStatus.COMPLETED:
                continue

            #only consider matches this team played in
            if match.home_team_id == team_id and match.home_score is not None and match.away_score is not None:
                h2h_gd += (match.home_score - match.away_score)
                if match.home_score > match.away_score:
                    h2h_points += 3
                elif match.home_score == match.away_score:
                    h2h_points += 1
            elif match.away_team_id == team_id and match.home_score is not None and match.away_score is not None:
                h2h_gd += (match.away_score - match.home_score)
                if match.away_score > match.home_score:
                    h2h_points += 3
                elif match.away_score == match.home_score:
                    h2h_points += 1

        return (h2h_points, h2h_gd)
