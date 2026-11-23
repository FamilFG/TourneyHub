"""Tournament standings query endpoints."""

from fastapi import APIRouter

from app.api.deps import DbSession, OptionalCurrentUser
from app.application.use_cases.get_standings import GetStandingsUseCase
from app.schemas.standing import StandingResponse

router = APIRouter()


@router.get(
    "/tournaments/{tournament_id}/standings",
    response_model=list[StandingResponse],
    tags=["standings"],
)
def get_tournament_standings(
    tournament_id: int,
    current_user: OptionalCurrentUser,
    db: DbSession,
) -> list[StandingResponse]:
    """Return ordered standings for a visible tournament."""
    return GetStandingsUseCase(db).execute(tournament_id, current_user)
