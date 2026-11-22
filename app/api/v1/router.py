"""Root router for API v1 endpoints."""

from fastapi import APIRouter

api_router = APIRouter()

# Feature routers will be included here as endpoints are implemented, e.g.:
# api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
