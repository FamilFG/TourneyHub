# Changelog

All notable changes to **TourneyHub** are documented in this file.

## [1.0.0] — 2026-12-02
### Added
- **Full React 18 / Vite 5 SPA (`app/frontend/`):** Broadcast Carbon dark/light UI with spectator views, Organizer/Captain/Admin workflows, stacked Double Elimination bracket lanes (`Winners Bracket`, `Losers Bracket`, `Grand Final`), Monte Carlo probability chart & What-If sandbox, persistent Audit Log timeline, CSV downloads, and Admin moderation console.
- **Complete Double Elimination Engine:** `DoubleEliminationStrategy` (Winners, Losers & Grand Final routing + auto-byes), `BracketProgressionObserver` loser/winner routing, cascade resets on result corrections, loser-drop audit messages, and Double Elimination Monte Carlo simulation.
- **Security & API Hardening:** JWT revocation via `users.token_version` (`20261201_0003` Alembic migration), startup guard rejecting insecure default `SECRET_KEY` in production, UTF-8 72-byte `bcrypt` validation, CSV formula-injection neutralization, anonymous What-If `10,000`-iteration cap, `DELETE /tournaments/{id}`, `DELETE /tournaments/{id}/teams/{team_id}`, `POST /matches/{id}/start`, and pagination.
- **Production 9-Service Stack & Caching:** Redis 7 backed `SimulationCache`, active background simulation worker (`scripts/run_simulation_worker.py`), multi-stage `frontend` container, Nginx SPA routing with canary `api`/`api-v2` split and endpoint rate limiting, plus idempotent `scripts/seed_demo_data.py`.
- **Observability, Feature Toggles & Engineering Verification:** Runtime feature toggles (`GET /api/v1/features`), `/health` & `/ready` probes, `X-Request-ID`/`X-Release-Channel`/`X-App-Version` headers, AST Clean Architecture & NFR benchmark tests (`143` automated tests), CI `--cov-fail-under=85` + `docker-build` + `frontend-build` gates, and `ADR-001`–`ADR-010`.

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
