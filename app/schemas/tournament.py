"""Tournament schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TournamentFormatLiteral = Literal[
    "round_robin",
    "single_elimination",
    "double_elimination",
]
TournamentStatusLiteral = Literal[
    "draft",
    "registration",
    "seeded",
    "in_progress",
    "finished",
    "cancelled",
]


class TournamentCreate(BaseModel):
    """Payload to create a new tournament."""

    name: str = Field(min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    format: TournamentFormatLiteral


class TournamentUpdate(BaseModel):
    """Payload to update editable tournament fields."""

    name: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TournamentStatusLiteral | None = None


class TournamentResponse(BaseModel):
    """Tournament API representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    format: TournamentFormatLiteral
    status: TournamentStatusLiteral
    organizer_id: int
    created_at: datetime
