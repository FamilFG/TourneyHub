"""Command pattern for reporting and undoing match results."""

from dataclasses import dataclass

from app.domain.entities import MatchEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import DrawNotAllowedError, ValidationError
from app.domain.monads import Writer


@dataclass
class MatchMemento:
    """Snapshot of match state before command execution to support undo."""

    home_score: int | None
    away_score: int | None
    status: MatchStatus
    winner_id: int | None


class ReportResultCommand:
    """Encapsulates reporting a match result and undoing/correcting it."""

    def __init__(
        self,
        match: MatchEntity,
        home_score: int,
        away_score: int,
        allow_draws: bool = True,
    ) -> None:
        self.match = match
        self.home_score = home_score
        self.away_score = away_score
        self.allow_draws = allow_draws
        self._memento: MatchMemento | None = None

    def execute(self) -> None:
        if self.home_score < 0 or self.away_score < 0:
            raise ValidationError("scores cannot be negative")

        if not self.allow_draws and self.home_score == self.away_score:
            raise DrawNotAllowedError("draws are not allowed in elimination matches")

        self._memento = MatchMemento(
            home_score=self.match.home_score,
            away_score=self.match.away_score,
            status=self.match.status,
            winner_id=self.match.winner_id,
        )

        self.match.home_score = self.home_score
        self.match.away_score = self.away_score
        self.match.status = MatchStatus.COMPLETED

        if self.home_score > self.away_score:
            self.match.winner_id = self.match.home_team_id
        elif self.away_score > self.home_score:
            self.match.winner_id = self.match.away_team_id
        else:
            self.match.winner_id = None

    def execute_with_audit(self) -> Writer[MatchEntity]:
        """Execute result recording and emit a Writer audit log entry."""
        self.execute()
        message = (
            f"Reported match {self.match.id}: {self.home_score}-{self.away_score} "
            f"(winner={self.match.winner_id})"
        )
        return Writer(self.match, [message])

    def undo(self) -> None:
        if self._memento is None:
            return

        self.match.home_score = self._memento.home_score
        self.match.away_score = self._memento.away_score
        self.match.status = self._memento.status
        self.match.winner_id = self._memento.winner_id

    def undo_with_audit(self) -> Writer[MatchEntity]:
        """Restore the previous match state and emit a Writer audit log entry."""
        if self._memento is None:
            return Writer(self.match, [f"No prior state to undo for match {self.match.id}"])

        self.undo()
        message = (
            f"Undid result for match {self.match.id}; "
            f"restored status={self.match.status.value}"
        )
        return Writer(self.match, [message])
