"""Base interface for tournament bracket strategies."""

from abc import ABC, abstractmethod

from app.domain.entities import RoundEntity, TeamEntity


class BracketStrategy(ABC):
    #all tournament strategies must implement this generate method
    @abstractmethod
    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        pass
