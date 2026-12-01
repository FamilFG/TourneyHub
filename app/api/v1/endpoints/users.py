"""User profile and admin user listing endpoints."""

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminUser, CurrentUser, DbSession
from app.core.security import hash_password
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.user_repository import UserRepository
from app.schemas.user import UserResponse, UserUpdateRequest

router = APIRouter()


@router.get("/users/me", response_model=UserResponse, tags=["users"])
def read_own_profile(current_user: CurrentUser) -> UserModel:
    """Return the authenticated user's profile."""
    return current_user


@router.patch("/users/me", response_model=UserResponse, tags=["users"])
def update_own_profile(
    payload: UserUpdateRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> UserModel:
    """Update the authenticated user's email or password."""
    repo = UserRepository(db)
    if payload.email is not None:
        existing = repo.get_by_email(payload.email)
        if existing is not None and existing.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )
    new_hash = hash_password(payload.password) if payload.password is not None else None
    try:
        return repo.update(current_user, email=payload.email, password_hash=new_hash)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from exc


@router.get("/admin/users", response_model=list[UserResponse], tags=["admin"])
def list_users(
    _: AdminUser,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> list[UserModel]:
    """List registered users with pagination (admin only)."""
    return UserRepository(db).list_all(limit=limit, offset=offset)
