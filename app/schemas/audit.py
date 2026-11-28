"""Audit log response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogEntryResponse(BaseModel):
    """Single persisted tournament or match audit trail entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    tournament_id: int
    match_id: int | None
    actor_id: int | None
    actor_email: str | None
    action: str
    message: str
    created_at: datetime
