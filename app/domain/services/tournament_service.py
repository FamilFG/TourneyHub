"""Tournament lifecycle management, observer notifications, and optional queries."""

from abc import ABC, abstractmethod
from typing import ClassVar

from app.domain.entities import MatchEntity, RoundEntity, StandingEntity, TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus
from app.domain.exceptions import InvalidStateTransitionError, ValidationError
from app.domain.monads import Maybe, Nothing, Some, Writer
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
    """Observer that advances elimination winners (and DE losers) into their next match slot."""

    def __init__(self, rounds: list[RoundEntity]) -> None:
        self.rounds = rounds

    def _assign_slot(self, target: MatchEntity, slot: str | None, team_id: int) -> None:
        if slot == "home":
            target.home_team_id = team_id
        else:
            target.away_team_id = team_id

    def _has_bye_sibling_in_wb_r1(self, match: MatchEntity) -> bool:
        if not self.rounds or match not in self.rounds[0].matches:
            return False
        m_idx = self.rounds[0].matches.index(match)
        sibling_idx = m_idx + 1 if m_idx % 2 == 0 else m_idx - 1
        if 0 <= sibling_idx < len(self.rounds[0].matches):
            return self.rounds[0].matches[sibling_idx].is_bye
        return False

    def on_match_completed(self, match: MatchEntity) -> None:
        if match.winner_id is None:
            return

        if match.next_winner_round_idx is not None and match.next_match_index is not None:
            if 0 <= match.next_winner_round_idx < len(self.rounds):
                next_matches = self.rounds[match.next_winner_round_idx].matches
                if 0 <= match.next_match_index < len(next_matches):
                    self._assign_slot(
                        next_matches[match.next_match_index],
                        match.next_winner_slot,
                        match.winner_id,
                    )
        else:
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
                    slot = "home" if match_idx % 2 == 0 else "away"
                    self._assign_slot(target_match, slot, match.winner_id)
                    break

        if (
            not match.is_bye
            and match.next_loser_round_idx is not None
            and match.next_loser_match_idx is not None
            and 0 <= match.next_loser_round_idx < len(self.rounds)
        ):
            loser_id = (
                match.away_team_id
                if match.winner_id == match.home_team_id
                else match.home_team_id
            )
            lb_matches = self.rounds[match.next_loser_round_idx].matches
            if loser_id is not None and 0 <= match.next_loser_match_idx < len(lb_matches):
                lb_target = lb_matches[match.next_loser_match_idx]
                self._assign_slot(lb_target, match.next_loser_slot, loser_id)
                if self._has_bye_sibling_in_wb_r1(match) or (
                    match.next_loser_slot == "away"
                    and lb_target.home_team_id is None
                    and match.next_loser_round_idx > 0
                    and self.rounds[match.next_loser_round_idx - 1].bracket_side == "losers"
                    and self.rounds[match.next_loser_round_idx - 1].matches[match.next_loser_match_idx].home_team_id is None
                    and self.rounds[match.next_loser_round_idx - 1].matches[match.next_loser_match_idx].away_team_id is None
                ):
                    lb_target.winner_id = loser_id
                    lb_target.status = MatchStatus.COMPLETED
                    lb_target.is_bye = True
                    self.on_match_completed(lb_target)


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

    def start_match(self, match: MatchEntity) -> Writer[MatchEntity]:
        """Transition a scheduled match with two assigned teams to LIVE."""
        if match.is_bye:
            raise ValidationError("cannot start a bye match")
        if match.home_team_id is None or match.away_team_id is None:
            raise ValidationError("both teams must be assigned before starting a match")
        if match.status != MatchStatus.SCHEDULED:
            raise InvalidStateTransitionError(
                f"illegal match status transition from {match.status} to {MatchStatus.LIVE}"
            )
        match.status = MatchStatus.LIVE
        return Writer(match, [f"Started match {match.id}: status=live"])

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
