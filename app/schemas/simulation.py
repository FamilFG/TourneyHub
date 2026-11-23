"""Monte Carlo simulation request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.tournament import TournamentFormatLiteral, TournamentStatusLiteral


class SimulationRunRequest(BaseModel):
    """Parameters for triggering a tournament Monte Carlo simulation."""

    iterations: int = Field(default=10_000, ge=100, le=50_000)
    seed: int | None = None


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
    is_estimate: bool = True
    assumptions: str
    completed_matches: int
    remaining_matches: int
    cached: bool
    probabilities: list[TeamProbabilityResponse]
    history: list[SimulationHistoryPoint] = []
    computed_at: datetime
