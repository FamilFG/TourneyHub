"""Repository for persistent tournament audit log entries."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models.audit_log_model import AuditLogModel
from app.infrastructure.database.models.user_model import UserModel


class AuditLogRepository:
    """Database access methods for tournament and match audit logs."""

    def __init__(self, db: Session) -> None:
        """Initialize repository with an active SQLAlchemy session."""
        self.db = db

    def record_many(
        self,
        tournament_id: int,
        action: str,
        messages: list[str],
        *,
        match_id: int | None = None,
        actor: UserModel | None = None,
        commit: bool = False,
    ) -> list[AuditLogModel]:
        """Persist one or more audit log entries inside the current transaction."""
        rows: list[AuditLogModel] = []
        for message in messages:
            row = AuditLogModel(
                tournament_id=tournament_id,
                match_id=match_id,
                actor_id=actor.id if actor is not None else None,
                actor_email=actor.email if actor is not None else None,
                action=action,
                message=message,
            )
            self.db.add(row)
            rows.append(row)

        if commit:
            self.db.commit()
            for row in rows:
                self.db.refresh(row)
        else:
            self.db.flush()
        return rows

    def list_by_tournament(
        self,
        tournament_id: int,
        *,
        limit: int = 100,
    ) -> list[AuditLogModel]:
        """Return newest audit log entries for a tournament."""
        stmt = (
            select(AuditLogModel)
            .where(AuditLogModel.tournament_id == tournament_id)
            .order_by(AuditLogModel.created_at.desc(), AuditLogModel.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())
