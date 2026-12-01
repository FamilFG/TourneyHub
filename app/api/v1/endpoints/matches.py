"""Bracket generation, match query, and result reporting endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import (
    CurrentUser,
    DbSession,
    OptionalCurrentUser,
    get_tournament_or_404,
    get_visible_tournament_or_404,
)
from app.application.use_cases._match_sync import match_model_to_entity
from app.application.use_cases.correct_match_result import CorrectMatchResultUseCase
from app.application.use_cases.generate_bracket import GenerateBracketUseCase
from app.application.use_cases.get_bracket import GetBracketUseCase
from app.application.use_cases.report_match_result import ReportMatchResultUseCase
from app.core.permissions import ensure_tournament_owner_or_admin
from app.domain.exceptions import InvalidStateTransitionError, ValidationError
from app.domain.services.tournament_service import TournamentService
from app.infrastructure.database.models.match_model import MatchModel
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.match import (
    BracketResponse,
    MatchResponse,
    MatchResultCorrection,
    MatchResultCreate,
    MatchResultResponse,
)

router = APIRouter()


@router.post(
    "/tournaments/{tournament_id}/generate",
    response_model=BracketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["tournaments"],
)
def generate_tournament_bracket(
    tournament_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> BracketResponse:
    """Generate rounds and matches for a tournament in registration status."""
    return GenerateBracketUseCase(db).execute(tournament_id, current_user)


@router.get(
    "/tournaments/{tournament_id}/bracket",
    response_model=BracketResponse,
    tags=["tournaments"],
)
def get_tournament_bracket(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> BracketResponse:
    """Return the full bracket/schedule grouped by rounds for a visible tournament."""
    return GetBracketUseCase(db).execute(tournament_id, current_user)


@router.get(
    "/tournaments/{tournament_id}/matches",
    response_model=list[MatchResponse],
    tags=["matches"],
)
def list_tournament_matches(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> list[MatchModel]:
    """List all matches for a visible tournament ordered by round and ID."""
    tournament_repo = TournamentRepository(db)
    get_visible_tournament_or_404(tournament_repo, tournament_id, current_user)
    return MatchRepository(db).list_by_tournament(tournament_id)


@router.get(
    "/matches/{match_id}",
    response_model=MatchResponse,
    tags=["matches"],
)
def get_match(
    match_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> MatchModel:
    """Return details for a single match if its tournament is visible."""
    match = MatchRepository(db).get_by_id(match_id)
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )
    get_visible_tournament_or_404(
        TournamentRepository(db),
        match.tournament_id,
        current_user,
    )
    return match


@router.post(
    "/matches/{match_id}/start",
    response_model=MatchResponse,
    tags=["matches"],
)
def start_match(
    match_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> MatchModel:
    """Transition a scheduled match with two assigned teams into live status."""
    match_repo = MatchRepository(db)
    tournament_repo = TournamentRepository(db)

    match = match_repo.get_by_id(match_id)
    if match is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )
    tournament = get_tournament_or_404(tournament_repo, match.tournament_id)
    ensure_tournament_owner_or_admin(current_user, tournament)

    if tournament.status not in ("seeded", "in_progress"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot start a match while tournament is '{tournament.status}'",
        )

    entity = match_model_to_entity(match)
    try:
        writer = TournamentService().start_match(entity)
    except (ValidationError, InvalidStateTransitionError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    match.status = entity.status.value
    match.version += 1
    if tournament.status == "seeded":
        tournament.status = "in_progress"
    AuditLogRepository(db).record_many(
        tournament.id,
        "match_started",
        list(writer.logs),
        match_id=match.id,
        actor=current_user,
        commit=False,
    )
    db.commit()
    db.refresh(match)
    return match


@router.post(
    "/matches/{match_id}/result",
    response_model=MatchResultResponse,
    tags=["matches"],
)
def report_match_result(
    match_id: int,
    payload: MatchResultCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> MatchResultResponse:
    """Report a match result, advance knockout brackets, and recalculate standings."""
    return ReportMatchResultUseCase(db).execute(match_id, payload, current_user)


@router.patch(
    "/matches/{match_id}/result",
    response_model=MatchResultResponse,
    tags=["matches"],
)
def correct_match_result(
    match_id: int,
    payload: MatchResultCorrection,
    current_user: CurrentUser,
    db: DbSession,
) -> MatchResultResponse:
    """Correct a recorded match result, cascade bracket resets, and sync standings."""
    return CorrectMatchResultUseCase(db).execute(match_id, payload, current_user)
