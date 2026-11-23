"""Database repository for tournament standings."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain.entities import StandingEntity
from app.infrastructure.database.models.standing_model import StandingModel


class StandingRepository:
    """Encapsulates persistence queries for StandingModel."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active SQLAlchemy session."""
        self.db = db

    def list_by_tournament(self, tournament_id: int) -> list[StandingModel]:
        """Return ordered standings rows with team relationship preloaded."""
        stmt = (
            select(StandingModel)
            .options(selectinload(StandingModel.team))
            .where(StandingModel.tournament_id == tournament_id)
            .order_by(StandingModel.position, StandingModel.id)
        )
        return list(self.db.scalars(stmt))

    def replace_for_tournament(
        self,
        tournament_id: int,
        standings: list[StandingEntity],
        commit: bool = False,
    ) -> list[StandingModel]:
        """Upsert calculated standings rows for a tournament."""
        existing_rows = {
            row.team_id: row for row in self.list_by_tournament(tournament_id)
        }
        keep_team_ids = {item.team_id for item in standings}

        for team_id, row in existing_rows.items():
            if team_id not in keep_team_ids:
                self.db.delete(row)

        for item in standings:
            row = existing_rows.get(item.team_id)
            if row is None:
                row = StandingModel(
                    tournament_id=tournament_id,
                    team_id=item.team_id,
                )
                self.db.add(row)

            row.played = item.played
            row.wins = item.wins
            row.draws = item.draws
            row.losses = item.losses
            row.goals_for = item.goals_for
            row.goals_against = item.goals_against
            row.goal_difference = item.goal_difference
            row.points = item.points
            row.position = item.position

        self.db.flush()
        if commit:
            self.db.commit()

        return self.list_by_tournament(tournament_id)
