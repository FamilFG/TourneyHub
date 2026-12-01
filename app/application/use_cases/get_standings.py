"""Use case for retrieving tournament standings."""

from sqlalchemy.orm import Session

from app.api.deps import get_visible_tournament_or_404
from app.application.use_cases._match_sync import (
    build_standing_responses,
    models_to_domain_rounds,
)
from app.domain.entities import TeamEntity
from app.domain.services.standings_service import StandingsService
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.standing_repository import StandingRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.standing import StandingResponse


class GetStandingsUseCase:
    """Return deterministic tournament standings without mutating database state on GET."""

    def __init__(self, db: Session) -> None:
        """Initialize the use case with an active SQLAlchemy session."""
        self.db = db

    def execute(
        self,
        tournament_id: int,
        current_user: UserModel | None,
    ) -> list[StandingResponse]:
        """Load persisted standings or compute read-only preview standings in memory."""
        tournament_repo = TournamentRepository(self.db)
        tournament = get_visible_tournament_or_404(
            tournament_repo,
            tournament_id,
            current_user,
        )

        if tournament.status not in ("draft", "registration"):
            rows = StandingRepository(self.db).list_by_tournament(tournament.id)
            if rows:
                return build_standing_responses(rows)

        teams = tournament_repo.list_teams(tournament)
        if not teams:
            return []

        rounds = MatchRepository(self.db).list_rounds_with_matches(tournament.id)
        team_entities = [
            TeamEntity(id=team.id, name=team.name, captain_id=team.captain_id)
            for team in teams
        ]
        _, entity_by_id, _ = models_to_domain_rounds(
            rounds,
            tournament_format=tournament.format,
        )
        computed = StandingsService().calculate(
            team_entities,
            list(entity_by_id.values()),
        )
        return [
            StandingResponse(
                id=0,
                tournament_id=tournament.id,
                team_id=entry.team_id,
                team_name=entry.team_name,
                played=entry.played,
                wins=entry.wins,
                draws=entry.draws,
                losses=entry.losses,
                goals_for=entry.goals_for,
                goals_against=entry.goals_against,
                goal_difference=entry.goal_difference,
                points=entry.points,
                position=entry.position,
            )
            for entry in computed
        ]
