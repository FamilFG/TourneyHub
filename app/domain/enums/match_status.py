"""Match status tracking throughout the tournament."""

from enum import StrEnum


class MatchStatus(StrEnum):
    #match is planned, waiting to be played
    SCHEDULED = "scheduled"
    #match is in progress right now
    LIVE = "live"
    #final score entered, match is over
    COMPLETED = "completed"
    #one team forfeited or didn't show up
    WALKOVER = "walkover"
