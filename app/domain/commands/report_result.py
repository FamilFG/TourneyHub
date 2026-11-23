"""Command pattern for reporting and undoing match results."""

from dataclasses import dataclass

from app.domain.entities import MatchEntity
from app.domain.enums import MatchStatus
from app.domain.exceptions import DrawNotAllowedError, ValidationError


@dataclass
class MatchMemento:
    #snapshot of match state before command execution so we can undo
    home_score: int | None
    away_score: int | None
    status: MatchStatus
    winner_id: int | None


class ReportResultCommand:
    #encapsulates entering a result and undoing it if needed
    def __init__(
        self,
        match: MatchEntity,
        home_score: int,
        away_score: int,
        allow_draws: bool = True,
    ):
        self.match = match
        self.home_score = home_score
        self.away_score = away_score
        self.allow_draws = allow_draws
        self._memento: MatchMemento | None = None

    def execute(self) -> None:
        #scores cannot be negative
        if self.home_score < 0 or self.away_score < 0:
            raise ValidationError("scores cannot be negative")

        #in elimination draws are forbidden
        if not self.allow_draws and self.home_score == self.away_score:
            raise DrawNotAllowedError("draws are not allowed in elimination matches")

        #save backup memento before modifying
        self._memento = MatchMemento(
            home_score=self.match.home_score,
            away_score=self.match.away_score,
            status=self.match.status,
            winner_id=self.match.winner_id,
        )

        #apply result
        self.match.home_score = self.home_score
        self.match.away_score = self.away_score
        self.match.status = MatchStatus.COMPLETED

        if self.home_score > self.away_score:
            self.match.winner_id = self.match.home_team_id
        elif self.away_score > self.home_score:
            self.match.winner_id = self.match.away_team_id
        else:
            self.match.winner_id = None

    def undo(self) -> None:
        #restores match to its previous state
        if self._memento is None:
            return

        self.match.home_score = self._memento.home_score
        self.match.away_score = self._memento.away_score
        self.match.status = self._memento.status
        self.match.winner_id = self._memento.winner_id
