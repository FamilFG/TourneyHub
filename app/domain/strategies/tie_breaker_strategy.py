"""Base interface for standings tie-breaker strategies."""

from abc import ABC, abstractmethod
from typing import Any

from app.domain.entities import MatchEntity, StandingEntity


class TieBreakerStrategy(ABC):
    #tie breaker strategies provide a sort key or compare mechanism for standings
    @abstractmethod
    def sort_key(self, standing: StandingEntity, matches: list[MatchEntity]) -> Any:
        pass
