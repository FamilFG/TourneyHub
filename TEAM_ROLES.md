# TourneyHub — Team Roles, Ownership & Day-by-Day Roadmap

This document defines the exact division of responsibilities across our 5-person team for **TourneyHub**, along with folder ownership boundaries, concrete deliverables, a flexible 10-session roadmap, and Git workflow rules.

All technical requirements, API contracts, domain rules, and engineering standards follow [README.md](./README.md) and [PROJECT_SPEC.md](./PROJECT_SPEC.md).

---

## 1. Team Overview & Folder Ownership

To avoid merge conflicts and keep everyone's work clearly visible in Git history, **each member owns specific folders and files**. Do not edit files outside your assigned folders without coordinating first (especially shared schemas or core configuration).

| # | Member | Role | Owned Folders & Files | Primary Focus |
|---|---|---|---|---|
| **1** | **Famil** | Tech Lead, Backend API & Database | `app/main.py`, `app/core/`, `app/api/`, `app/application/`, `app/infrastructure/`, `app/schemas/`, `migrations/`, `alembic.ini`, `requirements.txt`, `requirements-dev.txt`, `.gitignore` | Project skeleton, FastAPI app & CORS, PostgreSQL models & Alembic migrations, Auth/JWT & RBAC (4 roles), Tournament/Team/Match/Standings API endpoints, wiring Domain + DB, reviewing & merging PRs |
| **2** | **Yusif** | Tournament Engine (Pure Python Domain) | `app/domain/`, `tests/unit/domain/`, `docs/refactoring.md` | Entities & enums, `BracketStrategy` (`RoundRobinStrategy`, `SingleEliminationStrategy`, optional `DoubleEliminationStrategy`), `StandingsService` + tie-breakers, OOP Design Patterns, Monads, Refactoring report, Monte Carlo simulator (Should-have), domain unit & property-based tests |
| **3** | **Kamran** | Frontend UI & Demo Seed Data | `app/frontend/`, `scripts/seed_demo_data.py` | React Web UI connected to FastAPI `/api/v1` (login/register, tournament list & creation, team registration, schedule/bracket view, standings table, match result entry, public spectator page), demo seeding script, optional simulator UI |
| **4** | **Danil** | Documentation, UML Diagrams & Presentation | `docs/requirements.md`, `docs/product-backlog.md`, `docs/project-plan.md`, `docs/risk-register.md`, `docs/architecture.md`, `docs/database.md`, `docs/api.md`, `docs/uml/` | SRS & user stories, MoSCoW product backlog, sprint/project plan & risk register, all 7 UML diagrams in `docs/uml/`, final demo slides & presentation script |
| **5** | **Tural** | DevOps, CI/CD & QA Testing | `docker-compose.yml`, `infra/`, `.github/workflows/ci.yml`, `tests/integration/`, `tests/regression/`, `tests/conftest.py`, `docs/test-plan.md`, `docs/reports/` | Docker & Docker Compose (`api`, `db`, `nginx`, `prometheus`, `grafana`, simulation `worker`), GitHub Actions CI (`pytest` + linter), test plan, API/DB integration tests, edge-case regression tests, coverage & defect reports |

---

## 2. Detailed Role Checklists & Deliverables

### 1. Famil — Tech Lead, Backend API & Database
**Owns:** API foundation, persistence, authentication, use-case orchestration, and PR integration.

