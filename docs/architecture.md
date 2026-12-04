# TourneyHub — Architecture Guide

**TourneyHub** is a full-stack tournament management and Monte Carlo analytics platform built with **Python 3.12, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, and React 18**. All business logic is isolated in a pure-Python domain engine following Clean Architecture, with outer layers depending strictly inward.

> **Related Docs:** [BLUEPRINT.md](./BLUEPRINT.md) · [PROJECT_SPEC.md](../PROJECT_SPEC.md) · [ADR Index](./adr/README.md) · [Refactoring Notes](./refactoring.md)

---

## 1. Five-Layer Clean Architecture

```mermaid
flowchart LR
    FE["app/frontend/ (React 18 + Vite 5 SPA)"] -->|"HTTP / JSON"| API["app/api/ (FastAPI v1, JWT/RBAC, app/schemas/)"]
    API --> APP["app/application/ (Use Cases, Transactions, Optimistic Locking)"]
    APP --> DOM["app/domain/ (Pure Python Stdlib Engine)"]
    APP --> INFRA["app/infrastructure/ (SQLAlchemy 2.0, PostgreSQL, Redis, Worker)"]
```

| Layer | Path | Core Responsibilities & Key Constructs |
|---|---|---|
| **Presentation** | `app/frontend/` | React 18 / Vite 5 SPA (brackets, standings, What-If sandbox, admin console). Contains zero tournament math; renders backend responses. |
| **API & Contracts** | `app/api/`, `app/schemas/` | Versioned `/api/v1` FastAPI routers, Bearer JWT & RBAC dependencies (`app/api/deps.py`), Pydantic v2 DTOs, `/health`, `/ready`, `/metrics`. |
| **Application** | `app/application/use_cases/` | Orchestrates DB transactions, ownership checks, optimistic locking, entity↔ORM sync (`_match_sync.py`), cache invalidation, and `audit_logs`. |
| **Domain** | `app/domain/` | Pure Python stdlib tournament engine: `BracketStrategy` + `BracketFactory` (`round_robin`, `single_elimination`, `double_elimination`), `ReportResultCommand` (`execute`/`undo`), `BracketProgressionObserver`, `CachedStandingsService`, Monads (`Either`, `Maybe`, `Writer`, `ListMonad`), seeded Monte Carlo simulator. |
| **Infrastructure** | `app/infrastructure/` | SQLAlchemy 2.0 ORM models & repositories, Alembic migrations, Redis `SimulationCache` (in-memory fallback), and async simulation worker. |

**Dependency Rule & CI Fitness Checks:** Dependencies point strictly inward. Automated AST tests in [test_architecture.py](../tests/unit/test_architecture.py) run in CI to fail any commit where `app/domain/` imports frameworks (`fastapi`, `sqlalchemy`, `pydantic`) or outer `app.*` packages, `app/schemas/` imports outer layers, `app/application/` imports endpoint routers, or an `app/api/v1/endpoints/*.py` module is unregistered in `router.py`.

---

## 2. Authentication & RBAC Matrix

Authentication uses stateless HS256 Bearer JWTs (`pyjwt`, `bcrypt` hashing) with server-side revocation via `users.token_version` (`app/api/deps.py`). Role guards (`CaptainOrAdminUser`, `OrganizerOrAdminUser`, `AdminUser`) and resource-level policies (`app/core/permissions.py`) enforce access on the backend:

| Capability | Spectator *(Unauth)* | Captain | Organizer | Admin |
|---|---|---|---|---|
| Browse public tournaments, brackets, standings, CSV export & What-If (`<= 10,000` iters unauth) | Yes | Yes | Yes | Yes |
| View `draft` tournaments (`can_view_tournament`) | No (`403`) | No (`403`) | Own only | All |
| Register & manage teams (`POST/PATCH/DELETE` teams) | No (`401`) | Own teams | No (`403`) | All |
| Create/manage tournaments, generate brackets, enter & correct results | No (`401`) | No (`403`) | Own tournaments | All |
| Run persisted Monte Carlo simulation (`POST /simulation`) | No (`401`) | Yes | Yes | Yes |
| Platform moderation (`GET /api/v1/admin/users`, cross-tenant overrides) | No (`401`) | No (`403`) | No (`403`) | Yes |

> Public sign-up (`POST /api/v1/auth/register`) only permits `"organizer"` or `"captain"` roles; `"admin"` cannot be self-assigned.

---

## 3. Data Model (8 PostgreSQL Tables) & Optimistic Locking

Schema managed by SQLAlchemy 2.0 ([models/](../app/infrastructure/database/models/__init__.py)) and 3 Alembic migrations (`20261123_0001` initial schema → `20261128_0002` `audit_logs` → `20261201_0003` `users.token_version`):

