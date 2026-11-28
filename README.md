<p align="center">
  <img src="./docs/assets/banner.png" alt="TourneyHub Banner" width="100%" />
</p>

<h1 align="center">TourneyHub</h1>

<p align="center">
  <strong>Tournament Management Platform built with Python, FastAPI, PostgreSQL & Clean Architecture</strong>
</p>

<p align="center">
  <img src="https://github.com/FamilFG/Software-Engineering-Project/actions/workflows/ci.yml/badge.svg" alt="CI Status" />
  <img src="https://img.shields.io/badge/Coverage-94%25-brightgreen" alt="Coverage 94%" />
  <img src="https://img.shields.io/badge/Release-v0.2.0--beta-blue" alt="Release v0.2.0-beta" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy 2.0" />
  <img src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic v2" />
  <img src="https://img.shields.io/badge/pytest-tested-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="pytest" />
  <img src="https://img.shields.io/badge/Ruff-linted-D7FF64?style=for-the-badge&logo=ruff&logoColor=black" alt="Ruff" />
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
</p>

<p align="center">
  <a href="#-highlights--features">Features</a> •
  <a href="#-system-architecture">Architecture</a> •
  <a href="#-api-overview">API</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-team">Team</a> •
  <a href="./PROJECT_SPEC.md">Project Spec</a> •
  <a href="./TEAM_ROLES.md">Team Roles</a> •
  <a href="./docs/BLUEPRINT.md">Full Blueprint</a>
</p>

---

**TourneyHub** streamlines the entire lifecycle of sports and esports competitions: organizers create tournaments, team captains register rosters, the domain engine generates deterministic schedules or elimination brackets, match results automatically recalculate standings and bracket progression, and spectators follow everything on a public view.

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
- **Tournament Formats:** **Round Robin** (circle method with bye handling) and **Single Elimination** (power-of-two brackets and automatic byes).
- **Automated Standings & Brackets:** Deterministic rankings (`3` pts win, `1` pt draw in Round Robin, `0` loss) and live bracket progression.

### Advanced Features (Should-Have & Implemented Enhancements)
- **Monte Carlo & What-If Simulator:** Pure Python, seeded RNG simulator (default `10,000` iterations) with `equal` / `form`-weighted strength modes plus read-only **What-If scenario analysis** (`POST /simulation/what-if`).
- **Result Correction & Persistent Audit Trail:** Command/undo recalculation for downstream matches and standings backed by a persistent PostgreSQL `audit_logs` timeline (`GET /audit-log`).
- **CSV Export:** Downloadable tournament standings and match schedules (`GET /export?resource=standings|matches`).
- **Tie-Breakers & Double Elimination:** Goal difference and head-to-head tie-breaking strategies, plus optional Double Elimination format.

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

> **Dependency Rule:** `app/domain/` contains **pure Python only** — it never imports FastAPI, SQLAlchemy, or HTTP objects. This keeps bracket algorithms, standings math, and Monte Carlo simulations fast, deterministic, and independently unit-testable. Note: `Nginx`, `Simulation Worker`, and `Prometheus/Grafana` are implemented in `docker-compose.yml` & `infra/`, while the `React SPA` (`app/frontend/`) is currently in development.

---

## 📁 Project Structure

