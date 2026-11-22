<p align="center">
  <img src="./docs/assets/banner.png" alt="TourneyHub Banner" width="100%" />
</p>

<h1 align="center">TourneyHub</h1>

<p align="center">
  <strong>Tournament Management Platform built with Python, FastAPI, PostgreSQL & Clean Architecture</strong>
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
> - [YUSIF_TASKS.md](./YUSIF_TASKS.md) — Step-by-step pure Python domain engine guide
> - [docs/BLUEPRINT.md](./docs/BLUEPRINT.md) — Complete original architectural blueprint & course mapping

---

## ✨ Highlights & Features

### Core Capabilities (Must-Have)
- **Authentication & RBAC:** JWT authentication with `bcrypt` password hashing and backend-enforced role/ownership policies.
- **Tournament Lifecycle Management:** Controlled state machine (`draft` → `registration` → `seeded` → `in_progress` → `finished` / `cancelled`).
- **Team Registration:** Duplicate team prevention per tournament and captain-scoped management.
- **Tournament Formats:** **Round Robin** (circle method with bye handling) and **Single Elimination** (power-of-two brackets and automatic byes).
- **Automated Standings & Brackets:** Deterministic rankings (`3` pts win, `1` pt draw in Round Robin, `0` loss) and live bracket progression.

### Advanced Features (Should-Have)
- **Monte Carlo Probability Simulator:** Pure Python, seeded RNG simulator (default `10,000` iterations) estimating each team's advancement and championship odds.
- **Result Correction & Audit Trail:** Command/undo recalculation for downstream matches and standings.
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

TourneyHub follows a **layered Clean Architecture** where all dependencies point inward.

```mermaid
flowchart TD
    UI["Browser / Web UI"] -->|HTTP / JSON| API["FastAPI Router Layer (Auth / RBAC / Pydantic)"]
    API --> APP["Application Layer (Use Cases & Transactions)"]
    APP --> DOM["Pure Python Domain Layer (Strategies / Commands / Monads / Simulation)"]
    APP --> REPO["Infrastructure Layer (SQLAlchemy Repositories)"]
    REPO --> DB["PostgreSQL 16 Database"]
```

> **Dependency Rule:** `app/domain/` contains **pure Python only** — it never imports FastAPI, SQLAlchemy, or HTTP objects. This keeps bracket algorithms, standings math, and Monte Carlo simulations fast, deterministic, and independently unit-testable.

---

## 📁 Project Structure

```text
Software-Engineering-Project/
├── app/
│   ├── main.py                       # FastAPI entrypoint & /health probe
│   ├── core/                         # Config, JWT security, RBAC & transition policies
│   ├── schemas/                      # Pydantic v2 request/response contracts
│   ├── api/
│   │   ├── deps.py                   # Auth, role & visibility dependencies
│   │   └── v1/endpoints/             # auth, users, tournaments, teams (+ matches/standings/simulations)
│   ├── application/                  # Use cases & orchestration (API <-> Domain <-> DB)
│   ├── domain/                       # Pure Python tournament engine (Yusif)
│   ├── infrastructure/
│   │   ├── database/                 # SQLAlchemy 2.0 Base, session & 7 ORM tables
│   │   └── repositories/             # User, Tournament, Team (+ Match) repositories
│   └── frontend/                     # Web UI (Kamran)
├── tests/
│   ├── test_core_api.py              # Core Auth, RBAC, Tournament & Team API tests
│   ├── unit/domain/                  # Pure domain unit tests (Yusif)
│   ├── integration/                  # API + DB integration tests (Tural)
│   └── regression/                   # Bracket & edge-case regression tests (Tural)
├── docs/
│   ├── BLUEPRINT.md                  # Full course & architecture blueprint
│   ├── assets/banner.png             # Repository header banner
│   └── uml/                          # 7 UML diagrams (Danil)
├── PROJECT_SPEC.md                   # Locked contracts & constants
├── TEAM_ROLES.md                     # Team ownership & 10-day roadmap
├── YUSIF_TASKS.md                    # Domain engine step-by-step guide
├── requirements.txt
└── requirements-dev.txt
```

