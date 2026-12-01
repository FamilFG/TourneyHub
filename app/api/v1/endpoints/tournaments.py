"""Tournament CRUD, lifecycle, audit log, and export endpoints."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import (
    CurrentUser,
    DbSession,
    OptionalCurrentUser,
    OrganizerOrAdminUser,
    get_tournament_or_404,
    get_visible_tournament_or_404,
)
from app.application.use_cases.export_tournament import ExportTournamentUseCase
from app.core.config import get_settings
from app.core.features import ensure_feature_enabled
from app.core.permissions import (
    ensure_tournament_owner_or_admin,
    validate_manual_tournament_transition,
    validate_tournament_transition,
)
from app.infrastructure.cache.simulation_cache import get_simulation_cache
from app.infrastructure.database.models.audit_log_model import AuditLogModel
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.audit import AuditLogEntryResponse
from app.schemas.tournament import (
    TournamentCreate,
    TournamentResponse,
    TournamentUpdate,
)

router = APIRouter()


@router.post(
    "",
    response_model=TournamentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_tournament(
    payload: TournamentCreate,
    current_user: OrganizerOrAdminUser,
    db: DbSession,
) -> TournamentModel:
    """Create a new tournament in draft status."""
    if payload.format == "double_elimination":
        ensure_feature_enabled(
            "double_elimination",
            get_settings().feature_double_elimination,
        )
    return TournamentRepository(db).create(
        name=payload.name,
        description=payload.description,
        tournament_format=payload.format,
        organizer_id=current_user.id,
    )


@router.get("", response_model=list[TournamentResponse])
def list_tournaments(
    current_user: OptionalCurrentUser,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[TournamentModel]:
    """List public tournaments plus drafts owned by the current user."""
    return TournamentRepository(db).list_visible(
        current_user,
        limit=limit,
        offset=offset,
    )


@router.get("/{tournament_id}", response_model=TournamentResponse)
def get_tournament(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> TournamentModel:
    """Return details for a single tournament."""
    repo = TournamentRepository(db)
    return get_visible_tournament_or_404(repo, tournament_id, current_user)


@router.patch("/{tournament_id}", response_model=TournamentResponse)
def update_tournament(
    tournament_id: int,
    payload: TournamentUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> TournamentModel:
    """Update tournament details or allowed manual lifecycle status."""
    repo = TournamentRepository(db)
    tournament = get_tournament_or_404(repo, tournament_id)
    ensure_tournament_owner_or_admin(current_user, tournament)

    if tournament.status in ("finished", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot modify a tournament that is already '{tournament.status}'",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"] is not None:
        validate_manual_tournament_transition(tournament.status, updates["status"])

    return repo.update(tournament, updates)


@router.delete("/{tournament_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tournament(
    tournament_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    """Delete a tournament while it is still in draft or cancelled status."""
    repo = TournamentRepository(db)
    tournament = get_tournament_or_404(repo, tournament_id)
    ensure_tournament_owner_or_admin(current_user, tournament)

    if tournament.status not in ("draft", "cancelled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only draft or cancelled tournaments can be deleted",
        )

    repo.delete(tournament)
    get_simulation_cache().invalidate(tournament_id, clear_history=True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{tournament_id}/cancel", response_model=TournamentResponse)
def cancel_tournament(
    tournament_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> TournamentModel:
    """Cancel a non-finished tournament."""
    repo = TournamentRepository(db)
    tournament = get_tournament_or_404(repo, tournament_id)
    ensure_tournament_owner_or_admin(current_user, tournament)
    validate_tournament_transition(tournament.status, "cancelled")
    return repo.update(tournament, {"status": "cancelled"})


@router.get("/{tournament_id}/audit-log", response_model=list[AuditLogEntryResponse])
def get_tournament_audit_log(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[AuditLogModel]:
    """Return persisted audit log entries for a visible tournament."""
    repo = TournamentRepository(db)
    tournament = get_visible_tournament_or_404(repo, tournament_id, current_user)
    return AuditLogRepository(db).list_by_tournament(tournament.id, limit=limit)


@router.get("/{tournament_id}/export")
def export_tournament_csv(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
    resource: Literal["standings", "matches"] = Query(default="standings"),
) -> Response:
    """Export standings or match schedule as a downloadable CSV file."""
    ensure_feature_enabled("csv_export", get_settings().feature_csv_export)
    filename, csv_content = ExportTournamentUseCase(db).execute(
        tournament_id=tournament_id,
        resource=resource,
        current_user=current_user,
    )
    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
