"""Base interface and shared knockout helpers for bracket strategies."""

from abc import ABC, abstractmethod

from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus


class BracketStrategy(ABC):
    """Abstract base class for all tournament bracket generation strategies."""

    @abstractmethod
    def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
        """Generate ordered rounds and matches for the given teams."""


def build_knockout_round_one(
    teams: list[TeamEntity],
    bracket_size: int,
    has_next_round: bool,
) -> list[MatchEntity]:
    """Build Round 1 knockout matches without creating empty (None, None) pairs."""
    r1_match_count = bracket_size // 2
    byes_needed = bracket_size - len(teams)
    real_r1_matches = r1_match_count - byes_needed

    round_matches: list[MatchEntity] = []
    team_cursor = 0

    for match_idx in range(r1_match_count):
        next_idx = (match_idx // 2) if has_next_round else None
        if match_idx < real_r1_matches:
            home = teams[team_cursor]
            away = teams[team_cursor + 1]
            team_cursor += 2
            round_matches.append(
                MatchEntity(
                    id=None,
                    round_number=1,
                    home_team_id=home.id,
                    away_team_id=away.id,
                    status=MatchStatus.SCHEDULED,
                    winner_id=None,
                    next_match_index=next_idx,
                    is_bye=False,
                )
            )
        else:
            bye_team = teams[team_cursor]
            team_cursor += 1
            round_matches.append(
                MatchEntity(
                    id=None,
                    round_number=1,
                    home_team_id=bye_team.id,
                    away_team_id=None,
                    status=MatchStatus.COMPLETED,
                    winner_id=bye_team.id,
                    next_match_index=next_idx,
                    is_bye=True,
                )
            )

    return round_matches


def advance_round_one_byes(rounds: list[RoundEntity]) -> None:
    """Propagate Round 1 bye winners into their corresponding Round 2 slots."""
    if len(rounds) <= 1:
        return

    for match_idx, r1_match in enumerate(rounds[0].matches):
        if r1_match.is_bye and r1_match.winner_id is not None:
            target_match = rounds[1].matches[match_idx // 2]
            if match_idx % 2 == 0:
                target_match.home_team_id = r1_match.winner_id
            else:
                target_match.away_team_id = r1_match.winner_id
