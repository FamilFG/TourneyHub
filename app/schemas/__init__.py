"""Pydantic request and response schemas."""

from app.schemas.audit import AuditLogEntryResponse
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.features import FeatureFlagsResponse
from app.schemas.match import (
    BracketResponse,
    MatchResponse,
    MatchResultCorrection,
    MatchResultCreate,
    MatchResultResponse,
    RoundResponse,
)
from app.schemas.simulation import (
    HypotheticalMatchResult,
    SimulationHistoryPoint,
    SimulationResponse,
    SimulationRunRequest,
    TeamProbabilityDelta,
    TeamProbabilityResponse,
    WhatIfSimulationRequest,
    WhatIfSimulationResponse,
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
    "AuditLogEntryResponse",
    "BracketResponse",
    "FeatureFlagsResponse",
    "HypotheticalMatchResult",
    "LoginRequest",
    "MatchResponse",
    "MatchResultCorrection",
    "MatchResultCreate",
    "MatchResultResponse",
    "RegisterRequest",
    "RoundResponse",
    "SimulationHistoryPoint",
    "SimulationResponse",
    "SimulationRunRequest",
    "StandingResponse",
    "TeamCreate",
    "TeamProbabilityDelta",
    "TeamProbabilityResponse",
    "TeamResponse",
    "TeamUpdate",
    "TokenResponse",
    "TournamentCreate",
    "TournamentResponse",
    "TournamentUpdate",
    "UserResponse",
    "UserUpdateRequest",
    "WhatIfSimulationRequest",
    "WhatIfSimulationResponse",
]
