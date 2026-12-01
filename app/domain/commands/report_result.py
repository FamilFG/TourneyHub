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
        result_status: MatchStatus = MatchStatus.COMPLETED,
        winner_id: int | None = None,
    ) -> None:
        self.match = match
        self.home_score = home_score
        self.away_score = away_score
        self.allow_draws = allow_draws
        self.result_status = result_status
        self.winner_id = winner_id
        self._memento: MatchMemento | None = None

    def execute(self) -> None:
        if self.home_score < 0 or self.away_score < 0:
            raise ValidationError("scores cannot be negative")

        if self.result_status == MatchStatus.WALKOVER:
            if self.winner_id is None or self.winner_id not in (
                self.match.home_team_id,
                self.match.away_team_id,
            ):
                raise ValidationError("walkover winner_id must be one of the two teams in the match")
            if self.winner_id == self.match.home_team_id and self.home_score < self.away_score:
                raise ValidationError("walkover winner score cannot be lower than opponent score")
            if self.winner_id == self.match.away_team_id and self.away_score < self.home_score:
                raise ValidationError("walkover winner score cannot be lower than opponent score")

            self._memento = MatchMemento(
                home_score=self.match.home_score,
                away_score=self.match.away_score,
                status=self.match.status,
                winner_id=self.match.winner_id,
            )
            self.match.home_score = self.home_score
            self.match.away_score = self.away_score
            self.match.status = MatchStatus.WALKOVER
            self.match.winner_id = self.winner_id
            return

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

    @classmethod
    def correct_with_audit(
        cls,
        match: MatchEntity,
        home_score: int,
        away_score: int,
        allow_draws: bool = True,
        result_status: MatchStatus = MatchStatus.COMPLETED,
        winner_id: int | None = None,
    ) -> Writer[MatchEntity]:
        """Undo a prior recorded result via Command+Memento, then apply the replacement."""
        original = MatchMemento(
            home_score=match.home_score,
            away_score=match.away_score,
            status=match.status,
            winner_id=match.winner_id,
        )
        logs: list[str] = []
        if match.home_score is not None and match.away_score is not None:
            prior_cmd = cls(
                match=match,
                home_score=match.home_score,
                away_score=match.away_score,
                allow_draws=True,
                result_status=match.status,
                winner_id=match.winner_id,
            )
            prior_cmd._memento = MatchMemento(
                home_score=None,
                away_score=None,
                status=MatchStatus.SCHEDULED,
                winner_id=None,
            )
            logs.extend(prior_cmd.undo_with_audit().logs)

        new_cmd = cls(
            match=match,
            home_score=home_score,
            away_score=away_score,
            allow_draws=allow_draws,
            result_status=result_status,
            winner_id=winner_id,
        )
        try:
            applied = new_cmd.execute_with_audit()
        except Exception:
            match.home_score = original.home_score
            match.away_score = original.away_score
            match.status = original.status
            match.winner_id = original.winner_id
            raise
        return Writer(applied.value, [*logs, *applied.logs])
