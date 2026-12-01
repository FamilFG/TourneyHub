"""Shared FastAPI dependencies for authentication, roles, and lookups."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.permissions import can_view_tournament, ensure_roles
from app.core.security import decode_access_token
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.database.session import get_db
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.infrastructure.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(bearer_scheme),
]


def _resolve_user_from_token(token: str, db: Session) -> UserModel:
    """Validate a Bearer JWT token and load its corresponding user."""
    auth_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        user_id = int(subject)
        token_version = int(payload.get("tv", 0))
    except (TypeError, ValueError) as exc:
        raise auth_error from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None or int(user.token_version) != token_version:
        raise auth_error
    return user


def get_current_user(
    credentials: BearerCredentials,
    db: DbSession,
) -> UserModel:
    """Require and return the currently authenticated user."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _resolve_user_from_token(credentials.credentials, db)


def get_optional_current_user(
    credentials: BearerCredentials,
    db: DbSession,
) -> UserModel | None:
    """Return the authenticated user if a valid token is sent, otherwise None."""
    if credentials is None:
        return None
    try:
        return _resolve_user_from_token(credentials.credentials, db)
    except HTTPException:
        return None


CurrentUser = Annotated[UserModel, Depends(get_current_user)]
OptionalCurrentUser = Annotated[UserModel | None, Depends(get_optional_current_user)]


def require_roles(*roles: str) -> Callable[[CurrentUser], UserModel]:
    """Return a dependency that verifies the user has one of the given roles."""
    allowed = set(roles)

    def _check_role(current_user: CurrentUser) -> UserModel:
        ensure_roles(current_user, allowed)
        return current_user

    return _check_role


AdminUser = Annotated[UserModel, Depends(require_roles("admin"))]
OrganizerOrAdminUser = Annotated[
    UserModel,
    Depends(require_roles("organizer", "admin")),
]
CaptainOrAdminUser = Annotated[
    UserModel,
    Depends(require_roles("captain", "admin")),
]


def get_tournament_or_404(
    repo: TournamentRepository,
    tournament_id: int,
) -> TournamentModel:
    """Fetch a tournament by ID or raise 404."""
    tournament = repo.get_by_id(tournament_id)
    if tournament is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tournament not found",
        )
    return tournament


def get_visible_tournament_or_404(
    repo: TournamentRepository,
    tournament_id: int,
    current_user: UserModel | None,
) -> TournamentModel:
    """Fetch a tournament and enforce draft visibility rules."""
    tournament = get_tournament_or_404(repo, tournament_id)
    if not can_view_tournament(current_user, tournament):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this draft tournament",
        )
    return tournament
