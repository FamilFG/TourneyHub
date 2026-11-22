"""Tournament CRUD and lifecycle endpoints."""

from fastapi import APIRouter, status

from app.api.deps import (
    CurrentUser,
    DbSession,
    OptionalCurrentUser,
    OrganizerOrAdminUser,
    get_tournament_or_404,
    get_visible_tournament_or_404,
)
from app.core.permissions import (
    ensure_tournament_owner_or_admin,
    validate_tournament_transition,
)
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.repositories.tournament_repository import TournamentRepository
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
) -> list[TournamentModel]:
    """List public tournaments plus drafts owned by the current user."""
    return TournamentRepository(db).list_visible(current_user)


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
    """Update tournament details or transition its lifecycle status."""
    repo = TournamentRepository(db)
    tournament = get_tournament_or_404(repo, tournament_id)
    ensure_tournament_owner_or_admin(current_user, tournament)

    updates = payload.model_dump(exclude_unset=True)
    if "status" in updates and updates["status"] is not None:
        validate_tournament_transition(tournament.status, updates["status"])

    return repo.update(tournament, updates)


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
