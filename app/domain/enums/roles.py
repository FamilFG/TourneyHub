"""User roles for authentication and permissions."""

from enum import StrEnum


class UserRole(StrEnum):
    #organizers create tournaments and manage results
    ORGANIZER = "organizer"
    #team captains sign up and manage their teams
    CAPTAIN = "captain"
    #admins have full access across the platform
    ADMIN = "admin"
