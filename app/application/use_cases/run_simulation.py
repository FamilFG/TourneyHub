"""Use case for running and retrieving cached Monte Carlo tournament simulations."""

import random
import time
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_visible_tournament_or_404
from app.application.use_cases._match_sync import models_to_domain_rounds
from app.core.metrics import get_metrics
from app.domain.entities import TeamEntity, TournamentEntity
from app.domain.enums import MatchStatus, TournamentFormat, TournamentStatus
from app.domain.monads import Left
from app.infrastructure.cache.simulation_cache import get_simulation_cache
from app.infrastructure.database.models.round_model import RoundModel
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.database.models.user_model import UserModel
from app.infrastructure.repositories.match_repository import MatchRepository
from app.infrastructure.repositories.tournament_repository import TournamentRepository
from app.infrastructure.workers.simulation_worker import SimulationWorker
from app.schemas.simulation import (
    SimulationHistoryPoint,
    SimulationResponse,
    SimulationRunRequest,
    TeamProbabilityResponse,
)

DEFAULT_ASSUMPTIONS = (
    "Equal baseline team strength for unplayed fixtures (uniform 0-4 goals per match); "
    "probabilities are statistical estimates, not guarantees."
)


class RunSimulationUseCase:
    """Orchestrates Monte Carlo simulation execution, caching, and metrics."""

    def __init__(
        self,
        db: Session,
        worker: SimulationWorker | None = None,
    ) -> None:
        """Initialize the use case with a DB session and optional worker."""
        self.db = db
        self.worker = worker or SimulationWorker()

    def run(
        self,
        tournament_id: int,
        payload: SimulationRunRequest,
        current_user: UserModel,
    ) -> SimulationResponse:
        """Execute a fresh Monte Carlo simulation and store it in cache."""
        tournament = get_visible_tournament_or_404(
            TournamentRepository(self.db),
            tournament_id,
            current_user,
        )
        rounds = self._load_simulatable_rounds(tournament)
        return self._compute_and_cache(tournament, rounds, payload)

    def get_latest(
        self,
        tournament_id: int,
        current_user: UserModel | None,
    ) -> SimulationResponse:
        """Return cached simulation results or compute defaults on cache miss."""
        tournament = get_visible_tournament_or_404(
            TournamentRepository(self.db),
            tournament_id,
            current_user,
        )
        rounds = self._load_simulatable_rounds(tournament)

        cached = get_simulation_cache().get_latest(tournament.id)
        if cached is not None:
            return cached

        return self._compute_and_cache(tournament, rounds, SimulationRunRequest())

    def _load_simulatable_rounds(self, tournament: TournamentModel) -> list[RoundModel]:
        if tournament.status in ("draft", "registration", "cancelled"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Cannot simulate tournament while status is '{tournament.status}'"
                ),
            )
        rounds = MatchRepository(self.db).list_rounds_with_matches(tournament.id)
        if not rounds:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Simulation requires a generated bracket or schedule",
            )
        return rounds

    def _compute_and_cache(
        self,
        tournament: TournamentModel,
        rounds: list[RoundModel],
        payload: SimulationRunRequest,
    ) -> SimulationResponse:
        teams = TournamentRepository(self.db).list_teams(tournament)
        team_entities = [
            TeamEntity(id=t.id, name=t.name, captain_id=t.captain_id) for t in teams
        ]
        team_name_by_id = {t.id: t.name for t in teams}
        tournament_entity = TournamentEntity(
            id=tournament.id,
            name=tournament.name,
            format=TournamentFormat(tournament.format),
            status=TournamentStatus(tournament.status),
            organizer_id=tournament.organizer_id,
        )

        _, entity_by_id, _ = models_to_domain_rounds(rounds)
        all_entities = list(entity_by_id.values())
        completed_matches = sum(
            1
            for m in all_entities
            if not m.is_bye and m.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER)
        )
        remaining_matches = sum(
            1
            for m in all_entities
            if not m.is_bye and m.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER)
        )

        rng = random.Random(payload.seed) if payload.seed is not None else None
        start = time.perf_counter()
        result = self.worker.execute(
            tournament=tournament_entity,
            teams=team_entities,
            matches=all_entities,
            iterations=payload.iterations,
            rng=rng,
        )
        elapsed = time.perf_counter() - start

        if result.is_left():
            assert isinstance(result, Left)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(result.value),
            )

        get_metrics().record_simulation_run(tournament.format, elapsed)
        raw_probs: dict[int, float] = result.value  # type: ignore[union-attr]

        probabilities = [
            TeamProbabilityResponse(
                team_id=team_id,
                team_name=team_name_by_id.get(team_id, f"Team {team_id}"),
                win_probability=prob,
            )
            for team_id, prob in raw_probs.items()
        ]
        probabilities.sort(key=lambda item: (-item.win_probability, item.team_name))

        now = datetime.now(UTC)
        history_point = SimulationHistoryPoint(
            completed_matches=completed_matches,
            label=f"After {completed_matches} match(es)",
            probabilities=raw_probs,
            recorded_at=now,
        )
        response = SimulationResponse(
            tournament_id=tournament.id,
            format=tournament.format,
            status=tournament.status,
            iterations=payload.iterations,
            seed=payload.seed,
            is_estimate=True,
            assumptions=DEFAULT_ASSUMPTIONS,
            completed_matches=completed_matches,
            remaining_matches=remaining_matches,
            cached=False,
            probabilities=probabilities,
            computed_at=now,
        )
        return get_simulation_cache().set_result(
            tournament_id=tournament.id,
            response=response,
            history_point=history_point,
        )
