"""Use case for retrieving a tournament bracket or schedule."""

from sqlalchemy.orm import Session

from app.api.deps import get_visible_tournament_or_404
from app.application.use_cases._match_sync import build_bracket_response
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.match import BracketResponse


class GetBracketUseCase:
    """Return ordered rounds and matches for a visible tournament."""

    def __init__(self, db: Session) -> None:
        """Initialize the use case with an active SQLAlchemy session."""
        self.db = db

    def execute(
        self,
        tournament_id: int,
        current_user: UserModel | None,
    ) -> BracketResponse:
        """Fetch visible tournament and return its full bracket structure."""
        tournament = get_visible_tournament_or_404(
            TournamentRepository(self.db),
            tournament_id,
            current_user,
        )
        rounds = MatchRepository(self.db).list_rounds_with_matches(tournament.id)
        return build_bracket_response(tournament, rounds)
