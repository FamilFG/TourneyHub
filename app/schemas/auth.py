"""Authentication schemas."""

from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


def _validate_utf8_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password must not exceed 72 bytes in UTF-8")
    return value


class RegisterRequest(BaseModel):
    """Payload to register a new user account."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Literal["organizer", "captain"] = "captain"

    @field_validator("password")
    @classmethod
    def check_password_bytes(cls, value: str) -> str:
        """Ensure password fits within bcrypt's 72-byte UTF-8 limit."""
        return _validate_utf8_password_bytes(value)


class LoginRequest(BaseModel):
    """Payload to authenticate an existing user."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("password")
    @classmethod
    def check_password_bytes(cls, value: str) -> str:
        """Ensure password fits within bcrypt's 72-byte UTF-8 limit."""
        return _validate_utf8_password_bytes(value)


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"
