"""Goal difference tie breaker strategy."""

from typing import Any

from app.domain.entities import MatchEntity, StandingEntity
from app.domain.strategies.tie_breaker_strategy import TieBreakerStrategy


class GoalDifferenceTieBreaker(TieBreakerStrategy):
    #ranks teams by goal difference (goals_for - goals_against)
    def sort_key(self, standing: StandingEntity, matches: list[MatchEntity]) -> Any:
        return standing.goal_difference
