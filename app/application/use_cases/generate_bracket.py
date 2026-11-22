"""Use case for generating and persisting a tournament bracket or schedule."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_tournament_or_404
from app.core.permissions import ensure_tournament_owner_or_admin
from app.domain.entities import TeamEntity
from app.domain.enums import TournamentFormat
from app.domain.exceptions import ValidationError
from app.domain.services.bracket_service import BracketService
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.match import BracketResponse, MatchResponse, RoundResponse


class GenerateBracketUseCase:
    """Validate tournament state, invoke the domain generator, and persist rounds."""

    def __init__(
        self,
        db: Session,
        bracket_service: BracketService | None = None,
    ) -> None:
        """Initialize the use case with a DB session and optional domain service."""
        self.db = db
        self.bracket_service = bracket_service or BracketService()

    def execute(self, tournament_id: int, current_user: UserModel) -> BracketResponse:
        """Generate rounds and matches for a tournament and return the bracket."""
        tournament_repo = TournamentRepository(self.db)
        match_repo = MatchRepository(self.db)

        tournament = get_tournament_or_404(tournament_repo, tournament_id)
        ensure_tournament_owner_or_admin(current_user, tournament)

        if match_repo.has_rounds(tournament.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bracket has already been generated for this tournament",
            )

        if tournament.status != "registration":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tournament must be in 'registration' status to generate a bracket",
            )

        teams = tournament_repo.list_teams(tournament)
        team_entities = [
            TeamEntity(id=team.id, name=team.name, captain_id=team.captain_id)
            for team in teams
        ]

        try:
            generated_rounds = self.bracket_service.generate(
                TournamentFormat(tournament.format),
                team_entities,
            )
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except NotImplementedError as exc:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail=str(exc),
            ) from exc

        persisted_rounds = match_repo.save_generated_bracket(
            tournament,
            generated_rounds,
        )

        round_responses = [
            RoundResponse(
                id=round_row.id,
                tournament_id=round_row.tournament_id,
                round_number=round_row.round_number,
                name=round_row.name,
                matches=[
                    MatchResponse.model_validate(match)
                    for match in sorted(round_row.matches, key=lambda m: m.id)
                ],
            )
            for round_row in persisted_rounds
        ]

        return BracketResponse(
            tournament_id=tournament.id,
            format=tournament.format,
            status=tournament.status,
            rounds=round_responses,
        )
