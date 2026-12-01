"""Tournament ORM model and tournament-team association table."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime, ForeignKey, String, Table, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.database.models.audit_log_model import AuditLogModel
    from app.infrastructure.database.models.match_model import MatchModel
    from app.infrastructure.database.models.round_model import RoundModel
    from app.infrastructure.database.models.standing_model import StandingModel
    from app.infrastructure.database.models.team_model import TeamModel
    from app.infrastructure.database.models.user_model import UserModel

tournament_teams = Table(
    "tournament_teams",
    Base.metadata,
    Column(
        "tournament_id",
        ForeignKey("tournaments.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "team_id",
        ForeignKey("teams.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "registered_at",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    ),
)


class TournamentModel(Base):
    """Tournament entity."""

    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    format: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    organizer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    organizer: Mapped["UserModel"] = relationship(back_populates="organized_tournaments")
    teams: Mapped[list["TeamModel"]] = relationship(
        secondary=tournament_teams,
        back_populates="tournaments",
    )
    rounds: Mapped[list["RoundModel"]] = relationship(
        back_populates="tournament",
        cascade="all, delete-orphan",
    )
    matches: Mapped[list["MatchModel"]] = relationship(
        back_populates="tournament",
        cascade="all, delete-orphan",
    )
    standings: Mapped[list["StandingModel"]] = relationship(
        back_populates="tournament",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list["AuditLogModel"]] = relationship(
        cascade="all, delete-orphan",
    )
