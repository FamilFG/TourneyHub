# Changelog

All notable changes to **TourneyHub** are documented in this file.

## [0.4.0] — Unreleased
### Added
- Runtime **Feature Toggles** (`FEATURE_WHAT_IF_SIMULATION`, `FEATURE_FORM_STRENGTH_SIMULATION`, `FEATURE_CSV_EXPORT`, `FEATURE_DOUBLE_ELIMINATION`) with kill-switch guards (`503`) and `GET /api/v1/features`.
- **Liveness vs. Readiness Probes:** updated `GET /health` with release channel/version metadata and added database-backed `GET /ready` (`200` / `503`).
- **Observability & Canary Headers:** HTTP middleware attaches `X-Request-ID`, `X-Release-Channel` (`stable` on `api`, `canary` on `api-v2` in `docker-compose.yml`), and `X-App-Version`.
- **Architecture & NFR Verification:** automated AST Clean Architecture & router fitness checks (`tests/unit/test_architecture.py`), hardening tests (`tests/test_engineering_hardening.py`), and domain latency benchmarks (`tests/unit/test_performance_nfr.py`).
- **CI Quality Gates:** enforced `--cov-fail-under=85` and added `docker-build` CI job in `.github/workflows/ci.yml`.
- **Architecture Decision Records:** added `docs/adr/README.md` and `ADR-001` through `ADR-010`.

## [0.3.0] — 2026-11-28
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
