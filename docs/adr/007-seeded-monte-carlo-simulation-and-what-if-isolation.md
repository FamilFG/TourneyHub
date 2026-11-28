# ADR-007: Seeded Monte Carlo Simulator & Read-Only What-If Isolation

- **Status:** Accepted
- **Date:** 2026-11-28
- **Scope:** `app/domain/services/simulation_service.py`, `app/application/use_cases/run_simulation.py`, `app/infrastructure/workers/simulation_worker.py`, `app/infrastructure/cache/simulation_cache.py`

## Context
Tournament organizers and spectators want win-probability forecasts that update as match results arrive, plus interactive hypothetical "what-if" exploration ("What happens to team odds if Team A upsets Team B 3-0?"). Simulations must be reproducible in automated tests and demos, distinguish between naive uniform odds and current-form weighting, execute quickly without third-party math libraries, and **never** corrupt real persisted tournament data during hypothetical queries.

## Decision
1. **Pure Python Seeded Monte Carlo Engine (`SimulationService`):** Simulates remaining fixtures `N` times (default `10,000`) using Python's standard `random.Random(seed)` when a deterministic seed is provided, supporting `strength_mode="equal"` and `"form"` (derived from current tournament points and goal difference) across Round Robin, Single Elimination, and Double Elimination.
2. **Scoped In-Memory Result Cache (`SimulationCache`) with Invalidations & History:** Stores the latest computed probabilities and historical progression checkpoints per tournament, automatically invalidating cache entries whenever a new match result or correction is committed.
3. **Read-Only What-If Endpoint (`POST /api/v1/tournaments/{id}/simulation/what-if`):** Builds fresh in-memory domain entities (`models_to_domain_rounds`), applies hypothetical scores exclusively to the ephemeral copy, runs both baseline and scenario simulations using the same RNG seed for fair comparison, and returns per-team `delta` values without touching PostgreSQL.

## Alternatives Considered
- **Persisting Temporary What-If Branches in PostgreSQL:** Introduces cleanup hazards, concurrency noise with real matches, and unnecessary database writes for spectator exploration.
- **Exact Combinatorial Enumeration:** Exponentially intractable as remaining unplayed fixtures grow beyond ~12–15 matches; Monte Carlo scales linearly (`O(N * remaining_matches)`), completing 10,000 trials in ~0.1 seconds locally.

## Consequences
- **Positive:** 100% reproducible tests and demos via `seed`; spectators can run unlimited what-if scenarios with zero risk of mutating official brackets.
- **Positive:** `SimulationWorker` isolates execution behind an explicit worker boundary paired with Prometheus `simulation_duration_seconds` timing.
- **Trade-off:** In-memory `SimulationCache` is per-process and resets on container restart (acceptable because `GET /simulation` recomputes on cache miss).
