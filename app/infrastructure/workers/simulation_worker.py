"""Worker wrapper for executing Monte Carlo tournament simulations."""

import random

from app.domain.entities import MatchEntity, TeamEntity, TournamentEntity
from app.domain.exceptions import ValidationError
from app.domain.monads import Either
from app.domain.services.simulation_service import SimulationService


class SimulationWorker:
    """Executes pure Python Monte Carlo simulations outside the HTTP router layer."""

    def __init__(self, simulation_service: SimulationService | None = None) -> None:
        self._simulation_service = simulation_service or SimulationService()

    def execute(
        self,
        tournament: TournamentEntity,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        iterations: int = 10_000,
        rng: random.Random | None = None,
        strength_mode: str = "equal",
    ) -> Either[ValidationError, dict[int, float]]:
        """Run N Monte Carlo simulations and return Either an error or probabilities."""
        return self._simulation_service.run_safe(
            tournament=tournament,
            teams=teams,
            matches=matches,
            iterations=iterations,
            rng=rng,
            strength_mode=strength_mode,
        )
