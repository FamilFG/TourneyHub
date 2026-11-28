# Changelog

All notable changes to **TourneyHub** are documented in this file.

## [Unreleased]
### Added
- Form-weighted Monte Carlo strength mode (`strength_mode="equal" | "form"`) and read-only `POST /api/v1/tournaments/{id}/simulation/what-if` endpoint comparing baseline vs hypothetical match scores.
- Persistent `audit_logs` table with Alembic migration `20261128_0002` and `GET /api/v1/tournaments/{id}/audit-log` endpoint tracking bracket generation, result entry, and result corrections.
- CSV download endpoint `GET /api/v1/tournaments/{id}/export?resource=standings|matches`.
- Enriched Swagger/OpenAPI metadata (`v0.3.0`), GitHub PR template, and live README badges.
- Added `tests/test_advanced_features_api.py` bringing the automated test suite to `98 passed` (`94%` coverage) and synchronized repository documentation and QA reports.

## [0.2.0-beta] — 2026-11-24
### Added
- `SingleEliminationStrategy`, `DoubleEliminationStrategy`, `BracketStrategy` + `BracketFactory` refactoring (`docs/refactoring.md`).
- Deterministic `StandingsService`, `GoalDifferenceTieBreaker`, `HeadToHeadTieBreaker`, and `CachedStandingsService`.
- `ReportResultCommand` (with `undo()`), `BracketProgressionObserver`, `Either`/`Maybe`/`Writer`/`ListMonad`, and seeded `SimulationService`.
- Match result reporting/correction endpoints (`POST`/`PATCH /api/v1/matches/{id}/result`) with optimistic locking (`409 Conflict`), downstream bracket reset, `/standings`, `/bracket`, `/simulation`, and `/metrics`.
- Full DevOps & QA stack (`docker-compose.yml`, Nginx 80/20 canary routing, Prometheus, Grafana, GitHub Actions CI, integration & regression suites, and QA reports).

## [0.1.0-alpha] — 2026-11-22
### Added
- FastAPI core application (`/health`, `/docs`), SQLAlchemy 2.0 schema (`20261123_0001`), JWT auth & RBAC (`organizer`, `captain`, `admin`, public `spectator`).
- Tournament CRUD, team registration, pure Python `RoundRobinStrategy`, and initial bracket generation endpoints.
