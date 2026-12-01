"""Team schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TeamCreate(BaseModel):
    """Payload to register a team."""

    name: str = Field(min_length=2, max_length=150)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        """Trim surrounding whitespace before min_length validation."""
        return value.strip() if isinstance(value, str) else value


class TeamUpdate(BaseModel):
    """Payload to update team details."""

    name: str | None = Field(default=None, min_length=2, max_length=150)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        """Trim surrounding whitespace before min_length validation."""
        return value.strip() if isinstance(value, str) else value


class TeamResponse(BaseModel):
    """Team API representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    captain_id: int
    created_at: datetime
