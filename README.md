<p align="center">
  <img src="./docs/assets/banner.png" alt="TourneyHub Banner" width="100%" />
</p>

<h1 align="center">TourneyHub</h1>

<p align="center">
  <strong>Tournament Management Platform built with Python, FastAPI, PostgreSQL & Clean Architecture</strong>
</p>

<p align="center">
  <a href="https://github.com/FamilFG/TourneyHub/actions/workflows/ci.yml"><img src="https://github.com/FamilFG/TourneyHub/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="https://github.com/FamilFG/TourneyHub/actions/workflows/cd.yml"><img src="https://github.com/FamilFG/TourneyHub/actions/workflows/cd.yml/badge.svg" alt="CD Status" /></a>
  <img src="https://img.shields.io/badge/Coverage-93%25-brightgreen" alt="Coverage 93%" />
  <img src="https://img.shields.io/badge/Tests-165%20passed-success" alt="165 Tests Passed" />
  <img src="https://img.shields.io/badge/Release-v1.0.0-blue" alt="Release v1.0.0" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black" alt="React 18" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Redis-7-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis 7" />
  <img src="https://img.shields.io/badge/pytest-tested-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="pytest" />
  <img src="https://img.shields.io/badge/Ruff-linted-D7FF64?style=for-the-badge&logo=ruff&logoColor=black" alt="Ruff" />
  <img src="https://img.shields.io/badge/Docker-GHCR-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
</p>

<p align="center">
  <a href="#-live-deployment--video-presentation">Live Demo &amp; Video</a> •
  <a href="#-commit-to-production-pipeline">Pipeline</a> •
  <a href="#-highlights--features">Features</a> •
  <a href="#-design-patterns-in-the-code">Design Patterns</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-team--contributions">Team</a>
</p>

---

**TourneyHub** is a full-stack tournament management and probabilistic analytics platform built by **Famil, Yusif, Kamran, Danil, and Tural**: organizers create tournaments (`round_robin`, `single_elimination`, `double_elimination`), team captains register rosters, a pure-Python Clean Architecture domain engine generates deterministic schedules/brackets and standings with tie-breakers, match corrections cascade cleanly with persistent audit logs, spectators explore public standings or run read-only Monte Carlo What-If simulations, and automated CI/CD deploys the containerized application to production on Render.

---

## 🌐 Live Deployment & Video Presentation

