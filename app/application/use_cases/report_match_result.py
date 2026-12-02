"""Use case for reporting an initial match result."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_tournament_or_404
from app.application.use_cases._match_sync import (
    is_bye_match,
    models_to_domain_rounds,
    resolve_tournament_status,
    sync_standings,
    validate_and_apply_result_command,
)
from app.core.metrics import get_metrics
from app.core.permissions import ensure_tournament_owner_or_admin
from app.domain.enums import TournamentFormat
from app.domain.services.tournament_service import (
    BracketProgressionObserver,
    TournamentService,
)
from app.infrastructure.cache.simulation_cache import get_simulation_cache
from app.infrastructure.database.models.round_model import RoundModel
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.match import MatchResponse, MatchResultCreate, MatchResultResponse


class ReportMatchResultUseCase:
    """Validate permissions, apply ReportResultCommand, advance bracket, and sync standings."""

    def __init__(self, db: Session) -> None:
        """Initialize the use case with an active SQLAlchemy session."""
        self.db = db

    def execute(
        self,
        match_id: int,
        payload: MatchResultCreate,
        current_user: UserModel,
    ) -> MatchResultResponse:
        """Record an initial match result with optimistic locking."""
        match_repo = MatchRepository(self.db)
        tournament_repo = TournamentRepository(self.db)

        match = match_repo.get_by_id(match_id)
        if match is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Match not found",
            )

        tournament = get_tournament_or_404(tournament_repo, match.tournament_id)
        ensure_tournament_owner_or_admin(current_user, tournament)

        if tournament.status in ("draft", "registration", "cancelled"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot report match results while tournament is '{tournament.status}'"
                ),
            )
        if is_bye_match(match):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot report a result for an automatic bye match",
            )
        if match.status in ("completed", "walkover"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Match result has already been recorded; use PATCH to correct it",
            )
        if tournament.status not in ("seeded", "in_progress"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot report match results while tournament is '{tournament.status}'"
                ),
            )
        if match.home_team_id is None or match.away_team_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Both teams must be assigned before reporting a result",
            )
        if payload.version is not None and payload.version != match.version:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Match was modified concurrently (version mismatch)",
            )

        expected_version = payload.version if payload.version is not None else match.version
        home_score, away_score, new_status, winner_id, audit_logs = (
            validate_and_apply_result_command(
                match=match,
                tournament_format=tournament.format,
                home_score=payload.home_score,
                away_score=payload.away_score,
                result_status=payload.status,
                requested_winner_id=payload.winner_id,
            )
        )

        try:
            updated = match_repo.update_result_optimistic(
                match=match,
                expected_version=expected_version,
                home_score=home_score,
                away_score=away_score,
                status=new_status,
                winner_id=winner_id,
            )
            if not updated:
                self.db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Match was modified concurrently (version mismatch)",
                )

            self.db.refresh(match)
            rounds = match_repo.list_rounds_with_matches(tournament.id)

            if (
                tournament.format
                in (
                    TournamentFormat.SINGLE_ELIMINATION.value,
                    TournamentFormat.DOUBLE_ELIMINATION.value,
                )
                and winner_id is not None
            ):
                self._advance_elimination(
                    rounds,
                    tournament.format,
                    match.id,
                    winner_id,
                    audit_logs,
                )

            teams = tournament_repo.list_teams(tournament)
            sync_standings(self.db, tournament, teams, rounds, commit=False)
            tournament.status = resolve_tournament_status(tournament, teams, rounds)
            AuditLogRepository(self.db).record_many(
                tournament.id,
                "result_reported",
                audit_logs,
                match_id=match.id,
                actor=current_user,
                commit=False,
            )
            self.db.commit()
            self.db.refresh(match)
            self.db.refresh(tournament)
        except Exception:
            self.db.rollback()
            raise

        get_simulation_cache().invalidate(tournament.id)
        get_metrics().record_match_result("report")

        return MatchResultResponse(
            match=MatchResponse.model_validate(match),
            tournament_status=tournament.status,
            audit_log=audit_logs,
        )

    def _advance_elimination(
        self,
        rounds: list[RoundModel],
        tournament_format: str,
        match_id: int,
        winner_id: int,
        audit_logs: list[str],
    ) -> None:
        domain_rounds, entity_by_id, model_by_id = models_to_domain_rounds(
            rounds,
            tournament_format=tournament_format,
        )
        source_entity = entity_by_id[match_id]
        loser_id = (
            source_entity.away_team_id
            if winner_id == source_entity.home_team_id
            else source_entity.home_team_id
        )

        tournament_service = TournamentService()
        tournament_service.register_observer(BracketProgressionObserver(domain_rounds))
        tournament_service.notify_match_completed(source_entity)

        for entity_id, entity in entity_by_id.items():
            model_row = model_by_id[entity_id]
            changed = (
                model_row.home_team_id != entity.home_team_id
                or model_row.away_team_id != entity.away_team_id
                or model_row.status != entity.status.value
                or model_row.winner_id != entity.winner_id
            )
            if changed:
                if (
                    entity.is_bye
                    and entity.winner_id is not None
                    and model_row.winner_id != entity.winner_id
                ):
                    audit_logs.append(
                        f"Auto-advanced team {entity.winner_id} via bye in downstream match {model_row.id}"
                    )
                elif (
                    entity.bracket_side == "losers"
                    and loser_id is not None
                    and loser_id in (entity.home_team_id, entity.away_team_id)
                    and winner_id not in (entity.home_team_id, entity.away_team_id)
                ):
                    audit_logs.append(
                        f"Dropped loser {loser_id} to Losers Bracket match {model_row.id}"
                    )
                else:
                    audit_logs.append(
                        f"Advanced winner {winner_id} to downstream match {model_row.id}"
                    )
                model_row.home_team_id = entity.home_team_id
                model_row.away_team_id = entity.away_team_id
                model_row.status = entity.status.value
                model_row.winner_id = entity.winner_id