**Checklist:**
- [x] Initialize repo skeleton (`requirements.txt`, `requirements-dev.txt`, `.gitignore`, package structure).
- [x] Set up FastAPI entry point (`app/main.py`) with `/health`, `/metrics` (Prometheus), `CORSMiddleware`, and router wiring (`app/api/v1/router.py`).
- [x] Implement configuration, logging & security (`app/core/config.py`, `logging.py`, `metrics.py`, `security.py`, `permissions.py`).
- [x] Implement SQLAlchemy base, session management, and models (`user`, `tournament`, `team`, `tournament_teams`, `match`, `round`, `standing`).
- [x] Configure and generate Alembic database migrations (`alembic.ini`, `migrations/`).
- [x] Implement repositories (`app/infrastructure/repositories/`: `user`, `tournament`, `team`, `match`, `standing`) to decouple DB queries from application logic.
- [x] Define Pydantic request/response schemas (`app/schemas/`).
- [x] Implement Auth & Users endpoints (`/auth/register`, `/auth/login`, `/auth/me`, `/users/me`, `/admin/users`) with JWT and RBAC for all 4 roles (`Organizer`, `Team Captain`, `Spectator`, `Admin`).
- [x] Implement Tournaments, Teams, Bracket Generation, and Match query endpoints (`/tournaments`, `/tournaments/{id}/teams`, `/tournaments/{id}/generate`, `/tournaments/{id}/matches`, `/matches/{id}`).
- [x] Wire remaining `app/application/use_cases/` and endpoints (`/matches/{id}/result` POST & PATCH with transactions, optimistic locking via `MatchModel.version` returning `409 Conflict` on concurrent updates, `Writer` monad audit trail exposure, `/tournaments/{id}/standings`, and `/tournaments/{id}/bracket`).
- [x] Optional (Should-have): add `/tournaments/{id}/simulation` endpoints returning team win/advancement probabilities, per-match probability history (for the chart), cache invalidation, and seeded reproducibility.
- [x] Advanced backend polish: form-weighted & read-only What-If Monte Carlo simulation (`/simulation/what-if`), persistent `audit_logs` table + migration `20261128_0002` (`/audit-log`), CSV export (`/export`), and OpenAPI/GitHub showcase polish.
- [ ] Review and merge team Pull Requests into `main`, and manage release stages via Git tags & GitHub Releases (`v0.1.0-alpha` and `v0.2.0-beta` published; next: `v0.9.0-rc1`, `v1.0.0`).

---

### 2. Yusif — Tournament Engine (Pure Python Domain Logic)
**Owns:** Pure business rules, bracket algorithms, standings, OOP design patterns, monads, and domain unit tests.
> **Important rule:** Code inside `app/domain/` must stay pure Python — **never import FastAPI, SQLAlchemy, or HTTP objects** inside `app/domain/`.

**Checklist:**
- [x] Define domain entities (`UserEntity`, `TeamEntity`, `MatchEntity`, `RoundEntity`, `StandingEntity`, `TournamentEntity`), domain exceptions (`exceptions.py`), and enums (`roles.py`, `tournament_status.py`, `match_status.py`, `tournament_format.py`).
- [x] Implement initial `BracketService` with simple `if format == ...` branching (preserved at baseline commit `18c71aa`).
- [x] Implement `RoundRobinStrategy` (supporting even and odd team counts with byes, ensuring `n*(n-1)/2` matches and no team playing twice in the same round).
- [x] Implement `SingleEliminationStrategy` (supporting power-of-two brackets and byes for non-power-of-two counts, `n-1` total matches).
- [x] Refactor `BracketService` into **Strategy + Factory** patterns (`BracketStrategy` interface + concrete strategies + factory selection) from the saved `if/elif` baseline commit (`18c71aa`) and document code smells plus before/after maintainability metrics (e.g., cyclomatic complexity, MTTR) in `docs/refactoring.md`.
- [x] Implement `StandingsService` with deterministic tie-breaker strategies (`goal_difference.py`, `head_to_head.py`).
- [x] Implement remaining OOP Design Patterns where they solve real problems:
  - **Command:** `ReportResult` (`app/domain/commands/report_result.py`) supporting result entry and correction/undo.
  - **Observer:** automatic standings/bracket progression updates triggered when a match result is recorded.
  - **Decorator:** caching wrapper around `StandingsService`.
- [x] Implement functional error handling / monads (`app/domain/monads/`):
  - `Either` (bracket validation returning error or valid bracket, and wrapping simulation requests that cannot run).
  - `Maybe` (optional values such as tournament winner or next match).
  - `Writer` (audit trail for draw, result entry, and result correction).
  - `List` (`bind`) for Round Robin pair generation.
- [x] Write thorough unit and **property-based tests** (e.g., `hypothesis` or parametrized property checks: `n*(n-1)/2` Round Robin matches, `n-1` Single Elimination matches, no team plays twice in the same round) in `tests/unit/domain/` covering Round Robin, Single Elimination, byes, standings, tie-breakers, and result correction.
- [x] Optional (Should-have): implement `DoubleEliminationStrategy` and the seeded **Monte Carlo probability simulator** (`simulation_service.py` + `test_simulation.py`).

---

### 3. Kamran — Frontend UI & Demo Seed Data
**Owns:** Browser user interface and realistic demo data for testing and presentation.