- **Live Production App (Render):** [https://tourneyhub-db5s.onrender.com](https://tourneyhub-db5s.onrender.com)
- **Live Health Probe:** [https://tourneyhub-db5s.onrender.com/health](https://tourneyhub-db5s.onrender.com/health)
- **Interactive Swagger API Docs:** [https://tourneyhub-db5s.onrender.com/docs](https://tourneyhub-db5s.onrender.com/docs)
- **Video Presentation (Google Drive):** [Watch TourneyHub Presentation (14:59)](https://drive.google.com/file/d/1lTt-kKG18Olf5-aWNDycsxB7b4IHUpAf/view?usp=sharing)

> *Note:* The live service runs on Render's Free tier (`Oregon US West`) connected to managed Render PostgreSQL (`tourneyhub-db`) and is monitored via UptimeRobot (`/health`). First requests after inactivity may take ~50s to wake up.

### Video Timestamps

| Segment | Content & Covered Practices | Timestamp | Presenter |
|---|---|---|---|
| **0. Introduction** | Team members, TourneyHub overview & pipeline diagram | `00:00` | Danil |
| **1. Repository Tour** | Branches, PRs & commits across all 5 members (`PW#1`, `PW#2`) | `01:28` | Famil |
| **2. App & Container** | Local run + `docker build` & `docker run` (`PW#2`, `PW#5`) | `03:24` | Kamran |
| **3. Tests** | Run `pytest`, intentionally break 1 test, fix & pass (`PW#3`) | `05:37` | Tural |
| **4. Design Patterns** | Live code walkthrough of OOP patterns & *why* (`Bonus`) | `07:09` | Yusif |
| **5. Commit to Production** | Branch -> PR -> CI -> Merge -> CD to GHCR -> Render live refresh (`PW#4`, `PW#6`, `PW#7`) | `09:03` | Famil |
| **6. Failure & Recovery** | Broken deploy -> Render logs -> UptimeRobot alert -> Rollback (`PW#8`) | `11:18` | Tural / Famil |
| **7. Wrap-up** | Lessons learned & team contribution summary | `13:38` | Danil |

---

## 🚀 Commit-to-Production Pipeline

```mermaid
flowchart LR
    DEV["1. Feature Branch + Commit (PW#1)"] --> PR["2. Pull Request to main"]
    PR --> CI["3. GitHub Actions CI: ruff + 165 pytest >=85% + Vite + Docker build (PW#3, PW#4)"]
    CI -->|"Green Checks + Review"| MERGE["4. Merge to main"]
    MERGE --> CD["5. GitHub Actions CD (.github/workflows/cd.yml) -> GHCR (PW#6)"]
    MERGE --> RENDER["6. Render Auto-Deploy (Docker + Alembic + Demo Seed) (PW#5, PW#7)"]
    RENDER --> LIVE["7. Live App: tourneyhub-db5s.onrender.com"]
    LIVE --> MON["8. UptimeRobot /health Monitor + Render Logs & 1-Click Rollback (PW#8)"]
```

1. **Git & Pull Requests (`PW#1`):** All changes flow from feature branches via reviewed PRs into protected `main`.
2. **Continuous Integration (`PW#3`, `PW#4` — [.github/workflows/ci.yml](./.github/workflows/ci.yml)):** Runs `ruff`, `pytest --cov-fail-under=85`, `npm run build` (`app/frontend`), `docker compose config -q`, and both Docker image builds on every PR.
3. **Continuous Delivery (`PW#6` — [.github/workflows/cd.yml](./.github/workflows/cd.yml)):** On merge to `main`, builds the multi-stage [Dockerfile](./Dockerfile) and pushes tagged images (`latest` + `sha-<commit>`) to GitHub Container Registry (`ghcr.io/familfg/tourneyhub`).
4. **Cloud Deployment (`PW#7`):** Render watches `main`, builds the standalone Docker image (React SPA + FastAPI + Alembic migrations + idempotent demo seeding), and serves HTTPS traffic at `https://tourneyhub-db5s.onrender.com`.
5. **Monitoring & Rollback (`PW#8`):** UptimeRobot polls `/health` every 5 minutes; Render logs diagnose failed deploys and 1-click Rollback restores the last healthy release.

> **Project Documentation Hub:**
> - [PROJECT_SPEC.md](./PROJECT_SPEC.md) — Locked enums, scoring rules, tie-breakers, and domain/API handoff contracts
> - [TEAM_ROLES.md](./TEAM_ROLES.md) — 5-person ownership boundaries, checklists, and 10-session roadmap
> - [docs/BLUEPRINT.md](./docs/BLUEPRINT.md) — Complete architectural blueprint & technical design
> - [docs/adr/README.md](./docs/adr/README.md) — Architecture Decision Records (`ADR-001` to `ADR-010`)
> - [CHANGELOG.md](./CHANGELOG.md) — Release stages & feature changelog

---

## ✨ Highlights & Features

### Core Capabilities (Must-Have)
- **Authentication & RBAC:** JWT authentication with `bcrypt` password hashing and backend-enforced role/ownership policies.
- **Tournament Lifecycle Management:** Controlled state machine (`draft` → `registration` → `seeded` → `in_progress` → `finished` / `cancelled`).
- **Team Registration:** Duplicate team prevention per tournament and captain-scoped management.
- **Tournament Formats:** **Round Robin** (circle method with bye handling), **Single Elimination** (power-of-two brackets with automatic byes), and full **Double Elimination** (Winners Bracket, Losers Bracket, Grand Final, loser drops & cascade result resets).
- **Automated Standings & Brackets:** Deterministic rankings (`3` pts win, `1` pt draw in Round Robin, `0` loss) and live bracket progression.

### Advanced Features (Should-Have & Implemented Enhancements)
- **Monte Carlo & What-If Simulator:** Pure Python, seeded RNG simulator (default `10,000` iterations) with `equal` / `form`-weighted strength modes plus read-only **What-If scenario analysis** (`POST /simulation/what-if`).
- **Result Correction & Persistent Audit Trail:** Command/undo recalculation for downstream matches and standings backed by a persistent PostgreSQL `audit_logs` timeline (`GET /audit-log`).
- **CSV Export:** Downloadable tournament standings and match schedules (`GET /export?resource=standings|matches`).
- **Tie-Breakers & Security Hardening:** Goal difference and head-to-head tie-breaking strategies, JWT revocation via `token_version`, optimistic match versioning (`409 Conflict`), CSV formula neutralization, and Nginx endpoint rate limiting.

### User Roles

| Role | Permissions |
|---|---|
| **Organizer** | Create/update/cancel own tournaments, open registration, generate brackets, enter & correct match results |
| **Team Captain** | Register and manage teams in open tournaments, view schedules and standings |
| **Spectator** | Browse public tournaments, brackets, standings, and simulation estimates without signing in |
| **Admin** | Moderate users and override tournament/team management across the platform |

---

## 🏗 System Architecture

TourneyHub follows a **layered Clean Architecture** where all business logic is isolated in pure Python and all outer-layer dependencies point inward.

```mermaid
flowchart TB
    subgraph edge["Client & Edge"]
        UI["React SPA (app/frontend/)"]
        NGINX["Nginx Reverse Proxy (Blue-Green / Canary)"]
    end

    subgraph api_app["API & Application Layers"]
        API["FastAPI v1 Routers (JWT Auth, RBAC, CORS, Pydantic v2)"]
        APP["Application Use Cases (Transactions, Optimistic Locking, Audit Log)"]
    end

    subgraph domain["Pure Python Domain Engine (app/domain/)"]
        STRAT["Bracket Strategies & Factory (Round Robin, Single / Double Elim)"]
        STAND["Standings & Tie-Breakers (Cached Decorator)"]
        CMD["Command (ReportResult + undo) & Observer"]
        MONAD["Monads (Either, Maybe, Writer, List)"]
        SIM["Monte Carlo Simulator (Seeded RNG)"]
    end

    subgraph infra["Data & Background Processing"]
        REPO["SQLAlchemy 2.0 Repositories & Alembic Migrations"]
        DB[("PostgreSQL 16")]
        WORKER["Simulation Worker"]
    end

    subgraph ops["Observability"]
        PROM["Prometheus Metrics"]
        GRAF["Grafana Dashboards"]
    end

    UI -->|"HTTP / JSON"| NGINX
    NGINX -->|"Route v1 / Canary v2"| API
    API --> APP
    APP --> STRAT
    APP --> STAND
    APP --> CMD
    APP --> MONAD
    APP --> REPO
    APP -.->|"Async job"| WORKER
    WORKER --> SIM
    SIM --> STRAT
    SIM --> STAND
    REPO --> DB
    API -.->|"/metrics"| PROM
    WORKER -.->|"Simulation duration"| PROM
    PROM --> GRAF
```

> **Dependency Rule:** `app/domain/` contains **pure Python only** — it never imports FastAPI, SQLAlchemy, or HTTP objects. This keeps bracket algorithms, standings math, and Monte Carlo simulations fast, deterministic, and independently unit-testable. The complete 9-service runtime (`db`, `redis`, `api`, `api-v2`, `worker`, `frontend`, `nginx`, `prometheus`, `grafana`) is orchestrated via `docker-compose.yml`, serving the React SPA and canary API through Nginx at `http://localhost:8080`.

---

## 📁 Project Structure

```text
Software-Engineering-Project/
├── app/
│   ├── main.py                       # FastAPI entrypoint (v1.0.0), headers, /health, /ready & /metrics
│   ├── core/                         # Config, feature toggles, version, logging, metrics, JWT & RBAC
│   ├── schemas/                      # Pydantic v2 request/response contracts
│   ├── api/
│   │   ├── deps.py                   # Auth, role & visibility dependencies
│   │   └── v1/endpoints/             # auth, features, users, tournaments, teams, matches, standings, simulations
│   ├── application/
│   │   └── use_cases/                # Use cases & orchestration (brackets, results, standings, simulation, export)
│   ├── domain/                       # Pure Python tournament engine (Yusif)
│   ├── infrastructure/
│   │   ├── database/                 # SQLAlchemy 2.0 Base, session & 8 ORM tables (incl. audit_logs)
│   │   ├── repositories/             # User, Tournament, Team, Match, Standing & AuditLog repositories
│   │   ├── cache/                    # Redis-backed SimulationCache with in-memory fallback & probability history
│   │   └── workers/                  # Monte Carlo simulation worker
│   └── frontend/                     # React 18 / Vite 5 Web UI + multi-stage Dockerfile (Kamran)
├── migrations/                       # Alembic schema migrations (0001 initial, 0002 audit_logs, 0003 token_version)
├── tests/
│   ├── test_core_api.py              # Core Auth, RBAC, CORS, Tournament & Team API tests
│   ├── test_matches_api.py           # Bracket generation & match query API tests
│   ├── test_results_and_standings_api.py  # Match results, optimistic locking, standings & bracket tests
│   ├── test_simulation_and_metrics_api.py # Monte Carlo API, cache, history & /metrics tests
│   ├── test_advanced_features_api.py # Form/What-If simulations, persistent audit log & CSV export tests
│   ├── test_engineering_hardening.py # /ready probe, X-Request-ID, X-Release-Channel & feature toggles
│   ├── unit/test_architecture.py     # Automated AST Clean Architecture & router fitness checks
│   ├── unit/test_performance_nfr.py  # NFR performance benchmarks (10k Monte Carlo & 16-team RR)
│   ├── unit/domain/                  # Pure domain unit & property-based tests (Yusif)
│   ├── integration/                  # API + DB integration tests (Tural)
│   └── regression/                   # Bracket & security/business-logic regression tests (Tural / Famil)
├── docs/
│   ├── BLUEPRINT.md                  # Full architecture & technical blueprint
│   ├── adr/                          # Architecture Decision Records (ADR-001 to ADR-010)
│   ├── refactoring.md                # BracketService Strategy + Factory refactoring metrics
│   ├── test-plan.md                  # QA test pyramid & Definition of Done
│   ├── reports/                      # Coverage & defect density reports
│   ├── assets/banner.png             # Repository header banner
│   └── uml/                          # 7 UML diagrams (Danil)
├── infra/                            # Docker, Nginx canary config, Prometheus & Grafana provisioning
├── scripts/                          # wait_for_db.py, run_simulation_worker.py & demo seed helper
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md      # Standard PR checklist
│   └── workflows/
│       ├── ci.yml                    # CI: ruff, pytest >=85% gate, frontend-build, compose, docker
│       └── cd.yml                    # CD: builds root Dockerfile & pushes image to GHCR on main
├── Dockerfile                        # All-in-one multi-stage Dockerfile (React SPA + FastAPI, Render/PW#5)
├── docker-compose.yml                # 9-service stack (db, redis, api, api-v2, worker, frontend, nginx, prometheus, grafana)
├── alembic.ini                       # Alembic migration configuration
├── CHANGELOG.md                      # Version release history
├── PROJECT_SPEC.md                   # Locked contracts & constants
├── TEAM_ROLES.md                     # Team ownership & 10-day roadmap
├── requirements.txt
└── requirements-dev.txt
```

---

## 🔌 API Overview

All application endpoints live under `/api/v1`. Interactive documentation is available at `/docs` (Swagger UI) and `/redoc`.

| Area | Endpoint | Access | Status |
|---|---|---|---|
| **Health & Metrics** | `GET /health`, `GET /ready`, `GET /metrics` | Public | Implemented |
| **Feature Toggles** | `GET /api/v1/features` | Public | Implemented |
| **Auth** | `POST /api/v1/auth/register`, `POST /login`, `GET /me` | Public / Auth | Implemented |
| **Users** | `GET /api/v1/users/me`, `PATCH /users/me`, `GET /admin/users` | Auth / Admin | Implemented |
| **Tournaments** | `POST /api/v1/tournaments`, `GET`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/cancel`, `DELETE /{id}` | Organizer / Public | Implemented |
| **Audit & Export** | `GET /api/v1/tournaments/{id}/audit-log`, `GET /tournaments/{id}/export?resource=standings\|matches` | Public / Visible | Implemented |
| **Teams** | `POST /api/v1/tournaments/{id}/teams`, `GET`, `GET /teams/{id}`, `PATCH /teams/{id}`, `DELETE /tournaments/{id}/teams/{team_id}` | Captain / Public | Implemented |
| **Brackets & Matches** | `POST /api/v1/tournaments/{id}/generate`, `GET /tournaments/{id}/matches`, `GET /matches/{id}`, `POST /matches/{id}/start` | Organizer / Public | Implemented |
| **Results & Standings** | `POST/PATCH /api/v1/matches/{id}/result`, `GET /tournaments/{id}/standings`, `GET /tournaments/{id}/bracket` | Organizer / Public | Implemented |
| **Simulation & What-If** | `POST/GET /api/v1/tournaments/{id}/simulation`, `POST /tournaments/{id}/simulation/what-if` | Auth / Public | Implemented |

---

## 🧩 Design Patterns in the Code

Every design pattern in TourneyHub lives inside clear, isolated modules and solves a concrete engineering problem:

| Pattern / Construct | Exact Classes & File Locations | Why It Fits TourneyHub |
|---|---|---|
| **Strategy** | `BracketStrategy`, `RoundRobinStrategy`, `SingleEliminationStrategy`, `DoubleEliminationStrategy` in [app/domain/strategies/](./app/domain/strategies/); `TieBreakerStrategy`, `GoalDifferenceTieBreaker`, `HeadToHeadTieBreaker` | Decouples bracket-generation algorithms and tie-breaker sorting from orchestration so new tournament formats can be added without modifying callers (Open/Closed Principle). |
| **Factory** | `BracketFactory.get_strategy()` in [bracket_factory.py](./app/domain/services/bracket_factory.py) | Replaces hardcoded `if/elif` branching inside `BracketService` (documented in [docs/refactoring.md](./docs/refactoring.md), cutting cyclomatic complexity from `5` to `2`). |
| **Command** | `ReportResultCommand` (`execute()` & `undo()`) in [report_result.py](./app/domain/commands/report_result.py) | Encapsulates match score mutations, walkover/draw rules, and reversible `undo()` state with audit logs so organizers can safely correct mistakes and cascade-reset downstream rounds. |
| **Observer** | `TournamentService`, `BracketProgressionObserver`, `StandingsUpdateObserver` in [tournament_service.py](./app/domain/services/tournament_service.py) | Automatically routes elimination winners/losers to downstream slots and triggers standings updates upon match completion without coupling result entry to bracket math. |
| **Decorator** | `CachedStandingsService` in [standings_service.py](./app/domain/services/standings_service.py) | Adds deterministic standings caching and invalidation transparently around `StandingsService.calculate()` without altering ranking rules. |
| **Repository** | `UserRepository`, `TournamentRepository`, `TeamRepository`, `MatchRepository`, `StandingRepository`, `AuditLogRepository` in [app/infrastructure/repositories/](./app/infrastructure/repositories/) | Separates SQLAlchemy 2.0 persistence queries from pure-Python domain logic and FastAPI routers. |
| **Functional Monads** | `Either`, `Maybe`, `Writer`, `ListMonad` in [app/domain/monads/](./app/domain/monads/) | Composes participant/simulation validation (`Either`), optional winners/next matches (`Maybe`), deterministic audit trails (`Writer`), and Round Robin pairings (`ListMonad`). |

---

## 🚀 Quick Start

### Option A — Single Docker Container (PW#5 / Standalone App + UI)

Build and run the exact production multi-stage image (compiles the React 18 SPA, runs Alembic migrations on SQLite, seeds 4 demo tournaments, and serves UI + API on port `8000`):

```bash
docker build -t tourneyhub .
docker run --rm -p 8000:8000 tourneyhub
```

- **Web App & UI:** `http://localhost:8000`
- **Health Check & Swagger Docs:** `http://localhost:8000/health` / `http://localhost:8000/docs`

---

### Option B — Full 9-Service Docker Compose Stack

Run PostgreSQL 16, Redis 7, FastAPI (`api` + canary `api-v2`), active simulation `worker`, React SPA `frontend`, Nginx gateway, Prometheus, and Grafana in one command:

```bash
docker compose up --build -d
docker compose exec -T api python scripts/seed_demo_data.py
```

- **Web App (Nginx + React SPA + API):** `http://localhost:8080`
- **Direct API & Swagger UI:** `http://localhost:8000/docs`
- **Prometheus & Grafana:** `http://localhost:9090` / `http://localhost:3001`

---

### Option C — Local Development Without Docker

### Prerequisites
- Python **3.12+** & Node.js **20+**
- Git

### 1. Clone & Create Virtual Environment

```bash
git clone https://github.com/FamilFG/TourneyHub.git
cd TourneyHub
python -m venv .venv
```

### 2. Activate & Install Dependencies

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

**macOS / Linux:**
```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

*(By default you can use PostgreSQL in `.env` or set `$env:DATABASE_URL="sqlite:///./tourneyhub.db"` locally — see [app/core/config.py](./app/core/config.py).)*

### 3. Apply Database Migrations, Seed & Run Backend + Frontend

```bash
python -m alembic upgrade head
python scripts/seed_demo_data.py
python -m uvicorn app.main:app --reload
```

In a second terminal, launch the React dev server:
```bash
npm --prefix app/frontend install
npm --prefix app/frontend run dev
```

- **Frontend Dev Server:** `http://127.0.0.1:5173`
- **API Health & Swagger UI:** `http://127.0.0.1:8000/health` / `http://127.0.0.1:8000/docs`

### 4. Run Tests & Linter

```bash
python -m pytest --cov=app --cov-fail-under=85 -q
python -m ruff check app tests migrations scripts
```

---

## 🛠 Engineering Practices & Technical Highlights

| Area | Implementation in TourneyHub |
|---|---|
| **Specifications & Planning** | [PROJECT_SPEC.md](./PROJECT_SPEC.md), [TEAM_ROLES.md](./TEAM_ROLES.md), and [docs/BLUEPRINT.md](./docs/BLUEPRINT.md) |
| **OOP & Design Patterns** | Strategy, Factory, Observer, Command (`ReportResult` + undo), Decorator (`CachedStandingsService`), Repository, SRP & OCP |
| **Functional Error Handling** | Monads in `app/domain/monads/`: `Either`, `Maybe`, `Writer`, `ListMonad` |
| **Testing & Quality** | `165` passing tests (**92.5% coverage**): unit, **property-based**, AST architecture fitness, NFR benchmarks, integration & security regression suites + defect density reports |
| **Architecture & ADRs** | Clean Architecture enforced via `tests/unit/test_architecture.py` and documented across 10 ADRs in `docs/adr/` |
| **Version Control & CI/CD** | Protected `main`, feature branches, PR reviews, GitHub Actions CI (`ci.yml`) + CD to GHCR (`cd.yml`), and Render production deployment |
| **Refactoring** | Documented `BracketService` refactoring (`18c71aa` → `BracketStrategy` + `BracketFactory`) with code smells & maintainability metrics |
| **Deployment & Ops** | Root standalone `Dockerfile`, 9-service `docker-compose.yml`, `/health` & `/ready` probes, Nginx rate limiting & canary routing, Prometheus + Grafana, and UptimeRobot monitoring |

---

## 👥 Team & Contributions

| Member | Role | Owned Areas & Concrete Contributions |
|---|---|---|
| **Famil** | Tech Lead, Backend API, Database & Release Deploy | FastAPI app (`app/main.py`, SPA static serving), JWT Auth/revocation & RBAC (`app/core/`, `app/api/`), SQLAlchemy 2.0 models & Alembic migrations (`0001`–`0003`), use cases & optimistic locking (`app/application/`), security hardening, Render + UptimeRobot setup, PR reviews & `v1.0.0` releases |
| **Yusif** | Tournament Engine (Pure Python Domain) | Pure-Python domain layer (`app/domain/`): `RoundRobinStrategy`, `SingleEliminationStrategy`, `DoubleEliminationStrategy`, `StandingsService` + tie-breakers, `ReportResultCommand`, Observers, `CachedStandingsService`, Monads (`Either`, `Maybe`, `Writer`, `List`), Monte Carlo simulator, `docs/refactoring.md`, and `tests/unit/domain/` |
| **Kamran** | Frontend UI & Demo Seed Data | Complete React 18 / Vite 5 SPA (`app/frontend/`), Broadcast Carbon & Light themes, bracket tree & stacked DE visualization, standings, result entry/correction modal, Monte Carlo charts & What-If sandbox, Admin console, and idempotent `scripts/seed_demo_data.py` |
| **Tural** | DevOps, CI/CD & QA Testing | `docker-compose.yml` (9-service stack with Redis, worker & frontend), Nginx canary + rate-limit config, Prometheus & Grafana dashboards, `.github/workflows/ci.yml` & `cd.yml`, `tests/integration/`, `tests/regression/`, `docs/test-plan.md`, coverage & defect reports (`docs/reports/`) |
| **Danil** | Documentation, Pipeline Overview & Video Presentation | Final `README.md` presentation & documentation updates, commit-to-production pipeline overview, team video coordination & editing (`<= 15 min`), intro & wrap-up video narration, and final submission packaging |
