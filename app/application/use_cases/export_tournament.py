"""Use case for exporting tournament standings and match schedules as CSV."""

import csv
import io
import re
from typing import Literal

from sqlalchemy.orm import Session

from app.api.deps import get_visible_tournament_or_404
from app.application.use_cases._match_sync import is_bye_match
from app.application.use_cases.get_standings import GetStandingsUseCase
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository

CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _slugify(name: str, fallback_id: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or f"tournament_{fallback_id}"


def _sanitize_csv_cell(value: str) -> str:
    """Neutralize spreadsheet formula triggers (CWE-1236) when exporting untrusted text."""
    if value and value[0] in CSV_FORMULA_PREFIXES:
        return f"'{value}"
    return value


class ExportTournamentUseCase:
    """Serialize tournament standings or match fixtures into downloadable CSV."""

    def __init__(self, db: Session) -> None:
        """Initialize the use case with an active SQLAlchemy session."""
        self.db = db

    def execute(
        self,
        tournament_id: int,
        resource: Literal["standings", "matches"],
        current_user: UserModel | None,
    ) -> tuple[str, str]:
        """Return (filename, csv_content) for a visible tournament."""
        tournament_repo = TournamentRepository(self.db)
        tournament = get_visible_tournament_or_404(
            tournament_repo,
            tournament_id,
            current_user,
        )
        filename = f"tourneyhub_{_slugify(tournament.name, tournament.id)}_{resource}.csv"

        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)

        if resource == "standings":
            rows = GetStandingsUseCase(self.db).execute(tournament_id, current_user)
            writer.writerow(
                [
                    "position",
                    "team_id",
                    "team_name",
                    "played",
                    "wins",
                    "draws",
                    "losses",
                    "goals_for",
                    "goals_against",
                    "goal_difference",
                    "points",
                ]
            )
            for row in rows:
                writer.writerow(
                    [
                        row.position,
                        row.team_id,
                        _sanitize_csv_cell(row.team_name or f"Team {row.team_id}"),
                        row.played,
                        row.wins,
                        row.draws,
                        row.losses,
                        row.goals_for,
                        row.goals_against,
                        row.goal_difference,
                        row.points,
                    ]
                )
        else:
            teams = tournament_repo.list_teams(tournament)
            team_name_by_id = {team.id: team.name for team in teams}
            rounds = MatchRepository(self.db).list_rounds_with_matches(tournament.id)
            writer.writerow(
                [
                    "round_number",
                    "round_name",
                    "match_id",
                    "home_team",
                    "away_team",
                    "home_score",
                    "away_score",
                    "status",
                    "winner",
                    "version",
                ]
            )
            for round_row in rounds:
                for match in sorted(round_row.matches, key=lambda m: m.id):
                    bye = is_bye_match(match)
                    home_name = (
                        team_name_by_id.get(match.home_team_id, f"Team {match.home_team_id}")
                        if match.home_team_id is not None
                        else ("BYE" if bye else "TBD")
                    )
                    away_name = (
                        team_name_by_id.get(match.away_team_id, f"Team {match.away_team_id}")
                        if match.away_team_id is not None
                        else ("BYE" if bye else "TBD")
                    )
                    winner_name = (
                        team_name_by_id.get(match.winner_id, f"Team {match.winner_id}")
                        if match.winner_id is not None
                        else ""
                    )
                    writer.writerow(
                        [
                            round_row.round_number,
                            _sanitize_csv_cell(round_row.name),
                            match.id,
                            _sanitize_csv_cell(home_name),
                            _sanitize_csv_cell(away_name),
                            "" if match.home_score is None else match.home_score,
                            "" if match.away_score is None else match.away_score,
                            match.status,
                            _sanitize_csv_cell(winner_name),
                            match.version,
                        ]
                    )

        return filename, buffer.getvalue()
