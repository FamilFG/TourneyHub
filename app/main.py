"""FastAPI application entry point for TourneyHub."""

import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.metrics import get_metrics

OPENAPI_TAGS = [
    {"name": "health", "description": "Service liveness and readiness checks."},
    {"name": "auth", "description": "Account registration, JWT login, and current session."},
    {"name": "users", "description": "Authenticated user profile management."},
    {"name": "admin", "description": "Platform-wide administrative endpoints."},
    {
        "name": "tournaments",
        "description": "Tournament lifecycle, bracket generation, audit log, and CSV export.",
    },
    {"name": "teams", "description": "Team registration and captain management."},
    {"name": "matches", "description": "Match schedules, result reporting, and corrections."},
    {"name": "standings", "description": "Deterministic tournament standings and tie-breakers."},
    {
        "name": "simulations",
        "description": "Monte Carlo win-probability and read-only what-if simulations.",
    },
]

APP_DESCRIPTION = (
    "TourneyHub tournament management API with Clean Architecture, deterministic "
    "standings & brackets, transactional result corrections, persistent audit logs, "
    "CSV export, and seeded Monte Carlo probability simulations."
)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.debug)

    application = FastAPI(
        title=settings.app_name,
        description=APP_DESCRIPTION,
        debug=settings.debug,
        version="0.3.0",
        openapi_tags=OPENAPI_TAGS,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def record_request_metrics(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Measure request duration and count HTTP calls for Prometheus."""
        if request.url.path == "/metrics":
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            elapsed = time.perf_counter() - start
            route = request.scope.get("route")
            path_label = getattr(route, "path", request.url.path)
            get_metrics().record_http_request(
                method=request.method,
                path=path_label,
                status_code=status_code,
                duration_seconds=elapsed,
            )

    @application.get("/health", tags=["health"])
    def health_check() -> dict[str, str]:
        """Return basic application health status."""
        return {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.environment,
        }

    @application.get("/metrics", tags=["monitoring"], include_in_schema=False)
    def prometheus_metrics() -> PlainTextResponse:
        """Expose Prometheus text metrics."""
        return PlainTextResponse(
            content=get_metrics().render_prometheus(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    application.include_router(api_router, prefix="/api/v1")
    return application


app = create_app()
