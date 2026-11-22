"""Round ORM model."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.database.models.match_model import MatchModel
    from app.infrastructure.database.models.tournament_model import TournamentModel


class RoundModel(Base):
    """Ordered round or stage within a tournament."""

    __tablename__ = "rounds"
    __table_args__ = (
        UniqueConstraint("tournament_id", "round_number", name="uq_round_tournament_number"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    tournament_id: Mapped[int] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)

    tournament: Mapped["TournamentModel"] = relationship(back_populates="rounds")
    matches: Mapped[list["MatchModel"]] = relationship(
        back_populates="round",
        cascade="all, delete-orphan",
    )
