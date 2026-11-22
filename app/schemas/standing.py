"""Standings schemas."""

from pydantic import BaseModel, ConfigDict


class StandingResponse(BaseModel):
    """Single row in a tournament standings table."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tournament_id: int
    team_id: int
    team_name: str | None = None
    played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int
    position: int
