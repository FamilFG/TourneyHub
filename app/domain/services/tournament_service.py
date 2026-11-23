"""Tournament lifecycle management and observer notification service."""

from abc import ABC, abstractmethod
from typing import ClassVar

from app.domain.entities import MatchEntity, RoundEntity, StandingEntity, TeamEntity
from app.domain.enums import TournamentStatus
from app.domain.exceptions import InvalidStateTransitionError
from app.domain.services.standings_service import StandingsService


class TournamentObserver(ABC):
    #observer interface notified when match results are recorded or updated
    @abstractmethod
    def on_match_completed(self, match: MatchEntity) -> None:
        pass


class StandingsObserver(TournamentObserver):
    #observer that recalculates standings whenever a match completes
    def __init__(self, teams: list[TeamEntity], matches: list[MatchEntity]):
        self.teams = teams
        self.matches = matches
        self.service = StandingsService()
        self.latest_standings: list[StandingEntity] = []

    def on_match_completed(self, match: MatchEntity) -> None:
        self.latest_standings = self.service.calculate(self.teams, self.matches)


class BracketProgressionObserver(TournamentObserver):
    #observer that advances elimination winners into their next match slot
    def __init__(self, rounds: list[RoundEntity]):
        self.rounds = rounds

    def on_match_completed(self, match: MatchEntity) -> None:
        if match.winner_id is None:
            return

        #find match round
        for round_idx, round_entity in enumerate(self.rounds[:-1]):
            if match in round_entity.matches:
                match_idx = round_entity.matches.index(match)
                next_match_idx = match_idx // 2
                target_match = self.rounds[round_idx + 1].matches[next_match_idx]

                if match_idx % 2 == 0:
                    target_match.home_team_id = match.winner_id
                else:
                    target_match.away_team_id = match.winner_id
                break


class TournamentService:
    #manages state transitions and observer notifications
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
