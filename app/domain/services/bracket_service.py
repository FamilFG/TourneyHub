"""Initial baseline bracket service for LC11 refactoring demo."""

from app.domain.entities import TeamEntity, RoundEntity
from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.strategies.round_robin import RoundRobinStrategy
from app.domain.strategies.single_elimination import SingleEliminationStrategy


class BracketService:
    #initial version using if/elif branching
    #we will refactor this to strategy+factory pattern later for LC11
    def generate(self, tournament_format: TournamentFormat, teams: list[TeamEntity]) -> list[RoundEntity]:
        #validate teams exist
        if not teams or len(teams) < 2:
            raise ValidationError("at least 2 teams are required")

        #simple branching for now
        if tournament_format == TournamentFormat.ROUND_ROBIN:
            strategy = RoundRobinStrategy()
            return strategy.generate(teams)
        elif tournament_format == TournamentFormat.SINGLE_ELIMINATION:
            strategy = SingleEliminationStrategy()
            return strategy.generate(teams)
        else:
            raise ValidationError(f"unsupported tournament format: {tournament_format}")
