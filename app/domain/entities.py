"""Pure Python domain entities."""

from dataclasses import dataclass
from typing import Literal

from app.domain.enums.match_status import MatchStatus
from app.domain.enums.roles import UserRole
from app.domain.enums.tournament_format import TournamentFormat
from app.domain.enums.tournament_status import TournamentStatus


@dataclass
class UserEntity:
    #a system user representation inside the domain
    id: int | None
    email: str
    role: UserRole


@dataclass
class TeamEntity:
    #basic team info participating in a tournament
    id: int
    name: str
    captain_id: int | None = None


@dataclass
class MatchEntity:
    #represents a single matchup between two teams (or a bye)
    id: int | None
    round_number: int
    home_team_id: int | None
    away_team_id: int | None
    home_score: int | None = None
    away_score: int | None = None
    status: MatchStatus = MatchStatus.SCHEDULED
    winner_id: int | None = None
    #for elimination brackets: index of the next match the winner moves to
    next_match_index: int | None = None
    #true if one team gets a free pass to the next round
    is_bye: bool = False
    #explicit routing metadata for double elimination
    bracket_side: Literal["winners", "losers", "grand_final"] = "winners"
    next_winner_round_idx: int | None = None
    next_winner_slot: Literal["home", "away"] | None = None
    next_loser_round_idx: int | None = None
    next_loser_match_idx: int | None = None
    next_loser_slot: Literal["home", "away"] | None = None


@dataclass
class RoundEntity:
    #groups all matches belonging to one round (e.g. Round 1, Quarterfinals)
    round_number: int
    name: str
    matches: list[MatchEntity]
    bracket_side: Literal["winners", "losers", "grand_final"] = "winners"


@dataclass
class StandingEntity:
    #holds table statistics for a team in round robin
    team_id: int
    team_name: str
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_for: int = 0
    goals_against: int = 0
    goal_difference: int = 0
    points: int = 0
    position: int = 0


@dataclass
class TournamentEntity:
    #core tournament info
    id: int | None
    name: str
    format: TournamentFormat
    status: TournamentStatus
    organizer_id: int
