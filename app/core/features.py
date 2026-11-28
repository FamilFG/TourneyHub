"""Runtime feature toggle guards for controlled rollout and kill-switches."""

from fastapi import HTTPException, status


def ensure_feature_enabled(flag_name: str, enabled: bool) -> None:
    """Raise 503 Service Unavailable when a toggled capability is disabled."""
    if not enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Feature '{flag_name}' is currently disabled",
        )
