"""Monte Carlo simulation request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.tournament import TournamentFormatLiteral, TournamentStatusLiteral

StrengthModeLiteral = Literal["equal", "form"]


class SimulationRunRequest(BaseModel):
    """Parameters for triggering a tournament Monte Carlo simulation."""

    iterations: int = Field(default=10_000, ge=100, le=50_000)
    seed: int | None = None
    strength_mode: StrengthModeLiteral = "equal"


class TeamProbabilityResponse(BaseModel):
    """Estimated win probability for a single team."""

    team_id: int
    team_name: str
    win_probability: float


class SimulationHistoryPoint(BaseModel):
    """Snapshot of team win probabilities recorded at a point in the tournament."""

    completed_matches: int
    label: str
    probabilities: dict[int, float]
    recorded_at: datetime


class SimulationResponse(BaseModel):
    """Complete Monte Carlo simulation result with metadata and history."""

    tournament_id: int
    format: TournamentFormatLiteral
    status: TournamentStatusLiteral
    iterations: int
    seed: int | None
    strength_mode: StrengthModeLiteral = "equal"
    is_estimate: bool = True
    assumptions: str
    completed_matches: int
    remaining_matches: int
    cached: bool
    probabilities: list[TeamProbabilityResponse]
    history: list[SimulationHistoryPoint] = []
    computed_at: datetime


class HypotheticalMatchResult(BaseModel):
    """Hypothetical match outcome used for read-only what-if simulations."""

    match_id: int = Field(ge=1)
    home_score: int = Field(ge=0)
    away_score: int = Field(ge=0)


class WhatIfSimulationRequest(BaseModel):
    """Request payload for comparing baseline vs hypothetical tournament outcomes."""

    hypothetical_results: list[HypotheticalMatchResult] = Field(min_length=1, max_length=20)
    iterations: int = Field(default=5_000, ge=100, le=50_000)
    seed: int | None = None
    strength_mode: StrengthModeLiteral = "equal"


class TeamProbabilityDelta(BaseModel):
    """Baseline vs hypothetical scenario win probability delta for one team."""

    team_id: int
    team_name: str
    baseline_probability: float
    scenario_probability: float
    delta: float


class WhatIfSimulationResponse(BaseModel):
    """Comparison response returned by the what-if simulation endpoint."""

    tournament_id: int
    format: TournamentFormatLiteral
    iterations: int
    seed: int | None
    strength_mode: StrengthModeLiteral
    is_estimate: bool = True
    assumptions: str
    applied_scenarios: list[HypotheticalMatchResult]
    comparison: list[TeamProbabilityDelta]
    computed_at: datetime
