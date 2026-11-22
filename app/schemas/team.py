"""Team schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TeamCreate(BaseModel):
    """Payload to register a team."""

    name: str = Field(min_length=2, max_length=150)


class TeamUpdate(BaseModel):
    """Payload to update team details."""

    name: str | None = Field(default=None, min_length=2, max_length=150)


class TeamResponse(BaseModel):
    """Team API representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    captain_id: int
    created_at: datetime
