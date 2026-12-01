"""Database repository for teams."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.database.models.tournament_model import (
    TournamentModel,
    tournament_teams,
)


class TeamRepository:
    """Encapsulates persistence queries for TeamModel."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active SQLAlchemy session."""
        self.db = db

    def get_by_id(self, team_id: int) -> TeamModel | None:
        """Return a team by primary key or None."""
        return self.db.get(TeamModel, team_id)

    def list_tournaments(self, team_id: int) -> list[TournamentModel]:
        """Return tournaments that this team is registered in."""
        stmt = (
            select(TournamentModel)
            .join(tournament_teams, TournamentModel.id == tournament_teams.c.tournament_id)
            .where(tournament_teams.c.team_id == team_id)
            .order_by(TournamentModel.id)
        )
        return list(self.db.scalars(stmt))

    def create(
        self,
        name: str,
        captain_id: int,
        commit: bool = True,
    ) -> TeamModel:
        """Create a team record, flushing or committing based on commit flag."""
        team = TeamModel(name=name.strip(), captain_id=captain_id)
        self.db.add(team)
        if commit:
            self.db.commit()
            self.db.refresh(team)
        else:
            self.db.flush()
        return team

    def update(self, team: TeamModel, name: str | None = None) -> TeamModel:
        """Update mutable team fields and persist changes."""
        if name is not None:
            team.name = name.strip()
        self.db.commit()
        self.db.refresh(team)
        return team
