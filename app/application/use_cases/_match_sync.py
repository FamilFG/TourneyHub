"""Shared ORM-to-domain synchronization helpers for tournament use cases."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.domain.commands.report_result import ReportResultCommand
from app.domain.entities import MatchEntity, RoundEntity, TeamEntity
from app.domain.enums import MatchStatus, TournamentFormat
from app.domain.exceptions import DrawNotAllowedError, ValidationError
from app.domain.services.standings_service import StandingsService
from app.domain.services.tournament_service import TournamentService
from app.infrastructure.database.models.match_model import MatchModel
from app.infrastructure.database.models.round_model import RoundModel
from app.infrastructure.database.models.standing_model import StandingModel
from app.infrastructure.database.models.team_model import TeamModel
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.repositories.standing_repository import StandingRepository
from app.schemas.match import BracketResponse, MatchResponse, RoundResponse
from app.schemas.standing import StandingResponse


def is_bye_match(match: MatchModel) -> bool:
    """Return True when a match represents an automatic bye (or empty LB double-bye)."""
    has_single_team = (match.home_team_id is None) != (match.away_team_id is None)
    is_single_bye = has_single_team and match.status == "completed" and match.winner_id is not None
    is_empty_double_bye = (
        match.home_team_id is None
        and match.away_team_id is None
        and match.status == "completed"
        and match.winner_id is None
    )
    return is_single_bye or is_empty_double_bye


def match_model_to_entity(match: MatchModel) -> MatchEntity:
    """Convert a SQLAlchemy MatchModel into a pure domain MatchEntity."""
    return MatchEntity(
        id=match.id,
        round_number=match.round.round_number if match.round is not None else 0,
        home_team_id=match.home_team_id,
        away_team_id=match.away_team_id,
        home_score=match.home_score,
        away_score=match.away_score,
        status=MatchStatus(match.status),
        winner_id=match.winner_id,
        is_bye=is_bye_match(match),
    )


def models_to_domain_rounds(
    rounds: list[RoundModel],
    tournament_format: str | None = None,
) -> tuple[list[RoundEntity], dict[int, MatchEntity], dict[int, MatchModel]]:
    """Build domain RoundEntity list plus lookup maps keyed by MatchModel.id."""
    domain_rounds: list[RoundEntity] = []
    entity_by_id: dict[int, MatchEntity] = {}
    model_by_id: dict[int, MatchModel] = {}

    for round_row in sorted(rounds, key=lambda r: r.round_number):
        sorted_models = sorted(round_row.matches, key=lambda m: m.id)
        round_entities: list[MatchEntity] = []
        for match_idx, match_row in enumerate(sorted_models):
            entity = MatchEntity(
                id=match_row.id,
                round_number=round_row.round_number,
                home_team_id=match_row.home_team_id,
                away_team_id=match_row.away_team_id,
                home_score=match_row.home_score,
                away_score=match_row.away_score,
                status=MatchStatus(match_row.status),
                winner_id=match_row.winner_id,
                next_match_index=match_idx // 2,
                is_bye=is_bye_match(match_row),
            )
            round_entities.append(entity)
            entity_by_id[match_row.id] = entity
            model_by_id[match_row.id] = match_row

        domain_rounds.append(
            RoundEntity(
                round_number=round_row.round_number,
                name=round_row.name,
                matches=round_entities,
            )
        )

    if tournament_format == TournamentFormat.DOUBLE_ELIMINATION.value:
        from app.domain.strategies.double_elimination import DoubleEliminationStrategy

        DoubleEliminationStrategy.wire_routing(domain_rounds)

    return domain_rounds, entity_by_id, model_by_id


def validate_and_apply_result_command(
    match: MatchModel,
    tournament_format: str,
    home_score: int,
    away_score: int,
    result_status: str,
    requested_winner_id: int | None,
    is_correction: bool = False,
) -> tuple[int, int, str, int | None, list[str]]:
    """Validate result rules via ReportResultCommand and return updated fields + audit logs."""
    entity = match_model_to_entity(match)
    target_status = MatchStatus(result_status)
    allow_draws = tournament_format == TournamentFormat.ROUND_ROBIN.value

    try:
        if is_correction:
            writer = ReportResultCommand.correct_with_audit(
                match=entity,
                home_score=home_score,
                away_score=away_score,
                allow_draws=allow_draws,
                result_status=target_status,
                winner_id=requested_winner_id,
            )
        else:
            cmd = ReportResultCommand(
                match=entity,
                home_score=home_score,
                away_score=away_score,
                allow_draws=allow_draws,
                result_status=target_status,
                winner_id=requested_winner_id,
            )
            writer = cmd.execute_with_audit()
    except (DrawNotAllowedError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if requested_winner_id is not None and requested_winner_id != entity.winner_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provided winner_id does not match the match scores",
        )

    return (
        home_score,
        away_score,
        entity.status.value,
        entity.winner_id,
        list(writer.logs),
    )


def sync_standings(
    db: Session,
    tournament: TournamentModel,
    teams: list[TeamModel],
    rounds: list[RoundModel],
    commit: bool = False,
) -> list[StandingModel]:
    """Recalculate standings via domain StandingsService and persist to DB."""
    team_entities = [
        TeamEntity(id=t.id, name=t.name, captain_id=t.captain_id) for t in teams
    ]
    _, entity_by_id, _ = models_to_domain_rounds(rounds)
    standings = StandingsService().calculate(team_entities, list(entity_by_id.values()))
    return StandingRepository(db).replace_for_tournament(
        tournament.id,
        standings,
        commit=commit,
    )


def resolve_tournament_status(
    tournament: TournamentModel,
    teams: list[TeamModel],
    rounds: list[RoundModel],
) -> str:
    """Compute the appropriate tournament lifecycle status from current match states."""
    team_entities = [
        TeamEntity(id=t.id, name=t.name, captain_id=t.captain_id) for t in teams
    ]
    _, entity_by_id, _ = models_to_domain_rounds(rounds)
    all_entities = list(entity_by_id.values())

    winner = TournamentService().get_tournament_winner(
        TournamentFormat(tournament.format),
        team_entities,
        all_entities,
    )
    if winner.is_some():
        return "finished"

    has_played_or_live = any(
        not e.is_bye and e.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER, MatchStatus.LIVE)
        for e in all_entities
    )
    if has_played_or_live:
        return "in_progress"
    return "seeded"


def build_bracket_response(
    tournament: TournamentModel,
    rounds: list[RoundModel],
) -> BracketResponse:
    """Convert TournamentModel and RoundModel list into BracketResponse."""
    round_responses = [
        RoundResponse(
            id=round_row.id,
            tournament_id=round_row.tournament_id,
            round_number=round_row.round_number,
            name=round_row.name,
            matches=[
                MatchResponse.model_validate(match)
                for match in sorted(round_row.matches, key=lambda m: m.id)
            ],
        )
        for round_row in rounds
    ]
    return BracketResponse(
        tournament_id=tournament.id,
        format=tournament.format,
        status=tournament.status,
        rounds=round_responses,
    )


def build_standing_responses(rows: list[StandingModel]) -> list[StandingResponse]:
    """Convert StandingModel rows into StandingResponse schemas with team names."""
    responses: list[StandingResponse] = []
    for row in rows:
        item = StandingResponse.model_validate(row)
        item.team_name = row.team.name if row.team is not None else None
        responses.append(item)
    return responses
