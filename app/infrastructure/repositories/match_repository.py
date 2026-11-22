"""Database repository for rounds and matches."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain.entities import RoundEntity
from app.infrastructure.database.models.match_model import MatchModel
from app.infrastructure.database.models.round_model import RoundModel
from app.infrastructure.database.models.tournament_model import TournamentModel


class MatchRepository:
    """Encapsulates persistence queries for RoundModel and MatchModel."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active SQLAlchemy session."""
        self.db = db

    def get_by_id(self, match_id: int) -> MatchModel | None:
        """Return a match by primary key or None."""
        return self.db.get(MatchModel, match_id)

    def list_by_tournament(self, tournament_id: int) -> list[MatchModel]:
        """Return all matches in a tournament ordered by round number and ID."""
        stmt = (
            select(MatchModel)
            .join(RoundModel, MatchModel.round_id == RoundModel.id)
            .where(MatchModel.tournament_id == tournament_id)
            .order_by(RoundModel.round_number, MatchModel.id)
        )
        return list(self.db.scalars(stmt))

    def list_rounds_with_matches(self, tournament_id: int) -> list[RoundModel]:
        """Return ordered tournament rounds with their matches preloaded."""
        stmt = (
            select(RoundModel)
            .options(selectinload(RoundModel.matches))
            .where(RoundModel.tournament_id == tournament_id)
            .order_by(RoundModel.round_number)
        )
        return list(self.db.scalars(stmt))

    def has_rounds(self, tournament_id: int) -> bool:
        """Return True if rounds have already been generated for the tournament."""
        stmt = (
            select(RoundModel.id)
            .where(RoundModel.tournament_id == tournament_id)
            .limit(1)
        )
        return self.db.scalar(stmt) is not None

    def save_generated_bracket(
        self,
        tournament: TournamentModel,
        generated_rounds: list[RoundEntity],
    ) -> list[RoundModel]:
        """Persist generated rounds/matches atomically and mark tournament seeded."""
        try:
            for round_entity in generated_rounds:
                round_model = RoundModel(
                    tournament_id=tournament.id,
                    round_number=round_entity.round_number,
                    name=round_entity.name,
                )
                self.db.add(round_model)
                self.db.flush()

                for match_entity in round_entity.matches:
                    match_model = MatchModel(
                        tournament_id=tournament.id,
                        round_id=round_model.id,
                        home_team_id=match_entity.home_team_id,
                        away_team_id=match_entity.away_team_id,
                        home_score=match_entity.home_score,
                        away_score=match_entity.away_score,
                        status=match_entity.status.value,
                        winner_id=match_entity.winner_id,
                    )
                    self.db.add(match_model)

            tournament.status = "seeded"
            self.db.commit()
            self.db.refresh(tournament)
        except Exception:
            self.db.rollback()
            raise

        return self.list_rounds_with_matches(tournament.id)