```text
Software-Engineering-Project/
├── app/
│   ├── main.py                       # FastAPI entrypoint (v0.4.0), headers, /health, /ready & /metrics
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
│   │   ├── cache/                    # Simulation cache with probability history
│   │   └── workers/                  # Monte Carlo simulation worker
│   └── frontend/                     # React Web UI (Kamran)
├── migrations/                       # Alembic schema migrations (0001 initial schema, 0002 audit_logs)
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
│   └── regression/                   # Bracket & edge-case regression tests (Tural)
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
│   └── workflows/ci.yml              # GitHub Actions CI (ruff, pytest >=85% gate, compose, docker build)
├── docker-compose.yml                # 7-service stack (db, api, api-v2, worker, nginx, prometheus, grafana)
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
| **Tournaments** | `POST /api/v1/tournaments`, `GET`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/cancel` | Organizer / Public | Implemented |
| **Audit & Export** | `GET /api/v1/tournaments/{id}/audit-log`, `GET /tournaments/{id}/export?resource=standings\|matches` | Public / Visible | Implemented |
| **Teams** | `POST /api/v1/tournaments/{id}/teams`, `GET`, `GET /teams/{id}`, `PATCH /teams/{id}` | Captain / Public | Implemented |
| **Brackets & Matches** | `POST /api/v1/tournaments/{id}/generate`, `GET /tournaments/{id}/matches`, `GET /matches/{id}` | Organizer / Public | Implemented |
| **Results & Standings** | `POST/PATCH /api/v1/matches/{id}/result`, `GET /tournaments/{id}/standings`, `GET /tournaments/{id}/bracket` | Organizer / Public | Implemented |
| **Simulation & What-If** | `POST/GET /api/v1/tournaments/{id}/simulation`, `POST /tournaments/{id}/simulation/what-if` | Auth / Public | Implemented |

---

## 🚀 Quick Start

### Prerequisites
- Python **3.12+**
- Git
- Docker & Docker Compose *(for PostgreSQL / full-stack deployment)*

### 1. Clone & Create Virtual Environment

```bash
git clone <YOUR_REPOSITORY_URL>
cd Software-Engineering-Project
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

Create a local `.env` file in the repository root with `DATABASE_URL`, `SECRET_KEY`, and `CORS_ORIGINS` (see [app/core/config.py](./app/core/config.py) for defaults).

### 3. Apply Database Migrations & Run the API Server

```bash
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```
- Health check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 4. Run Tests & Linter

```bash
python -m pytest -v
python -m ruff check app tests migrations
```

---

## 🛠 Engineering Practices & Technical Highlights

| Area | Implementation in TourneyHub |
|---|---|
| **Specifications & UML** | SRS, MoSCoW backlog, sprint plan, risk register, and 7 UML diagrams in `docs/uml/` |
| **OOP & Design Patterns** | Strategy, Factory, Observer, Command (`ReportResult` + undo), Decorator (cached standings), Singleton, SRP & OCP |
| **Functional Error Handling** | Monads in `app/domain/monads/`: `Either` (bracket & simulation validation), `Maybe` (optional winner/next match), `Writer` (audit trail), `List` (`bind` for Round Robin pairs) |
| **Testing & Quality** | `pytest` unit, **property-based**, AST architecture fitness, NFR benchmark, integration & edge-case regression suites + coverage & **defect density** |
| **Architecture & ADRs** | Clean Architecture enforced via `tests/unit/test_architecture.py` and documented across 10 ADRs in `docs/adr/` |
| **Version Control & CI** | Protected `main`, feature branches, PR reviews, release stages, runtime feature toggles, GitHub Actions CI (`ruff`, `--cov-fail-under=85`, `docker build`) |
| **Refactoring** | Documented `BracketService` refactoring (`18c71aa` → `BracketStrategy` + `BracketFactory`) with code smells & maintainability metrics |
| **Deployment & Ops** | Docker Compose (`api`, `api-v2`, `db`, `nginx`, `prometheus`, `grafana`, `worker`), `/ready` DB probe, `X-Request-ID`/`X-Release-Channel` headers, canary routing with rollback |

---

## 👥 Team

| Member | Role | Owned Areas |
|---|---|---|
| **Famil** | Tech Lead, Backend API & Database | `app/main.py`, `app/core/`, `app/api/`, `app/application/`, `app/infrastructure/`, `app/schemas/`, `migrations/` |
| **Yusif** | Tournament Engine (Pure Python Domain) | `app/domain/`, `tests/unit/domain/`, `docs/refactoring.md` |
| **Kamran** | Frontend UI & Demo Seed Data | `app/frontend/`, `scripts/seed_demo_data.py` |
| **Danil** | Documentation, UML & Presentation | `docs/*.md`, `docs/uml/` (7 UML diagrams), final demo slides |
| **Tural** | DevOps, CI/CD & QA Testing | `docker-compose.yml`, `infra/`, `.github/workflows/ci.yml`, `tests/integration/`, `tests/regression/`, `docs/reports/` |
