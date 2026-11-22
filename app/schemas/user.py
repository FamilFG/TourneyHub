"""User schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

UserRoleLiteral = Literal["organizer", "captain", "admin"]


class UserResponse(BaseModel):
    """Public representation of a user account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: UserRoleLiteral
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Payload for updating the current user's profile."""

    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)
