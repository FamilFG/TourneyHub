"""Tournament lifecycle statuses."""

from enum import StrEnum


class TournamentStatus(StrEnum):
    #tournament is being configured, not open yet
    DRAFT = "draft"
    #teams can register
    REGISTRATION = "registration"
    #teams are locked in and bracket/schedule is created
    SEEDED = "seeded"
    #matches are currently being played
    IN_PROGRESS = "in_progress"
    #all matches are done and winner is declared
    FINISHED = "finished"
    #tournament was called off
    CANCELLED = "cancelled"
