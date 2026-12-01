"""Role-based access control, ownership, and status transition policies."""

from fastapi import HTTPException, status

from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.database.models.user_model import UserModel

ALLOWED_TOURNAMENT_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"registration", "cancelled"},
    "registration": {"seeded", "cancelled"},
    "seeded": {"in_progress", "cancelled"},
    "in_progress": {"finished", "cancelled"},
    "finished": set(),
    "cancelled": set(),
}

MANUAL_TOURNAMENT_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"registration", "cancelled"},
    "registration": {"cancelled"},
    "seeded": {"cancelled"},
    "in_progress": {"cancelled"},
    "finished": set(),
    "cancelled": set(),
}


def ensure_roles(user: UserModel, allowed_roles: set[str]) -> None:
    """Raise 403 if the user's role is not in allowed_roles."""
    if user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions for this action",
        )


def ensure_tournament_owner_or_admin(
    user: UserModel,
    tournament: TournamentModel,
) -> None:
    """Raise 403 unless the user owns the tournament or is an admin."""
    if user.role != "admin" and tournament.organizer_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the tournament organizer or an admin can modify it",
        )


def ensure_team_captain_or_admin(user: UserModel, team: TeamModel) -> None:
    """Raise 403 unless the user is the team's captain or an admin."""
    if user.role != "admin" and team.captain_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team captain or an admin can modify this team",
        )


def can_view_tournament(
    user: UserModel | None,
    tournament: TournamentModel,
) -> bool:
    """Return True if the tournament is public or visible to the given user."""
    if tournament.status != "draft":
        return True
    if user is None:
        return False
    return user.role == "admin" or tournament.organizer_id == user.id


def validate_tournament_transition(current_status: str, new_status: str) -> None:
    """Raise 400 if transitioning between tournament statuses is not allowed."""
    if new_status == current_status:
        return
    allowed = ALLOWED_TOURNAMENT_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot transition tournament from '{current_status}' to '{new_status}'"
            ),
        )


def validate_manual_tournament_transition(current_status: str, new_status: str) -> None:
    """Raise 400 if a manual PATCH transition skips bracket generation or match play."""
    if new_status == current_status:
        return
    allowed = MANUAL_TOURNAMENT_TRANSITIONS.get(current_status, set())
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot manually transition tournament from '{current_status}' to '{new_status}'"
            ),
        )
