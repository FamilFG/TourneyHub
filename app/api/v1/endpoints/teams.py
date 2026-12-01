"""Team registration and management endpoints."""

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import (
    CaptainOrAdminUser,
    CurrentUser,
    DbSession,
    OptionalCurrentUser,
    get_tournament_or_404,
    get_visible_tournament_or_404,
)
from app.core.permissions import can_view_tournament, ensure_team_captain_or_admin
from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.repositories.team_repository import TeamRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.team import TeamCreate, TeamResponse, TeamUpdate

router = APIRouter()

MAX_TEAMS_PER_TOURNAMENT = 64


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
    if tournament_repo.count_teams(tournament_id) >= MAX_TEAMS_PER_TOURNAMENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tournament has reached the maximum capacity of {MAX_TEAMS_PER_TOURNAMENT} teams",
        )
    if tournament_repo.has_team_with_name(tournament_id, payload.name):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team with this name is already registered in the tournament",
        )

    try:
        team = TeamRepository(db).create(
            name=payload.name,
            captain_id=current_user.id,
            commit=False,
        )
        tournament_repo.add_team(tournament, team)
        db.refresh(team)
        return team
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team with this name is already registered in the tournament",
        ) from exc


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
def get_team(
    team_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> TeamModel:
    """Return details for a team if at least one linked tournament is visible."""
    repo = TeamRepository(db)
    team = repo.get_by_id(team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )
    linked_tournaments = repo.list_tournaments(team_id)
    if linked_tournaments and not any(
        can_view_tournament(current_user, t) for t in linked_tournaments
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this team",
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

    linked_tournaments = repo.list_tournaments(team_id)
    for tournament in linked_tournaments:
        if tournament.status in ("finished", "cancelled"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot rename a team in a '{tournament.status}' tournament",
            )

    if payload.name is not None:
        tournament_repo = TournamentRepository(db)
        for tournament in linked_tournaments:
            if tournament_repo.has_team_with_name(
                tournament.id,
                payload.name,
                exclude_team_id=team.id,
            ):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A team with this name is already registered in the tournament",
                )

    return repo.update(team, name=payload.name)


@router.delete(
    "/tournaments/{tournament_id}/teams/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["teams"],
)
def withdraw_team(
    tournament_id: int,
    team_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    """Withdraw a registered team before bracket generation."""
    tournament_repo = TournamentRepository(db)
    tournament = get_tournament_or_404(tournament_repo, tournament_id)
    team = TeamRepository(db).get_by_id(team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    is_allowed = (
        current_user.role == "admin"
        or team.captain_id == current_user.id
        or tournament.organizer_id == current_user.id
    )
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team captain, tournament organizer, or an admin can withdraw a team",
        )

    if tournament.status != "registration":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Teams can only be withdrawn while registration is open",
        )

    removed = tournament_repo.remove_team(tournament, team)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team is not registered in this tournament",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
