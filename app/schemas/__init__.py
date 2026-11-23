"""Pydantic request and response schemas."""

from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.match import (
    BracketResponse,
    MatchResponse,
    MatchResultCorrection,
    MatchResultCreate,
    MatchResultResponse,
    RoundResponse,
)
from app.schemas.standing import StandingResponse
from app.schemas.team import TeamCreate, TeamResponse, TeamUpdate
from app.schemas.tournament import (
    TournamentCreate,
    TournamentResponse,
    TournamentUpdate,
)
from app.schemas.user import UserResponse, UserUpdateRequest

__all__ = [
    "BracketResponse",
    "LoginRequest",
    "MatchResponse",
    "MatchResultCorrection",
    "MatchResultCreate",
    "MatchResultResponse",
    "RegisterRequest",
    "RoundResponse",
    "StandingResponse",
    "TeamCreate",
    "TeamResponse",
    "TeamUpdate",
    "TokenResponse",
    "TournamentCreate",
    "TournamentResponse",
    "TournamentUpdate",
    "UserResponse",
    "UserUpdateRequest",
]
