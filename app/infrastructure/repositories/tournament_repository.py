"""Database repository for tournaments and tournament team membership."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.database.models.tournament_model import (
    TournamentModel,
    tournament_teams,
)
from app.infrastructure.database.models.user_model import UserModel


class TournamentRepository:
    """Encapsulates persistence queries for TournamentModel."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active SQLAlchemy session."""
        self.db = db

    def get_by_id(self, tournament_id: int) -> TournamentModel | None:
        """Return a tournament by primary key or None."""
        return self.db.get(TournamentModel, tournament_id)

    def list_visible(self, current_user: UserModel | None) -> list[TournamentModel]:
        """Return tournaments visible to the current user (or public spectator)."""
        stmt = select(TournamentModel)
        if current_user is None:
            stmt = stmt.where(TournamentModel.status != "draft")
        elif current_user.role != "admin":
            stmt = stmt.where(
                or_(
                    TournamentModel.status != "draft",
                    TournamentModel.organizer_id == current_user.id,
                )
            )
        stmt = stmt.order_by(TournamentModel.id)
        return list(self.db.scalars(stmt))

    def create(
        self,
        name: str,
        description: str | None,
        tournament_format: str,
        organizer_id: int,
    ) -> TournamentModel:
        """Create and persist a new tournament in draft status."""
        tournament = TournamentModel(
            name=name.strip(),
            description=description,
            format=tournament_format,
            status="draft",
            organizer_id=organizer_id,
        )
        self.db.add(tournament)
        self.db.commit()
        self.db.refresh(tournament)
        return tournament

    def update(
        self,
        tournament: TournamentModel,
        updates: dict[str, object],
    ) -> TournamentModel:
        """Apply partial field updates and persist the tournament."""
        for field, value in updates.items():
            if field == "name" and isinstance(value, str):
                setattr(tournament, field, value.strip())
            else:
                setattr(tournament, field, value)
        self.db.commit()
        self.db.refresh(tournament)
        return tournament

    def add_team(self, tournament: TournamentModel, team: TeamModel) -> None:
        """Associate a team with a tournament and commit."""
        tournament.teams.append(team)
        self.db.commit()
        self.db.refresh(tournament)

    def has_team_with_name(self, tournament_id: int, team_name: str) -> bool:
        """Check whether a team with the same name is already in the tournament."""
        normalized = team_name.strip().lower()
        stmt = (
            select(TeamModel.id)
            .join(tournament_teams, TeamModel.id == tournament_teams.c.team_id)
            .where(
                tournament_teams.c.tournament_id == tournament_id,
                func.lower(TeamModel.name) == normalized,
            )
        )
        return self.db.scalar(stmt) is not None

    def list_teams(self, tournament: TournamentModel) -> list[TeamModel]:
        """Return all teams registered in the given tournament."""
        stmt = (
            select(TeamModel)
            .join(tournament_teams, TeamModel.id == tournament_teams.c.team_id)
            .where(tournament_teams.c.tournament_id == tournament.id)
            .order_by(TeamModel.id)
        )
        return list(self.db.scalars(stmt))
