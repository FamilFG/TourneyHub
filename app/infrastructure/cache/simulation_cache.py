"""Simulation cache with optional Redis backing and in-memory fallback."""

from __future__ import annotations

import logging
import os
from collections import defaultdict
from functools import lru_cache
from threading import Lock
from typing import Any

from app.schemas.simulation import SimulationHistoryPoint, SimulationResponse

logger = logging.getLogger("tourneyhub.cache")

try:
    import redis  # type: ignore[import-not-found]
    from redis.exceptions import RedisError as _RedisError  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    redis = None  # type: ignore[assignment]
    _RedisError = OSError  # type: ignore[misc,assignment]

_CACHE_ERRORS: tuple[type[BaseException], ...] = (_RedisError, OSError, ValueError, TypeError)


class SimulationCache:
    """Thread-safe cache storing latest simulation results and per-match history."""

    def __init__(self, redis_url: str | None = None) -> None:
        self._lock = Lock()
        self._latest: dict[int, SimulationResponse] = {}
        self._history: dict[int, list[SimulationHistoryPoint]] = defaultdict(list)
        self._redis_url = (
            redis_url if redis_url is not None else os.getenv("REDIS_URL", "").strip()
        )
        self._redis_client: Any | None = None

        if self._redis_url and redis is not None:
            try:
                client = redis.Redis.from_url(self._redis_url, decode_responses=True)
                client.ping()
                self._redis_client = client
            except _CACHE_ERRORS as exc:
                logger.warning(
                    "Redis unavailable at %s (%s); using in-memory SimulationCache.",
                    self._redis_url,
                    exc,
                )
                self._redis_client = None

    @staticmethod
    def _latest_key(tournament_id: int) -> str:
        return f"tourneyhub:sim:latest:{tournament_id}"

    @staticmethod
    def _history_key(tournament_id: int) -> str:
        return f"tourneyhub:sim:history:{tournament_id}"

    def _read_redis_history(self, tournament_id: int) -> list[SimulationHistoryPoint]:
        assert self._redis_client is not None
        raw_items = self._redis_client.lrange(self._history_key(tournament_id), 0, -1)
        points: list[SimulationHistoryPoint] = []
        for raw in raw_items:
            points.append(SimulationHistoryPoint.model_validate_json(raw))
        return points

    def get_latest(self, tournament_id: int) -> SimulationResponse | None:
        """Return cached simulation response marked cached=True, or None."""
        with self._lock:
            if self._redis_client is not None:
                try:
                    raw_latest = self._redis_client.get(self._latest_key(tournament_id))
                    if raw_latest is None:
                        return None
                    cached = SimulationResponse.model_validate_json(raw_latest)
                    history = self._read_redis_history(tournament_id)
                    return cached.model_copy(
                        update={"cached": True, "history": history}
                    )
                except _CACHE_ERRORS as exc:
                    logger.warning(
                        "Redis get_latest error (%s); falling back to memory.", exc
                    )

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

            if self._redis_client is not None:
                try:
                    existing = self._read_redis_history(tournament_id)
                    merged = [
                        point
                        for point in existing
                        if point.completed_matches < history_point.completed_matches
                    ]
                    merged.append(history_point)
                    self._history[tournament_id] = merged

                    hist_key = self._history_key(tournament_id)
                    pipe = self._redis_client.pipeline()
                    pipe.delete(hist_key)
                    if merged:
                        pipe.rpush(
                            hist_key,
                            *[point.model_dump_json() for point in merged],
                        )
                    redis_stored = response.model_copy(update={"history": list(merged)})
                    pipe.set(self._latest_key(tournament_id), redis_stored.model_dump_json())
                    pipe.execute()
                    return redis_stored
                except _CACHE_ERRORS as exc:
                    logger.warning("Redis set_result error (%s); kept in memory.", exc)

            return stored

    def invalidate(self, tournament_id: int, clear_history: bool = False) -> None:
        """Invalidate cached latest simulation result after bracket/match changes."""
        with self._lock:
            self._latest.pop(tournament_id, None)
            if clear_history:
                self._history.pop(tournament_id, None)

            if self._redis_client is not None:
                try:
                    keys = [self._latest_key(tournament_id)]
                    if clear_history:
                        keys.append(self._history_key(tournament_id))
                    self._redis_client.delete(*keys)
                except _CACHE_ERRORS as exc:
                    logger.warning("Redis invalidate error (%s).", exc)

    def clear(self) -> None:
        """Clear all cached simulation entries and histories."""
        with self._lock:
            self._latest.clear()
            self._history.clear()

            if self._redis_client is not None:
                try:
                    keys = list(self._redis_client.scan_iter("tourneyhub:sim:*"))
                    if keys:
                        self._redis_client.delete(*keys)
                except _CACHE_ERRORS as exc:
                    logger.warning("Redis clear error (%s).", exc)


@lru_cache
def get_simulation_cache() -> SimulationCache:
    """Return the shared SimulationCache singleton."""
    return SimulationCache()