---

## 🔌 API Overview

All application endpoints live under `/api/v1`. Interactive documentation is available at `/docs` (Swagger UI) and `/redoc`.

| Area | Endpoint | Access | Status |
|---|---|---|---|
| **Health** | `GET /health` | Public | Implemented |
| **Auth** | `POST /api/v1/auth/register`, `POST /login`, `GET /me` | Public / Auth | Implemented |
| **Users** | `GET /api/v1/users/me`, `PATCH /users/me`, `GET /admin/users` | Auth / Admin | Implemented |
| **Tournaments** | `POST /api/v1/tournaments`, `GET`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/cancel` | Organizer / Public | Implemented |
| **Teams** | `POST /api/v1/tournaments/{id}/teams`, `GET`, `GET /teams/{id}`, `PATCH /teams/{id}` | Captain / Public | Implemented |
| **Brackets & Results** | `POST /tournaments/{id}/generate`, `POST/PATCH /matches/{id}/result`, `GET /standings`, `GET /bracket` | Organizer / Public | Planned |
| **Simulation** | `POST /api/v1/tournaments/{id}/simulation`, `GET /simulation` | Auth / Public | Planned (Should-have) |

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
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

### 3. Run the API Server

```bash
python -m uvicorn app.main:app --reload
```
- Health check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 4. Run Tests & Linter

```bash
python -m pytest -v
python -m ruff check app tests
```

---

## 🎓 Software Engineering Course Mapping (LC01–LC12)

| Topic | Implementation in TourneyHub |
|---|---|
| **LC01–LC06** | SRS, MoSCoW backlog, sprint plan, risk register, and 7 UML diagrams in `docs/uml/` |
| **LC07 (OOP & Patterns)** | Strategy, Factory, Observer, Command (`ReportResult` + undo), Decorator (cached standings), Singleton, SRP & OCP |
| **LC08 (Functional / Monads)** | `Either` (bracket & simulation validation), `Maybe` (optional winner/next match), `Writer` (audit trail), `List` (`bind` for Round Robin pairs) |
| **LC09 (Testing)** | `pytest` unit, **property-based**, integration, and edge-case regression suites + coverage, defect reports & **defect density** |
| **LC10 (VCS & CI)** | Feature branches, Pull Request reviews, release stages (`alpha`, `beta`, `RC`, `1.0`), pinned dependencies, GitHub Actions CI (`pytest` + `ruff`) |
| **LC11 (Refactoring)** | Documented `BracketService` refactoring (`18c71aa` → `BracketStrategy` + `BracketFactory`) with code smells & maintainability metrics |
| **LC12 (Deployment & Ops)** | Docker Compose (`api`, `db`, `nginx`, `prometheus`, `grafana`, simulation `worker`), `local`/`staging`/`production` envs, blue-green/canary release with rollback |

---

## 👥 Team

| Member | Role | Owned Areas |
|---|---|---|
| **Famil** | Tech Lead, Backend API & Database | `app/main.py`, `app/core/`, `app/api/`, `app/application/`, `app/infrastructure/`, `app/schemas/`, `migrations/` |
| **Yusif** | Tournament Engine (Pure Python Domain) | `app/domain/`, `tests/unit/domain/`, `docs/refactoring.md` |
| **Kamran** | Frontend UI & Demo Seed Data | `app/frontend/`, `scripts/seed_demo_data.py` |
| **Danil** | Documentation, UML & Presentation | `docs/*.md`, `docs/uml/` (7 UML diagrams), final demo slides |
| **Tural** | DevOps, CI/CD & QA Testing | `docker-compose.yml`, `infra/`, `.github/workflows/ci.yml`, `tests/integration/`, `tests/regression/`, `docs/reports/` |
