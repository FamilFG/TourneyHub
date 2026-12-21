"""FastAPI application entry point for TourneyHub."""

import os
import time
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import DbSession
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.metrics import get_metrics
from app.core.version import APP_VERSION

OPENAPI_TAGS = [
    {"name": "health", "description": "Service liveness and readiness checks."},
    {
        "name": "features",
        "description": "Runtime feature toggle and release channel introspection.",
    },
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
    settings.validate_production_security()
    configure_logging(settings.debug)

    application = FastAPI(
        title=settings.app_name,
        description=APP_DESCRIPTION,
        debug=settings.debug,
        version=APP_VERSION,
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
        """Attach correlation/release headers and record HTTP Prometheus metrics."""
        incoming_id = request.headers.get("X-Request-ID", "").strip()
        request_id = (
            incoming_id if incoming_id and len(incoming_id) <= 128 else uuid.uuid4().hex
        )
        request.state.request_id = request_id

        if request.url.path == "/metrics":
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Release-Channel"] = get_settings().release_channel
            response.headers["X-App-Version"] = APP_VERSION
            return response

        start = time.perf_counter()
        status_code = 500
        response: Response | None = None
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Release-Channel"] = get_settings().release_channel
            response.headers["X-App-Version"] = APP_VERSION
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
        """Return basic application liveness status."""
        current_settings = get_settings()
        return {
            "status": "ok",
            "app": current_settings.app_name,
            "environment": current_settings.environment,
            "release_channel": current_settings.release_channel,
            "version": APP_VERSION,
        }

    @application.head("/health", tags=["health"], include_in_schema=False)
    def health_check_head() -> Response:
        """Support HEAD liveness probes used by UptimeRobot free monitors."""
        return Response(status_code=200)

    @application.get("/ready", tags=["health"])
    def readiness_check(db: DbSession) -> Response:
        """Verify database connectivity before accepting production traffic."""
        current_settings = get_settings()
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return JSONResponse(
                status_code=503,
                content={
                    "status": "not_ready",
                    "database": "down",
                    "detail": "Database connectivity check failed",
                },
            )
        return JSONResponse(
            status_code=200,
            content={
                "status": "ready",
                "database": "up",
                "environment": current_settings.environment,
                "release_channel": current_settings.release_channel,
                "version": APP_VERSION,
            },
        )

    @application.head("/ready", tags=["health"], include_in_schema=False)
    def readiness_check_head(db: DbSession) -> Response:
        """Support HEAD readiness probes."""
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            return Response(status_code=503)
        return Response(status_code=200)

    @application.get("/metrics", tags=["monitoring"], include_in_schema=False)
    def prometheus_metrics() -> PlainTextResponse:
        """Expose Prometheus text metrics."""
        return PlainTextResponse(
            content=get_metrics().render_prometheus(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    application.include_router(api_router, prefix="/api/v1")
    _mount_frontend_spa(application)
    return application


def _mount_frontend_spa(application: FastAPI) -> None:
    """Optionally serve built React SPA assets and index.html for single-container deploys."""
    if os.getenv("SERVE_FRONTEND", "false").strip().lower() != "true":
        return

    raw_dist = os.getenv("FRONTEND_DIST_DIR")
    dist_dir = (
        Path(raw_dist)
        if raw_dist
        else Path(__file__).resolve().parent / "frontend" / "dist"
    ).resolve()
    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        return

    assets_dir = dist_dir / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="spa-assets")

    @application.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> Response:
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        if full_path:
            candidate = (dist_dir / full_path).resolve()
            if candidate.is_relative_to(dist_dir) and candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(index_file)


app = create_app()
