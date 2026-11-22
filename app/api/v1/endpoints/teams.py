"""Team registration and management endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import (
    CaptainOrAdminUser,
    CurrentUser,
    DbSession,
    OptionalCurrentUser,
    get_tournament_or_404,
    get_visible_tournament_or_404,
)
from app.core.permissions import ensure_team_captain_or_admin
from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.repositories.team_repository import TeamRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.team import TeamCreate, TeamResponse, TeamUpdate

router = APIRouter()


@router.post(
    "/tournaments/{tournament_id}/teams",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["teams"],
)
def register_team(
    tournament_id: int,
    payload: TeamCreate,
    current_user: CaptainOrAdminUser,
    db: DbSession,
) -> TeamModel:
    """Register a new team into an open tournament."""
    tournament_repo = TournamentRepository(db)
    tournament = get_tournament_or_404(tournament_repo, tournament_id)

    if tournament.status != "registration":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tournament is not currently open for registration",
        )
    if tournament_repo.has_team_with_name(tournament_id, payload.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team with this name is already registered in the tournament",
        )

    team = TeamRepository(db).create(
        name=payload.name,
        captain_id=current_user.id,
        commit=False,
    )
    tournament_repo.add_team(tournament, team)
    db.refresh(team)
    return team


@router.get(
    "/tournaments/{tournament_id}/teams",
    response_model=list[TeamResponse],
    tags=["teams"],
)
def list_tournament_teams(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> list[TeamModel]:
    """List teams registered in a tournament."""
    tournament_repo = TournamentRepository(db)
    tournament = get_visible_tournament_or_404(
        tournament_repo,
        tournament_id,
        current_user,
    )
    return tournament_repo.list_teams(tournament)


@router.get("/teams/{team_id}", response_model=TeamResponse, tags=["teams"])
def get_team(team_id: int, db: DbSession) -> TeamModel:
    """Return details for a team by ID."""
    team = TeamRepository(db).get_by_id(team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )
    return team


@router.patch("/teams/{team_id}", response_model=TeamResponse, tags=["teams"])
def update_team(
    team_id: int,
    payload: TeamUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> TeamModel:
    """Update a team's details (captain or admin only)."""
    repo = TeamRepository(db)
    team = repo.get_by_id(team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )
    ensure_team_captain_or_admin(current_user, team)
    return repo.update(team, name=payload.name)
