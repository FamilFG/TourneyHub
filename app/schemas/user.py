"""User schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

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
    password: str | None = Field(default=None, min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def check_password_bytes(cls, value: str | None) -> str | None:
        """Ensure optional replacement password fits within bcrypt's 72-byte limit."""
        if value is not None and len(value.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 bytes in UTF-8")
        return value
