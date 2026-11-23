"""Factory for selecting bracket generation strategies."""

from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.strategies.bracket_strategy import BracketStrategy
from app.domain.strategies.double_elimination import DoubleEliminationStrategy
from app.domain.strategies.round_robin import RoundRobinStrategy
from app.domain.strategies.single_elimination import SingleEliminationStrategy


class BracketFactory:
    #returns the right strategy based on tournament format
    @staticmethod
    def get_strategy(tournament_format: TournamentFormat) -> BracketStrategy:
        if tournament_format == TournamentFormat.ROUND_ROBIN:
            return RoundRobinStrategy()
        elif tournament_format == TournamentFormat.SINGLE_ELIMINATION:
            return SingleEliminationStrategy()
        elif tournament_format == TournamentFormat.DOUBLE_ELIMINATION:
            return DoubleEliminationStrategy()
        else:
            raise ValidationError(f"unsupported tournament format: {tournament_format}")