| Table | Purpose & Key Columns | Key Constraints / FKs |
|---|---|---|
| `users` | Accounts (`id`, `email`, `password_hash`, `role`, `token_version`, `created_at`) | `UNIQUE(email)` |
| `tournaments` | Events (`id`, `name`, `description`, `format`, `status`, `organizer_id`, `created_at`) | `organizer_id -> users.id` (`RESTRICT`) |
| `teams` | Teams (`id`, `name`, `captain_id`, `created_at`) | `captain_id -> users.id` (`RESTRICT`) |
| `tournament_teams` | Registration link (`tournament_id`, `team_id`, `registered_at`) | Composite PK (`CASCADE` both FKs) |
| `rounds` | Ordered stages (`id`, `tournament_id`, `round_number`, `name`) | `UNIQUE(tournament_id, round_number)` |
| `matches` | Fixtures & scores (`id`, `tournament_id`, `round_id`, `home_team_id`, `away_team_id`, `home_score`, `away_score`, `status`, `winner_id`, **`version`**) | `CASCADE` tournament/round; `SET NULL` team/winner FKs |
| `standings` | Computed table (`played`, `wins`, `draws`, `losses`, `goals_for`, `goals_against`, `goal_difference`, `points`, `position`) | `UNIQUE(tournament_id, team_id)` |
| `audit_logs` | Persistent timeline (`id`, `tournament_id`, `match_id`, `actor_id`, `actor_email`, `action`, `message`, `created_at`) | `CASCADE` tournament; `SET NULL` match/actor |

**Optimistic Locking (`matches.version` → `409 Conflict`):** Every match row starts at `version = 1`. Both `POST /api/v1/matches/{id}/result` and `PATCH /api/v1/matches/{id}/result` accept the caller's expected `version` and reject stale concurrent updates with HTTP `409 Conflict`. On commit, `version` increments atomically in the same DB transaction as downstream bracket progression or cascade reset (`CorrectMatchResultUseCase`), `standings` sync, and `audit_logs` insertion.

---

## 4. Architecture Decision Records (ADRs)

| ADR | Decision | Focus |
|---|---|---|
| [ADR-001](./adr/001-clean-architecture-and-pure-python-domain.md) | Clean Architecture & Pure Python Domain Engine | Layer boundaries & AST fitness tests |
| [ADR-002](./adr/002-fastapi-sqlalchemy2-postgresql-alembic-stack.md) | FastAPI, SQLAlchemy 2.0, PostgreSQL 16 & Alembic | Backend stack & migrations |
| [ADR-003](./adr/003-jwt-stateless-auth-and-rbac-visibility.md) | Stateless JWT Auth, RBAC & Draft Visibility | Security & access control |
| [ADR-004](./adr/004-strategy-factory-observer-command-decorator-patterns.md) | Strategy, Factory, Observer, Command & Decorator | Domain patterns & refactoring |
| [ADR-005](./adr/005-functional-monads-for-domain-validation-and-audit.md) | Functional Monads (`Either`, `Maybe`, `Writer`, `ListMonad`) | Composable validation & audit |
| [ADR-006](./adr/006-optimistic-locking-and-transactional-audit-logs.md) | Optimistic Locking & Transactional Audit Logs | Concurrency & traceability |
| [ADR-007](./adr/007-seeded-monte-carlo-simulation-and-what-if-isolation.md) | Seeded Monte Carlo Simulator & What-If Isolation | Probabilistic engine & safety |
| [ADR-008](./adr/008-canary-deployment-feature-toggles-and-observability.md) | Canary Routing, Feature Toggles, Probes & Observability | Rollout & monitoring |
| [ADR-009](./adr/009-decoupled-react-spa-and-csv-export.md) | Decoupled React SPA & API-Driven CSV Export | Thin UI & formula-safe export |
| [ADR-010](./adr/010-defer-local-ml-semantic-search-for-mvp.md) | Defer Local ML Semantic Search (LaBSE) from MVP | Scope & memory budget |

---

## 5. CI/CD & Production Delivery Pipeline

```mermaid
flowchart LR
    PR["1. Feature Branch + PR"] --> CI["2. GitHub Actions CI (ci.yml)"]
    CI -->|"Checks Green"| MERGE["3. Merge to main"]
    MERGE --> CD["4. GitHub Actions CD (cd.yml) -> GHCR"]
    MERGE --> RENDER["5. Render Auto-Deploy (Dockerfile + Alembic + Seed)"]
    RENDER --> MON["6. Live App + UptimeRobot (/health)"]
```

- **PR / CI ([ci.yml](../.github/workflows/ci.yml)):** Runs `ruff check`, `pytest --cov=app --cov-fail-under=85`, React `npm run build`, `docker compose config -q`, and both Docker image builds on every PR to `main`.
- **Merge / CD ([cd.yml](../.github/workflows/cd.yml)):** On merge to `main`, builds the multi-stage [Dockerfile](../Dockerfile) (React SPA + FastAPI) and pushes `latest` and `sha-<commit>` tags to `ghcr.io/familfg/tourneyhub`.
- **Render Auto-Deploy:** Watches `main`, runs the standalone container with Alembic migrations + idempotent demo seeding, and serves `https://tourneyhub-db5s.onrender.com` (`/health`, `/ready`, `/docs`).
- **Monitoring & Rollback:** UptimeRobot polls `GET / HEAD /health` every 5 minutes; Render logs and 1-click Rollback handle recovery.
- **Local Full Stack ([docker-compose.yml](../docker-compose.yml)):** Runs 9 services (`db`, `redis`, `api`, canary `api-v2`, `worker`, `frontend`, `nginx`, `prometheus`, `grafana`).
