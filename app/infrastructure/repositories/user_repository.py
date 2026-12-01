"""Database repository for user accounts."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.infrastructure.database.models.user_model import UserModel


class UserRepository:
    """Encapsulates persistence queries for UserModel."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active SQLAlchemy session."""
        self.db = db

    def get_by_id(self, user_id: int) -> UserModel | None:
        """Return a user by primary key or None."""
        return self.db.get(UserModel, user_id)

    def get_by_email(self, email: str) -> UserModel | None:
        """Return a user matching email case-insensitively or None."""
        normalized = email.strip().lower()
        stmt = select(UserModel).where(func.lower(UserModel.email) == normalized)
        return self.db.scalar(stmt)

    def list_all(self, limit: int = 100, offset: int = 0) -> list[UserModel]:
        """Return registered users ordered by id with pagination."""
        stmt = select(UserModel).order_by(UserModel.id).offset(offset).limit(limit)
        return list(self.db.scalars(stmt))

    def create(self, email: str, password_hash: str, role: str) -> UserModel:
        """Persist and return a new user."""
        user = UserModel(
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(
        self,
        user: UserModel,
        email: str | None = None,
        password_hash: str | None = None,
    ) -> UserModel:
        """Update mutable user fields and revoke prior tokens on password change."""
        if email is not None:
            user.email = email.strip().lower()
        if password_hash is not None:
            user.password_hash = password_hash
            user.token_version = (user.token_version or 0) + 1
        self.db.commit()
        self.db.refresh(user)
        return user
