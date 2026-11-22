"""Bracket generation and match query endpoints."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import (
    CurrentUser,
    DbSession,
    OptionalCurrentUser,
    get_visible_tournament_or_404,
)
from app.application.use_cases.generate_bracket import GenerateBracketUseCase
from app.infrastructure.database.models.match_model import MatchModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.schemas.match import BracketResponse, MatchResponse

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
