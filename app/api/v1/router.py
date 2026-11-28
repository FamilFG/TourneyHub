"""Root router for API v1 endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    features,
    matches,
    simulations,
    standings,
    teams,
    tournaments,
    users,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(features.router)
api_router.include_router(users.router)
api_router.include_router(
    tournaments.router,
    prefix="/tournaments",
    tags=["tournaments"],
)
api_router.include_router(teams.router)
api_router.include_router(matches.router)
api_router.include_router(standings.router)
api_router.include_router(simulations.router)
