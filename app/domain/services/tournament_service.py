"""Tournament lifecycle management, observer notifications, and optional queries."""

from abc import ABC, abstractmethod
from typing import ClassVar

from app.domain.entities import MatchEntity, RoundEntity, StandingEntity, TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus
from app.domain.exceptions import InvalidStateTransitionError
from app.domain.monads import Maybe, Nothing, Some
from app.domain.services.standings_service import StandingsService


class TournamentObserver(ABC):
    """Observer interface notified when match results are recorded or updated."""

    @abstractmethod
    def on_match_completed(self, match: MatchEntity) -> None:
        pass


class StandingsObserver(TournamentObserver):
    """Observer that recalculates standings whenever a match completes."""

    def __init__(self, teams: list[TeamEntity], matches: list[MatchEntity]) -> None:
        self.teams = teams
        self.matches = matches
        self.service = StandingsService()
        self.latest_standings: list[StandingEntity] = []

    def on_match_completed(self, match: MatchEntity) -> None:
        self.latest_standings = self.service.calculate(self.teams, self.matches)


class BracketProgressionObserver(TournamentObserver):
    """Observer that advances elimination winners into their next match slot."""

    def __init__(self, rounds: list[RoundEntity]) -> None:
        self.rounds = rounds

    def on_match_completed(self, match: MatchEntity) -> None:
        if match.winner_id is None:
            return

        for round_idx, round_entity in enumerate(self.rounds[:-1]):
            if match in round_entity.matches:
                match_idx = round_entity.matches.index(match)
                next_match_idx = (
                    match.next_match_index
                    if match.next_match_index is not None
                    else match_idx // 2
                )
                next_round_matches = self.rounds[round_idx + 1].matches
                if next_match_idx >= len(next_round_matches):
                    break

                target_match = next_round_matches[next_match_idx]
                if match_idx % 2 == 0:
                    target_match.home_team_id = match.winner_id
                else:
                    target_match.away_team_id = match.winner_id
                break


class TournamentService:
    """Manages tournament state transitions, observer dispatch, and optional queries."""

    ALLOWED_TRANSITIONS: ClassVar[dict[TournamentStatus, set[TournamentStatus]]] = {
        TournamentStatus.DRAFT: {TournamentStatus.REGISTRATION, TournamentStatus.CANCELLED},
        TournamentStatus.REGISTRATION: {TournamentStatus.SEEDED, TournamentStatus.CANCELLED},
        TournamentStatus.SEEDED: {TournamentStatus.IN_PROGRESS, TournamentStatus.CANCELLED},
        TournamentStatus.IN_PROGRESS: {TournamentStatus.FINISHED, TournamentStatus.CANCELLED},
        TournamentStatus.FINISHED: set(),
        TournamentStatus.CANCELLED: set(),
    }

    def __init__(self) -> None:
        self._observers: list[TournamentObserver] = []

    def register_observer(self, observer: TournamentObserver) -> None:
        self._observers.append(observer)

    def notify_match_completed(self, match: MatchEntity) -> None:
        for observer in self._observers:
            observer.on_match_completed(match)

    def validate_transition(self, current: TournamentStatus, target: TournamentStatus) -> None:
        allowed = self.ALLOWED_TRANSITIONS.get(current, set())
        if target not in allowed:
            raise InvalidStateTransitionError(
                f"illegal status transition from {current} to {target}"
            )

    def get_tournament_winner(
        self,
        tournament_format: TournamentFormat,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
    ) -> Maybe[int]:
        """Return Some(winner_id) if all matches are finished, else Nothing()."""
        if not matches:
            return Nothing()

        has_remaining = any(
            not m.is_bye and m.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER)
            for m in matches
        )
        if has_remaining:
            return Nothing()

        if tournament_format == TournamentFormat.ROUND_ROBIN:
            standings = StandingsService().calculate(teams, matches)
            if standings:
                return Some(standings[0].team_id)
            return Nothing()

        final_match = max(matches, key=lambda m: (m.round_number, m.id or 0))
        if final_match.winner_id is not None:
            return Some(final_match.winner_id)
        return Nothing()

    def get_next_match_for_team(
        self,
        team_id: int,
        matches: list[MatchEntity],
    ) -> Maybe[MatchEntity]:
        """Return Some(next_match) for a team's earliest scheduled/live match."""
        ordered = sorted(matches, key=lambda m: (m.round_number, m.id or 0))
        for match in ordered:
            if match.is_bye:
                continue
            if match.status in (MatchStatus.SCHEDULED, MatchStatus.LIVE) and team_id in (
                match.home_team_id,
                match.away_team_id,
            ):
                return Some(match)
        return Nothing()
