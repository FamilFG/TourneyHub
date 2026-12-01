"""Use case for correcting a previously recorded match result."""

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
from app.domain.enums import MatchStatus, TournamentFormat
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
from app.schemas.match import MatchResponse, MatchResultCorrection, MatchResultResponse


class CorrectMatchResultUseCase:
    """Correct a recorded result inside a transaction and cascade recalculations."""

    def __init__(self, db: Session) -> None:
        """Initialize the use case with an active SQLAlchemy session."""
        self.db = db

    def execute(
        self,
        match_id: int,
        payload: MatchResultCorrection,
        current_user: UserModel,
    ) -> MatchResultResponse:
        """Update a completed/walkover match result and recalculate downstream state."""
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

        if tournament.status not in ("seeded", "in_progress", "finished"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot correct match results while tournament is '{tournament.status}'"
                ),
            )
        if is_bye_match(match):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot correct an automatic bye match",
            )
        if match.status not in ("completed", "walkover"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Match does not have a recorded result to correct",
            )
        if match.home_team_id is None or match.away_team_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Both teams must be assigned before correcting a result",
            )
        if payload.version is not None and payload.version != match.version:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Match was modified concurrently (version mismatch)",
            )

        old_score = f"{match.home_score}-{match.away_score}"
        old_winner_id = match.winner_id
        expected_version = payload.version if payload.version is not None else match.version

        home_score, away_score, new_status, new_winner_id, base_logs = (
            validate_and_apply_result_command(
                match=match,
                tournament_format=tournament.format,
                home_score=payload.home_score,
                away_score=payload.away_score,
                result_status=payload.status,
                requested_winner_id=payload.winner_id,
                is_correction=True,
            )
        )
        audit_logs = [
            *base_logs,
            (
                f"Corrected by {current_user.email} "
                f"(previous={old_score}, reason={payload.reason})"
            ),
        ]

        try:
            updated = match_repo.update_result_optimistic(
                match=match,
                expected_version=expected_version,
                home_score=home_score,
                away_score=away_score,
                status=new_status,
                winner_id=new_winner_id,
            )
            if not updated:
                self.db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Match was modified concurrently (version mismatch)",
                )

            self.db.refresh(match)
            rounds = match_repo.list_rounds_with_matches(tournament.id)

            if tournament.format == TournamentFormat.SINGLE_ELIMINATION.value:
                self._propagate_and_cascade_correction(
                    rounds=rounds,
                    match_id=match.id,
                    old_winner_id=old_winner_id,
                    new_winner_id=new_winner_id,
                    audit_logs=audit_logs,
                )
            elif tournament.format == TournamentFormat.DOUBLE_ELIMINATION.value:
                self._propagate_and_cascade_double_elimination(
                    rounds=rounds,
                    match_id=match.id,
                    old_winner_id=old_winner_id,
                    new_winner_id=new_winner_id,
                    audit_logs=audit_logs,
                )

            teams = tournament_repo.list_teams(tournament)
            sync_standings(self.db, tournament, teams, rounds, commit=False)
            tournament.status = resolve_tournament_status(tournament, teams, rounds)
            AuditLogRepository(self.db).record_many(
                tournament.id,
                "result_corrected",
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
        get_metrics().record_match_result("correct")

        return MatchResultResponse(
            match=MatchResponse.model_validate(match),
            tournament_status=tournament.status,
            audit_log=audit_logs,
        )

    def _propagate_and_cascade_double_elimination(
        self,
        rounds: list[RoundModel],
        match_id: int,
        old_winner_id: int | None,
        new_winner_id: int | None,
        audit_logs: list[str],
    ) -> None:
        domain_rounds, entity_by_id, model_by_id = models_to_domain_rounds(
            rounds,
            tournament_format=TournamentFormat.DOUBLE_ELIMINATION.value,
        )
        source = entity_by_id.get(match_id)
        if source is None:
            return

        if new_winner_id != old_winner_id:
            if source.next_winner_round_idx is not None and source.next_match_index is not None:
                self._reset_de_branch(
                    domain_rounds,
                    model_by_id,
                    source.next_winner_round_idx,
                    source.next_match_index,
                    source.next_winner_slot,
                    audit_logs,
                )
            if (
                not source.is_bye
                and source.next_loser_round_idx is not None
                and source.next_loser_match_idx is not None
            ):
                self._reset_de_branch(
                    domain_rounds,
                    model_by_id,
                    source.next_loser_round_idx,
                    source.next_loser_match_idx,
                    source.next_loser_slot,
                    audit_logs,
                )

        ts = TournamentService()
        ts.register_observer(BracketProgressionObserver(domain_rounds))
        ts.notify_match_completed(source)

        for entity_id, entity in entity_by_id.items():
            model_row = model_by_id[entity_id]
            if (
                model_row.home_team_id != entity.home_team_id
                or model_row.away_team_id != entity.away_team_id
                or model_row.status != entity.status.value
                or model_row.winner_id != entity.winner_id
            ):
                model_row.home_team_id = entity.home_team_id
                model_row.away_team_id = entity.away_team_id
                model_row.status = entity.status.value
                model_row.winner_id = entity.winner_id

    def _reset_de_branch(
        self,
        domain_rounds: list,
        model_by_id: dict,
        round_idx: int,
        match_idx: int,
        slot: str | None,
        audit_logs: list[str],
    ) -> None:
        if not (0 <= round_idx < len(domain_rounds)):
            return
        matches = domain_rounds[round_idx].matches
        if not (0 <= match_idx < len(matches)):
            return

        target = matches[match_idx]
        if slot == "home":
            target.home_team_id = None
        elif slot == "away":
            target.away_team_id = None

        model_row = model_by_id.get(target.id)
        if target.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) and not target.is_bye:
            target.home_score = None
            target.away_score = None
            target.status = MatchStatus.SCHEDULED
            target.winner_id = None
            if model_row is not None:
                model_row.home_score = None
                model_row.away_score = None
                model_row.status = "scheduled"
                model_row.winner_id = None
                model_row.version += 1
            audit_logs.append(
                f"Reset downstream match {target.id} in {domain_rounds[round_idx].name} to scheduled"
            )
        elif target.is_bye and target.status == MatchStatus.COMPLETED:
            target.is_bye = False
            target.status = MatchStatus.SCHEDULED
            target.winner_id = None
            if model_row is not None:
                model_row.status = "scheduled"
                model_row.winner_id = None

        if target.next_winner_round_idx is not None and target.next_match_index is not None:
            self._reset_de_branch(
                domain_rounds,
                model_by_id,
                target.next_winner_round_idx,
                target.next_match_index,
                target.next_winner_slot,
                audit_logs,
            )
        if (
            not target.is_bye
            and target.next_loser_round_idx is not None
            and target.next_loser_match_idx is not None
        ):
            self._reset_de_branch(
                domain_rounds,
                model_by_id,
                target.next_loser_round_idx,
                target.next_loser_match_idx,
                target.next_loser_slot,
                audit_logs,
            )

    def _propagate_and_cascade_correction(
        self,
        rounds: list[RoundModel],
        match_id: int,
        old_winner_id: int | None,
        new_winner_id: int | None,
        audit_logs: list[str],
    ) -> None:
        position = self._find_match_position(rounds, match_id)
        if position is None:
            return
        round_idx, match_idx = position
        if round_idx >= len(rounds) - 1:
            return

        next_matches = sorted(rounds[round_idx + 1].matches, key=lambda m: m.id)
        target_idx = match_idx // 2
        if target_idx >= len(next_matches):
            return

        target_match = next_matches[target_idx]
        if match_idx % 2 == 0:
            target_match.home_team_id = new_winner_id
        else:
            target_match.away_team_id = new_winner_id

        if new_winner_id != old_winner_id and target_match.status in ("completed", "walkover"):
            self._reset_downstream_match(rounds, round_idx + 1, target_idx, audit_logs)

    def _reset_downstream_match(
        self,
        rounds: list[RoundModel],
        round_idx: int,
        match_idx: int,
        audit_logs: list[str],
    ) -> None:
        round_matches = sorted(rounds[round_idx].matches, key=lambda m: m.id)
        if match_idx >= len(round_matches):
            return

        target = round_matches[match_idx]
        if target.status in ("completed", "walkover") and not is_bye_match(target):
            target.home_score = None
            target.away_score = None
            target.status = "scheduled"
            target.winner_id = None
            target.version += 1
            audit_logs.append(
                f"Reset downstream match {target.id} in {rounds[round_idx].name} to scheduled"
            )

        if round_idx + 1 < len(rounds):
            next_matches = sorted(rounds[round_idx + 1].matches, key=lambda m: m.id)
            next_idx = match_idx // 2
            if next_idx < len(next_matches):
                further = next_matches[next_idx]
                if match_idx % 2 == 0:
                    further.home_team_id = None
                else:
                    further.away_team_id = None
                self._reset_downstream_match(rounds, round_idx + 1, next_idx, audit_logs)

    def _find_match_position(
        self,
        rounds: list[RoundModel],
        match_id: int,
    ) -> tuple[int, int] | None:
        for round_idx, round_row in enumerate(rounds):
            sorted_matches = sorted(round_row.matches, key=lambda m: m.id)
            for match_idx, match_row in enumerate(sorted_matches):
                if match_row.id == match_id:
                    return round_idx, match_idx
        return None
