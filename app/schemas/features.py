"""Pydantic schemas for runtime feature flags and release metadata."""

from pydantic import BaseModel


class FeatureFlagsResponse(BaseModel):
    """Response payload describing active release channel and feature toggles."""

    environment: str
    release_channel: str
    version: str
    features: dict[str, bool]
