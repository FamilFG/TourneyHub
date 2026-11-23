"""Bracket service using Strategy and Factory patterns."""

from app.domain.entities import RoundEntity, TeamEntity
from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.monads import Either, Left, Right, Writer
from app.domain.services.bracket_factory import BracketFactory


class BracketService:
    """Selects and executes the appropriate bracket strategy for a tournament format."""

    def __init__(self, factory: type[BracketFactory] = BracketFactory) -> None:
        self._factory = factory

    def validate_participants(
        self,
        teams: list[TeamEntity],
    ) -> Either[ValidationError, list[TeamEntity]]:
        """Validate participant count and uniqueness, returning Either an error or teams."""
        if not teams or len(teams) < 2:
            return Left(ValidationError("at least 2 teams are required"))

        team_ids = [t.id for t in teams]
        if len(team_ids) != len(set(team_ids)):
            return Left(ValidationError("duplicate teams found in tournament"))

        return Right(list(teams))

    def generate(
        self,
        tournament_format: TournamentFormat,
        teams: list[TeamEntity],
    ) -> list[RoundEntity]:
        """Validate participants and generate rounds for the requested format."""
        validation = self.validate_participants(teams)
        if validation.is_left():
            assert isinstance(validation, Left)
            raise validation.value

        strategy = self._factory.get_strategy(tournament_format)
        return strategy.generate(teams)

    def generate_safe(
        self,
        tournament_format: TournamentFormat,
        teams: list[TeamEntity],
    ) -> Either[ValidationError, list[RoundEntity]]:
        """Generate rounds safely using Either without raising ValidationError."""

        def _run(valid_teams: list[TeamEntity]) -> Either[ValidationError, list[RoundEntity]]:
            try:
                strategy = self._factory.get_strategy(tournament_format)
                return Right(strategy.generate(valid_teams))
            except ValidationError as exc:
                return Left(exc)

        return self.validate_participants(teams).bind(_run)

    def generate_with_audit(
        self,
        tournament_format: TournamentFormat,
        teams: list[TeamEntity],
    ) -> Writer[list[RoundEntity]]:
        """Generate rounds and return them wrapped in a Writer audit log."""
        rounds = self.generate(tournament_format, teams)
        message = (
            f"Generated {tournament_format.value} bracket for "
            f"{len(teams)} teams across {len(rounds)} rounds"
        )
        return Writer(rounds, [message])
