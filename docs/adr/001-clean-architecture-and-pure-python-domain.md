# ADR-001: Clean Architecture and Pure Python Domain Engine

- **Status:** Accepted
- **Date:** 2026-11-22
- **Scope:** `app/domain/`, `app/application/`, `app/infrastructure/`, `app/api/`, `tests/unit/test_architecture.py`

## Context
TourneyHub combines framework-heavy web concerns (HTTP routing, JWT verification, ORM persistence, Prometheus metrics, CSV formatting) with intricate tournament algorithms (circle-method Round Robin generation, power-of-two bye placement, Single/Double Elimination progression, multi-level tie-breakers, and 10,000-iteration Monte Carlo simulations). Coupling tournament math directly to SQLAlchemy models or FastAPI request handlers makes domain logic slow to test, fragile during database migrations, and prone to merge conflicts across parallel developers.

## Decision
Structure the backend strictly around **Clean Architecture** with inward-pointing dependencies:
1. `app/domain/` is restricted exclusively to the Python standard library (`dataclasses`, `enum`, `abc`, `random`, `typing`) and defines pure entities, exceptions, strategies, commands, services, and monads.
2. `app/schemas/` defines framework-agnostic Pydantic v2 API contracts without importing `fastapi`, `sqlalchemy`, `app.api`, or `app.infrastructure`.
3. `app/application/use_cases/` orchestrates transactions, permission checks, repository calls, and domain services.
4. `app/infrastructure/` implements SQLAlchemy 2.0 ORM models, repositories, caching, and worker execution.
5. `app/api/` exposes versioned `/api/v1` FastAPI routers and dependency injection.
6. Automated AST architecture fitness tests in `tests/unit/test_architecture.py` enforce these boundaries in CI on every commit.

## Alternatives Considered
- **Django / Fat ORM Model Architecture:** Faster initial scaffolding, but binds bracket algorithms directly to database queries and migrations, making unit tests slower and blocking parallel development of the domain engine and database layer.
- **Flat Service-Script Structure:** Mixing FastAPI handlers and SQL queries together; causes high coupling and makes refactoring bracket strategies significantly riskier.

## Consequences
- **Positive:** Pure domain unit and property-based tests run without a database or HTTP stack in under half a second.
- **Positive:** Automated CI enforcement prevents accidental framework leaks into `app/domain/`.
- **Trade-off:** Requires explicit mapping between ORM models (`MatchModel`, `RoundModel`) and domain dataclasses (`MatchEntity`, `RoundEntity`) in `app/application/use_cases/_match_sync.py`.
