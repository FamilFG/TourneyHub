"""Monte Carlo tournament simulation endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession, OptionalCurrentUser
from app.application.use_cases.run_simulation import RunSimulationUseCase
from app.core.config import get_settings
from app.core.features import ensure_feature_enabled
from app.schemas.simulation import (
    SimulationResponse,
    SimulationRunRequest,
    WhatIfSimulationRequest,
    WhatIfSimulationResponse,
)

router = APIRouter()

ANONYMOUS_WHAT_IF_MAX_ITERATIONS = 10_000


@router.post(
    "/tournaments/{tournament_id}/simulation",
    response_model=SimulationResponse,
    tags=["simulations"],
)
def run_tournament_simulation(
    tournament_id: int,
    current_user: CurrentUser,
    db: DbSession,
    payload: SimulationRunRequest | None = None,
) -> SimulationResponse:
    """Run Monte Carlo win-probability simulations for a visible tournament."""
    request_payload = payload if payload is not None else SimulationRunRequest()
    if request_payload.strength_mode == "form":
        ensure_feature_enabled(
            "form_strength_simulation",
            get_settings().feature_form_strength_simulation,
        )
    return RunSimulationUseCase(db).run(tournament_id, request_payload, current_user)


@router.get(
    "/tournaments/{tournament_id}/simulation",
    response_model=SimulationResponse,
    tags=["simulations"],
)
def get_tournament_simulation(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> SimulationResponse:
    """Return latest cached simulation results or compute defaults on cache miss."""
    return RunSimulationUseCase(db).get_latest(tournament_id, current_user)


@router.post(
    "/tournaments/{tournament_id}/simulation/what-if",
    response_model=WhatIfSimulationResponse,
    tags=["simulations"],
)
def run_what_if_simulation(
    tournament_id: int,
    payload: WhatIfSimulationRequest,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> WhatIfSimulationResponse:
    """Run a read-only what-if simulation comparing baseline vs hypothetical scores."""
    settings = get_settings()
    ensure_feature_enabled("what_if_simulation", settings.feature_what_if_simulation)
    if current_user is None and payload.iterations > ANONYMOUS_WHAT_IF_MAX_ITERATIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Anonymous what-if simulations are limited to 10,000 iterations; "
                "sign in for higher counts."
            ),
        )
    if payload.strength_mode == "form":
        ensure_feature_enabled(
            "form_strength_simulation",
            settings.feature_form_strength_simulation,
        )
    return RunSimulationUseCase(db).run_what_if(tournament_id, payload, current_user)
