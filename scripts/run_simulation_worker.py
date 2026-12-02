"""Simulation worker entrypoint for background Monte Carlo execution."""

from __future__ import annotations

import logging
import os
import signal
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.application.use_cases.run_simulation import RunSimulationUseCase
from app.infrastructure.cache.simulation_cache import get_simulation_cache
from app.infrastructure.database.models.round_model import RoundModel
from app.infrastructure.database.models.tournament_model import TournamentModel
from app.infrastructure.database.session import get_session_factory
from app.infrastructure.workers.simulation_worker import SimulationWorker
from app.schemas.simulation import SimulationRunRequest

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("tourneyhub.worker")

_RUNNING = True


def _handle_stop(signum: int, _frame: object) -> None:
    global _RUNNING
    logger.info("Received signal %s; shutting down simulation worker cleanly.", signum)
    _RUNNING = False


def run_once(worker: SimulationWorker | None = None) -> int:
    """Refresh missing simulation snapshots for active tournaments with brackets."""
    sim_worker = worker or SimulationWorker()
    cache = get_simulation_cache()
    iterations = int(os.getenv("WORKER_SIM_ITERATIONS", "2000"))
    processed = 0
    session_factory = get_session_factory()

    with session_factory() as db:
        tournaments = (
            db.query(TournamentModel)
            .filter(TournamentModel.status.notin_(("draft", "registration", "cancelled")))
            .all()
        )
        for tournament in tournaments:
            has_rounds = (
                db.query(RoundModel.id)
                .filter(RoundModel.tournament_id == tournament.id)
                .first()
                is not None
            )
            if not has_rounds:
                continue
            if cache.get_latest(tournament.id) is not None:
                continue

            use_case = RunSimulationUseCase(db=db, worker=sim_worker)
            rounds = use_case._load_simulatable_rounds(tournament)
            use_case._compute_and_cache(
                tournament=tournament,
                rounds=rounds,
                payload=SimulationRunRequest(iterations=iterations),
            )
            processed += 1
            logger.info(
                "Computed initial simulation snapshot for tournament_id=%s (%s iterations).",
                tournament.id,
                iterations,
            )

    return processed


def main() -> None:
    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    poll_interval = float(os.getenv("WORKER_POLL_INTERVAL_SECONDS", "15"))
    worker = SimulationWorker()
    logger.info(
        "TourneyHub SimulationWorker initialized (%s); polling every %.1fs.",
        type(worker).__name__,
        poll_interval,
    )

    while _RUNNING:
        try:
            processed = run_once(worker=worker)
            logger.debug(
                "Simulation worker cycle complete; snapshots_computed=%d.",
                processed,
            )
        except Exception:
            logger.exception("Simulation worker iteration failed.")

        time.sleep(min(poll_interval, 1.0) if poll_interval <= 1.0 else poll_interval)


if __name__ == "__main__":
    main()