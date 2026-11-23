"""In-memory simulation cache with per-match probability history."""

from collections import defaultdict
from functools import lru_cache
from threading import Lock

from app.schemas.simulation import SimulationHistoryPoint, SimulationResponse


class SimulationCache:
    """Thread-safe cache storing latest simulation results and per-match history."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._latest: dict[int, SimulationResponse] = {}
        self._history: dict[int, list[SimulationHistoryPoint]] = defaultdict(list)

    def get_latest(self, tournament_id: int) -> SimulationResponse | None:
        """Return cached simulation response marked cached=True, or None."""
        with self._lock:
            cached = self._latest.get(tournament_id)
            if cached is None:
                return None
            return cached.model_copy(
                update={
                    "cached": True,
                    "history": list(self._history.get(tournament_id, [])),
                }
            )

    def set_result(
        self,
        tournament_id: int,
        response: SimulationResponse,
        history_point: SimulationHistoryPoint,
    ) -> SimulationResponse:
        """Store simulation response and append/update its probability history point."""
        with self._lock:
            prior = [
                point
                for point in self._history[tournament_id]
                if point.completed_matches < history_point.completed_matches
            ]
            prior.append(history_point)
            self._history[tournament_id] = prior

            stored = response.model_copy(update={"history": list(prior)})
            self._latest[tournament_id] = stored
            return stored

    def invalidate(self, tournament_id: int, clear_history: bool = False) -> None:
        """Invalidate cached latest simulation result after bracket/match changes."""
        with self._lock:
            self._latest.pop(tournament_id, None)
            if clear_history:
                self._history.pop(tournament_id, None)

    def clear(self) -> None:
        """Clear all cached simulation entries and histories."""
        with self._lock:
            self._latest.clear()
            self._history.clear()


@lru_cache
def get_simulation_cache() -> SimulationCache:
    """Return the shared SimulationCache singleton."""
    return SimulationCache()