**Checklist:**
- [x] Agree with Famil on the frontend approach: separate **React** application in `app/frontend/` calling FastAPI `/api/v1` (with `CORSMiddleware` configured).
- [ ] Build Authentication screens: Login and Registration forms with error handling.
- [ ] Build Tournament pages: Public tournament list, Tournament creation form (Organizer), Tournament detail page.
- [ ] Build Team Registration UI (Team Captain registering/managing a team in an open tournament).
- [ ] Build Schedule / Bracket visualization view (displaying rounds, matchups, byes, and winners returned by the backend).
- [ ] Build Standings table view (played, wins, draws, losses, GF, GA, GD, points).
- [ ] Build Match Result Entry & Correction UI (Organizer only, displaying validation/permission/conflict errors and the match result correction audit trail returned by the API).
- [ ] Build Public Spectator view (accessible without signing in).
- [ ] Create `scripts/seed_demo_data.py` to populate sample users, tournaments, teams, and matches for fast testing and the final demo.
- [ ] Optional (Should-have): add Monte Carlo probability table and chart on the tournament page showing how each team's win probability changed after every match (labeled as estimates with simulation count and assumptions).

---

### 4. Danil — Documentation, UML Diagrams & Presentation
**Owns:** Software engineering artifacts, specifications, all 7 UML diagrams, and final presentation materials.

