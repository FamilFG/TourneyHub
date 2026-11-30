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

from app.infrastructure.workers.simulation_worker import SimulationWorker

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
        logger.debug("Simulation worker heartbeat active; awaiting simulation tasks.")
        time.sleep(min(poll_interval, 1.0) if poll_interval <= 1.0 else poll_interval)


if __name__ == "__main__":
    main()