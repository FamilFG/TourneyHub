"""Match, round, and bracket schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.tournament import TournamentFormatLiteral, TournamentStatusLiteral

MatchStatusLiteral = Literal["scheduled", "live", "completed", "walkover"]


class MatchResultCreate(BaseModel):
    """Payload to report a match result."""

    home_score: int = Field(ge=0)
    away_score: int = Field(ge=0)
    status: Literal["completed", "walkover"] = "completed"
    winner_id: int | None = None
    version: int | None = Field(default=None, ge=1)


class MatchResultCorrection(BaseModel):
    """Payload to correct a previously recorded match result."""

    home_score: int = Field(ge=0)
    away_score: int = Field(ge=0)
    reason: str = Field(min_length=3, max_length=500)
    status: Literal["completed", "walkover"] = "completed"
    winner_id: int | None = None
    version: int | None = Field(default=None, ge=1)


class MatchResponse(BaseModel):
    """Match API representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tournament_id: int
    round_id: int
    home_team_id: int | None
    away_team_id: int | None
    home_score: int | None
    away_score: int | None
    status: MatchStatusLiteral
    winner_id: int | None
    version: int
    created_at: datetime


class RoundResponse(BaseModel):
    """Round representation including its matches."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tournament_id: int
    round_number: int
    name: str
    matches: list[MatchResponse] = []


class BracketResponse(BaseModel):
    """Complete tournament bracket/schedule response."""

    tournament_id: int
    format: TournamentFormatLiteral
    status: TournamentStatusLiteral
    rounds: list[RoundResponse]


class MatchResultResponse(BaseModel):
    """Response returned after reporting or correcting a match result."""

    match: MatchResponse
    tournament_status: TournamentStatusLiteral
    audit_log: list[str]
