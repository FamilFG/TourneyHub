"""Runtime feature flag and release channel introspection endpoints."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.core.version import APP_VERSION
from app.schemas.features import FeatureFlagsResponse

router = APIRouter()


@router.get("/features", response_model=FeatureFlagsResponse, tags=["features"])
def get_feature_flags() -> FeatureFlagsResponse:
    """Return active runtime feature toggles and release channel metadata."""
    settings = get_settings()
    return FeatureFlagsResponse(
        environment=settings.environment,
        release_channel=settings.release_channel,
        version=APP_VERSION,
        features=settings.get_feature_flags(),
    )
