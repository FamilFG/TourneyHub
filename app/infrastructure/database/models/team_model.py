"""Team ORM model."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base
from app.infrastructure.database.models.tournament_model import tournament_teams

if TYPE_CHECKING:
    from app.infrastructure.database.models.tournament_model import TournamentModel
    from app.infrastructure.database.models.user_model import UserModel


class TeamModel(Base):
    """Participating team entity."""

    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    captain_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    captain: Mapped["UserModel"] = relationship(back_populates="captained_teams")
    tournaments: Mapped[list["TournamentModel"]] = relationship(
        secondary=tournament_teams,
        back_populates="teams",
    )
