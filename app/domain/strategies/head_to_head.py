"""Head-to-head tie breaker strategy."""

from app.domain.entities import MatchEntity, StandingEntity
from app.domain.enums import MatchStatus
from app.domain.strategies.tie_breaker_strategy import TieBreakerStrategy


class HeadToHeadTieBreaker(TieBreakerStrategy):
    """Ranks tied teams by points and goal difference in matches between themselves."""

    def sort_key(
        self,
        standing: StandingEntity,
        matches: list[MatchEntity],
        tied_team_ids: set[int] | None = None,
    ) -> tuple[int, int]:
        team_id = standing.team_id
        h2h_points = 0
        h2h_gd = 0

        for match in matches:
            if match.is_bye or match.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER):
                continue
            if match.home_team_id is None or match.away_team_id is None:
                continue
            if team_id not in (match.home_team_id, match.away_team_id):
                continue
            if tied_team_ids is not None and (
                match.home_team_id not in tied_team_ids
                or match.away_team_id not in tied_team_ids
            ):
                continue

            if match.status == MatchStatus.WALKOVER:
                if match.winner_id == team_id:
                    h2h_points += 3
                if match.home_score is not None and match.away_score is not None:
                    diff = match.home_score - match.away_score
                    h2h_gd += diff if match.home_team_id == team_id else -diff
                continue

            if match.home_score is None or match.away_score is None:
                continue

            diff = match.home_score - match.away_score
            if match.home_team_id == team_id:
                h2h_gd += diff
                if match.home_score > match.away_score:
                    h2h_points += 3
                elif match.home_score == match.away_score:
                    h2h_points += 1
            else:
                h2h_gd -= diff
                if match.away_score > match.home_score:
                    h2h_points += 3
                elif match.away_score == match.home_score:
                    h2h_points += 1

        return (h2h_points, h2h_gd)
