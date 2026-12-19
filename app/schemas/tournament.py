"""Tournament schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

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

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        """Trim surrounding whitespace before min_length validation."""
        return value.strip() if isinstance(value, str) else value


class TournamentUpdate(BaseModel):
    """Payload to update editable tournament fields."""

    name: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    status: TournamentStatusLiteral | None = None

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        """Trim surrounding whitespace before min_length validation."""
        return value.strip() if isinstance(value, str) else value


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


class TournamentSummaryResponse(BaseModel):
    """Aggregated read-only summary metrics for a tournament."""

    tournament_id: int
    tournament_name: str
    format: TournamentFormatLiteral
    status: TournamentStatusLiteral
    total_teams: int
    total_matches: int
    completed_matches: int
    remaining_matches: int
    completion_pct: float
    total_goals: int
    avg_goals_per_match: float
    walkover_count: int
    leader_team_name: str | None
    leader_points: int | None

