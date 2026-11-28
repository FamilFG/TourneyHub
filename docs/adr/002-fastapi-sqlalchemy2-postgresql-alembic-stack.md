# ADR-002: FastAPI, SQLAlchemy 2.0, PostgreSQL 16 & Alembic Stack

- **Status:** Accepted
- **Date:** 2026-11-22
- **Scope:** `app/main.py`, `app/core/config.py`, `app/infrastructure/database/`, `migrations/`, `docker-compose.yml`

## Context
TourneyHub requires a strongly typed REST API with automatic interactive documentation for team collaboration and frontend integration, relational integrity for nested tournament structures (`users` -> `tournaments` -> `teams` -> `rounds` -> `matches` -> `standings` -> `audit_logs`), repeatable schema migrations, and fast local test execution without external infrastructure overhead.

## Decision
Adopt **Python 3.12**, **FastAPI** (with **Pydantic v2** and `pydantic-settings`), **SQLAlchemy 2.0** (`psycopg` v3 driver), **PostgreSQL 16** for containerized runtime, and **Alembic** for versioned schema migrations (`20261123_0001_initial_schema`, `20261128_0002_add_audit_logs`). Test suites override the `get_db` FastAPI dependency with an isolated in-memory SQLite session in `tests/conftest.py`.

## Alternatives Considered
- **NoSQL Document Store (MongoDB):** Weak foreign-key guarantees across match brackets, composite primary keys `(tournament_id, team_id)` in `tournament_teams`, and transactional standings updates.
- **Raw SQL without an ORM / Migration Tool:** Avoids ORM learning curve, but sacrifices typed query ergonomics and repeatable schema evolution across local, staging, and production environments.

## Consequences
- **Positive:** Live OpenAPI / Swagger UI (`/docs`) acts as an always-up-to-date contract for frontend and QA development.
- **Positive:** Database schema changes are versioned in `migrations/versions/` and applied cleanly via `alembic upgrade head`.
- **Trade-off:** Using in-memory SQLite in `pytest` while running PostgreSQL 16 in Docker requires avoiding PostgreSQL-only SQL dialects in repository queries and verifying the live Compose stack separately.