**Checklist:**
- [ ] Write `docs/requirements.md` (SRS: functional & non-functional requirements, 4 user roles & permission matrix, user stories with acceptance criteria).
- [ ] Write `docs/product-backlog.md` (MoSCoW prioritized backlog: Must-have, Should-have, Could-have, Won't-have).
- [ ] Write `docs/project-plan.md` (sprint roadmap, milestones, team responsibilities, Gantt/timeline).
- [ ] Write `docs/risk-register.md` (risks, likelihood/impact, mitigations from Section 18 of `docs/BLUEPRINT.md`).
- [ ] Write `docs/database.md` (entity descriptions, relationships, constraints, `tournament_teams` association).
- [ ] Write `docs/architecture.md` (5-layer architecture, dependency rule, design patterns summary) & `docs/api.md` (summary of `/api/v1` endpoints).
- [ ] Create all **7 UML diagrams** in `docs/uml/` (using PlantUML `.puml` or Mermaid `.md` with exported images):
  1. `use-case.puml` — 4 actors (`Organizer`, `Team Captain`, `Spectator`, `Admin`) and main use cases.
  2. `class.puml` — `User`, `Tournament`, `Team`, `Match`, `Round`, `Standing`, plus key services/strategies.
  3. `sequence-result-entry.puml` — UI → API/Controller → Command → Match → Observer → Standings.
  4. `tournament-state.puml` — `Draft → Registration → Seeded → In Progress → Finished` (plus `Cancelled`).
  5. `match-state.puml` — `Scheduled → Live → Completed` (plus `Walkover`).
  6. `bracket-activity.puml` — bracket generation flow with participant-count/parity validation and format branching.
  7. `docker-architecture.puml` — Docker Compose services (`api`, `db`, `nginx`, `prometheus`, `grafana`).
- [ ] Prepare final demo slides and walkthrough script matching Section 19 of `docs/BLUEPRINT.md`.

---

### 5. Tural — DevOps, CI/CD & QA Testing
**Owns:** Containerization, automated CI pipeline, monitoring, integration/regression tests, and QA reports.

**Checklist:**
- [x] Create `docker-compose.yml` and environment configs (`local`, `staging`, `production`) supporting `db`, `api`, `nginx`, a separate simulation `worker` service, and **blue-green / canary release** of a new bracket algorithm version via Nginx with rollback.
- [x] Create `infra/docker/Dockerfile` and `infra/docker/nginx.conf`.
- [x] Set up `scripts/wait_for_db.py` if needed for container startup ordering.
- [x] Configure GitHub Actions CI (`.github/workflows/ci.yml`) to run `pytest` and a linter (`ruff` or `flake8`) on every Pull Request to `main`.
- [x] Configure test fixtures in `tests/conftest.py` (test database, FastAPI `TestClient`, auth helpers).
- [x] Write API & DB integration tests in `tests/integration/` (`test_auth_api.py`, `test_tournaments_api.py`, `test_results_api.py`, unauthorized access checks).
- [x] Write edge-case regression tests in `tests/regression/test_bracket_edge_cases.py` (odd team counts, byes, duplicate team registration, too few participants, correcting results after later rounds, invalid state transitions, and concurrent result updates verifying optimistic locking `409 Conflict`).
- [x] Write `docs/test-plan.md` (unit, integration, regression strategy, Definition of Done).
- [x] Configure monitoring stack in `infra/prometheus/prometheus.yml` and `infra/grafana/dashboards/` (HTTP request count, latency, match results entered, `simulation_duration_seconds`).
- [x] Generate and save test coverage report (`pytest --cov=app`), defect report, and **defect density** metric in `docs/reports/`.

---

## 3. Day-by-Day Roadmap (10 Working Days — Flexible Pace)

> **Note on pacing:** These 10 "Days" represent **10 Working Days / Work Sessions**, not consecutive calendar days. Spread them across your schedule (for example, 1–2 sessions per week) so every step is completed cleanly without rushing.

### Day 1 — Setup, Skeleton & Initial Specs
- **Famil:** Create repo structure, `.gitignore`, `requirements.txt`, `app/core/config.py`, `app/main.py` (`/health`), and initial Pydantic schemas in `app/schemas/`.
- **Tural:** Create initial `docker-compose.yml` (PostgreSQL service) and basic `.github/workflows/ci.yml` running `pytest`.
- **Danil:** Draft `docs/requirements.md` (roles, functional requirements) and UML #1 (`use-case.puml`).
- **Yusif:** Create pure Python domain entities (`app/domain/entities.py`) and enums (`app/domain/enums/`).
- **Kamran:** Choose frontend technology with Famil and sketch/create layout structure under `app/frontend/`.

### Day 2 — Database & First Tournament Logic
- **Famil:** Implement SQLAlchemy base/session (`app/infrastructure/database/`), all 6 core ORM models + `tournament_teams`, and create the initial Alembic migration.
- **Yusif:** Implement initial `BracketService` (with simple `if format == ...` logic — preserve clean baseline commit) and `RoundRobinStrategy` + unit tests in `tests/unit/domain/test_round_robin.py`.
- **Danil:** Create `docs/product-backlog.md` (MoSCoW) and UML #2 (`class.puml`).
- **Tural:** Create `infra/docker/Dockerfile` and `tests/conftest.py` (test client + DB fixture).
- **Kamran:** Build React shell and navigation layout in `app/frontend/`.

### Day 3 — Authentication & Core CRUD
- **Famil:** Implement password hashing, JWT tokens, RBAC dependencies (`app/core/security.py`, `permissions.py`), Auth endpoints (`/auth/register`, `/auth/login`, `/auth/me`), and Tournament/Team CRUD endpoints.
- **Yusif:** Implement `SingleEliminationStrategy` (including byes for non-power-of-two counts) + unit tests in `tests/unit/domain/test_single_elimination.py`.
- **Kamran:** Build Login, Registration, and Tournament List / Create pages connected to the API.
- **Danil:** Create UML #4 (`tournament-state.puml`), UML #5 (`match-state.puml`), and `docs/database.md`.
- **Tural:** Write `tests/integration/test_auth_api.py` (register, login, role permissions, unauthorized rejection).

### Day 4 — Standings, API Wiring & Strategy Refactoring
- **Yusif:** Refactor `BracketService` to **Strategy + Factory** patterns (`BracketStrategy`), document the refactoring in `docs/refactoring.md`, and implement `StandingsService` + tie-breakers (`goal_difference`, `head_to_head`) + unit tests.
- **Famil:** Implement repositories and application use cases (`CreateTournament`, `RegisterTeam`, `GenerateBracket`, `ReportMatchResult`, `GetStandings`), and wire `/tournaments/{id}/generate`, `/matches/{id}/result`, `/standings`, and `/bracket`.
- **Kamran:** Build Team Registration UI and Tournament Detail page.
- **Danil:** Create `docs/architecture.md` and begin `docs/api.md`.
- **Tural:** Write `tests/integration/test_tournaments_api.py` and `test_results_api.py`.

### Day 5 — First End-to-End MVP Check (Must-Have Milestone)
- **Whole Team:** Verify the core end-to-end flow locally:
  *Register Organizer & Captains → Create Tournament → Register Teams → Generate Round Robin → Enter Match Results → View Updated Standings.*
- **Kamran:** Build initial Match Result Entry form and Standings Table view; create `scripts/seed_demo_data.py`.
- **Danil:** Create UML #3 (`sequence-result-entry.puml`) and UML #6 (`bracket-activity.puml`).
- **Famil & Yusif & Tural:** Fix any integration bugs discovered during the end-to-end check.

### Day 6 — Advanced Design Patterns, Monads & Result Correction
- **Yusif:** Implement **Command** (`ReportResult` with undo/correction), **Observer** (auto-updating standings/bracket), **Decorator** (cached `StandingsService`), and **Monads** (`Either`, `Maybe`, `Writer`, and `List` with `bind` for Round Robin pairs) with unit and property-based tests.
- **Famil:** Integrate result entry/correction (`POST`/`PATCH /matches/{id}/result`) with database transactions, optimistic locking (`MatchModel.version` -> `409 Conflict`), and `Writer` audit trail exposure.
- **Kamran:** Build Bracket Visualization view (Single Elimination rounds & matchups) and Result Correction UI (including audit trail display).
- **Tural:** Write regression tests in `tests/regression/test_bracket_edge_cases.py` (odd teams, byes, duplicate registration, invalid transitions, result correction, and concurrent updates returning `409 Conflict`).
- **Danil:** Write `docs/project-plan.md` and `docs/risk-register.md`.

### Day 7 — Public Pages, Nginx & Monitoring
- **Kamran:** Build Public Spectator tournament page (accessible without login) and polish UI error/permission messages.
- **Tural:** Add `nginx` (`infra/docker/nginx.conf`), `prometheus`, and `grafana` to `docker-compose.yml` and `infra/` (tracking HTTP count, latency, match results entered, `simulation_duration_seconds`), plus `local`/`staging`/`production` configs and blue-green/canary Nginx routing with rollback.
- **Danil:** Create UML #7 (`docker-architecture.puml`) and finalize `docs/api.md`.
- **Famil:** Audit all endpoints for proper HTTP status codes (`401`, `403`, `404`, `409`, `422`), permission enforcement, and Swagger documentation.

### Day 8 — Should-Have Features (Only if MVP Is Completely Stable)
- **Yusif:** Implement seeded **Monte Carlo probability simulator** (`simulation_service.py` + `test_simulation.py`) and optionally `DoubleEliminationStrategy`.
- **Famil:** Add `POST /tournaments/{id}/simulation` and `GET /tournaments/{id}/simulation` endpoints (with background simulation worker integration).
- **Kamran:** Add simulation probability table and win-probability history chart (clearly labeled as estimates with simulation count and assumptions) to the tournament page.
- **Tural:** Add the separate simulation `worker` service to `docker-compose.yml`, run full test suite with coverage (`pytest --cov=app --cov-report=term-missing`), and draft `docs/test-plan.md` + `docs/reports/`.

### Day 9 — Quality Freeze, Coverage & Documentation Check
- **Tural:** Finalize `docs/test-plan.md`, save final coverage report, defect report, and **defect density** metric in `docs/reports/`, and verify GitHub Actions CI is green on `main`.
- **Danil:** Verify all 7 UML diagrams and all markdown docs are complete and consistent with the actual code; finalize presentation slides.
- **Famil, Yusif, Kamran:** Bug fixes only (no risky new features), ensure `scripts/seed_demo_data.py` runs cleanly from scratch, and tag release stages (`v0.1.0-alpha`, `v0.2.0-beta`, `v0.9.0-rc1`, `v1.0.0`).

### Day 10 — Full Stack Test & Demo Rehearsal
- **Whole Team:**
  1. Clone fresh / pull latest `main` and run `docker compose up --build`.
  2. Run `alembic upgrade head` and `python scripts/seed_demo_data.py`.
  3. Rehearse the complete 10-step demo script from Section 19 of `docs/BLUEPRINT.md` (Organizer login → Create tournament → Captain registration → Generate bracket → Enter results → Standings & Bracket → Public Spectator page → Tests/CI/Docker/Strategy walkthrough).

---

## 4. Simple Git & Collaboration Rules

1. **Protect `main`:** Never push directly to `main`. Everyone works on their own branch.
2. **Branch naming:** Use short descriptive names:
   - `feature/db-models`
   - `feature/auth-api`
   - `feature/round-robin`
   - `feature/frontend-bracket`
   - `docs/uml-diagrams`
   - `chore/docker-ci`
3. **Commit under your own GitHub account:** Every member should have clear commits and Pull Requests under their own GitHub profile for clear ownership and auditability.
4. **Pull Requests:**
   - Open a PR into `main` when a task works and tests pass locally.
   - Request a review from **Famil** (or another teammate).
   - Merge only after review approval and green CI checks.
5. **Commit message style:** `feat: ...`, `fix: ...`, `test: ...`, `docs: ...`, `refactor: ...`, `chore: ...`.
6. **Release stages & pinned dependencies:** Keep `requirements.txt` pinned and publish release stages as Git tags and GitHub Releases (`v0.1.0-alpha`, `v0.2.0-beta`, `v0.9.0-rc1`, `v1.0.0`).
7. **Priority rule:** Never start Should-have features (Monte Carlo, Double Elimination, Grafana) until the core **Must-have** flow works end-to-end.
