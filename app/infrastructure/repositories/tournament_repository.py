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

    def list_visible(
        self,
        current_user: UserModel | None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[TournamentModel]:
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
        stmt = stmt.order_by(TournamentModel.id).offset(offset).limit(limit)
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

    def delete(self, tournament: TournamentModel) -> None:
        """Delete a draft or cancelled tournament and commit."""
        self.db.delete(tournament)
        self.db.commit()

    def add_team(self, tournament: TournamentModel, team: TeamModel) -> None:
        """Associate a team with a tournament and commit."""
        tournament.teams.append(team)
        self.db.commit()
        self.db.refresh(tournament)

    def remove_team(self, tournament: TournamentModel, team: TeamModel) -> bool:
        """Remove a team from a tournament and delete it if orphaned."""
        if team not in tournament.teams:
            return False
        tournament.teams.remove(team)
        self.db.flush()
        remaining = self.db.scalar(
            select(func.count())
            .select_from(tournament_teams)
            .where(tournament_teams.c.team_id == team.id)
        )
        if not remaining:
            self.db.delete(team)
        self.db.commit()
        return True

    def count_teams(self, tournament_id: int) -> int:
        """Return total number of teams registered in the given tournament."""
        stmt = (
            select(func.count())
            .select_from(tournament_teams)
            .where(tournament_teams.c.tournament_id == tournament_id)
        )
        return int(self.db.scalar(stmt) or 0)

    def has_team_with_name(
        self,
        tournament_id: int,
        team_name: str,
        exclude_team_id: int | None = None,
    ) -> bool:
        """Check whether another team with the same name is already in the tournament."""
        normalized = team_name.strip().lower()
        stmt = (
            select(TeamModel.id)
            .join(tournament_teams, TeamModel.id == tournament_teams.c.team_id)
            .where(
                tournament_teams.c.tournament_id == tournament_id,
                func.lower(TeamModel.name) == normalized,
            )
        )
        if exclude_team_id is not None:
            stmt = stmt.where(TeamModel.id != exclude_team_id)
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
