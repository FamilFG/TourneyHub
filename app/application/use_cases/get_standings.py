"""Use case for retrieving tournament standings."""

from sqlalchemy.orm import Session

from app.api.deps import get_visible_tournament_or_404
from app.application.use_cases._match_sync import (
    build_standing_responses,
    sync_standings,
)
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.standing_repository import StandingRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.standing import StandingResponse


class GetStandingsUseCase:
    """Return deterministic tournament standings for a visible tournament."""

    def __init__(self, db: Session) -> None:
        """Initialize the use case with an active SQLAlchemy session."""
        self.db = db

    def execute(
        self,
        tournament_id: int,
        current_user: UserModel | None,
    ) -> list[StandingResponse]:
        """Load persisted standings or initialize them if teams exist."""
        tournament_repo = TournamentRepository(self.db)
        tournament = get_visible_tournament_or_404(
            tournament_repo,
            tournament_id,
            current_user,
        )

        standing_repo = StandingRepository(self.db)
        rows = standing_repo.list_by_tournament(tournament.id)
        if rows:
            return build_standing_responses(rows)

        teams = tournament_repo.list_teams(tournament)
        if not teams:
            return []

        rounds = MatchRepository(self.db).list_rounds_with_matches(tournament.id)
        rows = sync_standings(self.db, tournament, teams, rounds, commit=True)
        return build_standing_responses(rows)
