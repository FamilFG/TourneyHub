"""Bracket service refactored to use Strategy and Factory patterns (LC11)."""

from app.domain.entities import RoundEntity, TeamEntity
from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.services.bracket_factory import BracketFactory


class BracketService:
    #refactored from if/elif branching to strategy+factory pattern
    def __init__(self, factory: type[BracketFactory] = BracketFactory):
        self._factory = factory

    def generate(self, tournament_format: TournamentFormat, teams: list[TeamEntity]) -> list[RoundEntity]:
        #validate teams exist
        if not teams or len(teams) < 2:
            raise ValidationError("at least 2 teams are required")

        #get strategy from factory without hardcoded if/elif chains in this service
        strategy = self._factory.get_strategy(tournament_format)
        return strategy.generate(teams)
