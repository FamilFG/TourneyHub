# TourneyHub — Project Specification & Team Handoff Guide

This document is the **single source of truth** for the entire TourneyHub codebase. It locks down all open design decisions from [README.md](./README.md) so every teammate (whether coding manually or using an AI assistant) writes code that fits together cleanly with zero interface mismatches.

---

## 1. Project Idea & Core Flow

**TourneyHub** is a tournament management web platform built with **Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, and PostgreSQL**.

### What the MVP (Must-Have) Must Do End-to-End
1. **Users register & log in** (`Organizer`, `Team Captain`, or `Admin`; unauthenticated visitors act as `Spectator`).
2. **Organizer creates a tournament** (choosing a format: `round_robin` or `single_elimination`; `double_elimination` is Should-have).
3. **Organizer opens registration & Team Captains register teams** into the tournament (no duplicate team in the same tournament).
4. **Organizer triggers schedule/bracket generation** -> backend validates participant count, calls the domain `BracketService`, and saves `Round` and `Match` records.
5. **Organizer enters (and optionally corrects) match results** -> backend validates scores & permissions, completes the match, updates downstream bracket slots (in elimination) and recalculates `Standings`.
6. **Anyone (including Spectators without login) views** the public tournament page, schedule/bracket, and standings table.

### Should-Have Differentiator & Implemented Enhancements
- **Monte Carlo Probability & What-If Simulator:** runs `N` simulations (default `10,000`) of remaining matches using pure Python domain strategies and a seeded RNG (`strength_mode`: `"equal"` or form-weighted `"form"`), plus read-only **What-If scenarios** (`POST /api/v1/tournaments/{id}/simulation/what-if`) comparing baseline vs hypothetical match scores without mutating DB state.
- **Double Elimination** format, **Tie-breakers** (`goal_difference`, `head_to_head`), and **Result Correction** with persistent PostgreSQL **`audit_logs`** history (`GET /api/v1/tournaments/{id}/audit-log`, Alembic migration `20261128_0002`).
- **CSV Export:** downloadable standings and match schedules via `GET /api/v1/tournaments/{id}/export?resource=standings|matches`.

---

## 2. Locked-In Technical Decisions & Constants

All layers (Domain, Database Models, Pydantic Schemas, API, Frontend, Tests) **must use these exact string values and rules**.

### Tech Stack
- **Language:** Python 3.12
- **Web Framework:** FastAPI + Uvicorn
- **ORM / Migrations / DB:** SQLAlchemy 2.0 + Alembic + PostgreSQL (`psycopg` v3)
- **Validation:** Pydantic v2 + `pydantic-settings`
- **Auth:** JWT (`pyjwt`) + password hashing (`bcrypt`)
- **Testing & Linting:** `pytest`, `pytest-cov`, `httpx`, `ruff`

> **Windows tip:** Run Python tools via `.\.venv\Scripts\python.exe -m <module>` (e.g. `python -m pytest`, `python -m uvicorn app.main:app --reload`, `python -m ruff check app`).

### Exact Enum String Values

| Enum | Exact String Values | Notes |
|---|---|---|
| `UserRole` | `"organizer"`, `"captain"`, `"admin"` | Public `Spectator` is an unauthenticated visitor (not stored as a DB role). Public registration only permits `"organizer"` or `"captain"`. |
| `TournamentFormat` | `"round_robin"`, `"single_elimination"`, `"double_elimination"` | `round_robin` and `single_elimination` are Must-have; `double_elimination` is Should-have. |
| `TournamentStatus` | `"draft"`, `"registration"`, `"seeded"`, `"in_progress"`, `"finished"`, `"cancelled"` | Allowed transitions: `draft -> registration -> seeded -> in_progress -> finished`; any non-finished state -> `cancelled`. |
| `MatchStatus` | `"scheduled"`, `"live"`, `"completed"`, `"walkover"` | Allowed transitions: `scheduled -> live -> completed`, or `scheduled -> walkover`. |
| `StrengthMode` | `"equal"`, `"form"` | Simulation weighting mode (`POST /simulation` & `POST /simulation/what-if`). |

### Scoring & Tie-Breaker Rules (Locked)
- **Points (Round Robin):**
  - Win = `3` points
  - Draw = `1` point (draws are permitted **only** in `round_robin`)
  - Loss = `0` points
- **Elimination Formats (`single_elimination`, `double_elimination`):**
  - Draws are **not permitted** (`home_score != away_score`, unless resolved as `walkover` with an explicit `winner_id`).
  - A completed match always sets `winner_id`.
- **Walkover (`status = "walkover"`):**
  - Can be awarded when one participant forfeits; `winner_id` must be one of the two teams in the match.
- **Standings Sort / Tie-Breaker Order (Deterministic):**
  1. `points` (descending)
  2. `goal_difference` = `goals_for - goals_against` (descending)
  3. `head_to_head` (points/goal difference in matches between the tied teams)
  4. `goals_for` (descending)
  5. `team_name` (ascending, alphabetical fallback so ordering is always 100% deterministic)

### Data & Concurrency Rules
- A tournament needs at least **2 teams** before bracket generation.
- A team cannot be registered twice in the same tournament (enforced in DB via `(tournament_id, team_id)` primary key in `tournament_teams`).
- A team must never appear twice in the same round.
- `MatchModel.version` (starting at `1`, incremented on every update) enforces optimistic locking: `POST /matches/{id}/result` and `PATCH /matches/{id}/result` MUST verify the expected `version` and return `409 Conflict` on mismatch.

---

## 3. Complete Handoff Guide for Yusif (`app/domain/` + `tests/unit/domain/`)

Yusif owns the **pure Python tournament engine**.

### Strict Architectural Rule (Clean Architecture)
Files inside `app/domain/` **MUST NEVER import** `fastapi`, `sqlalchemy`, `pydantic`, or HTTP/database objects. Use only the Python standard library (`dataclasses`, `enum`, `abc`, `random`, `typing`, `datetime`).

This makes your code completely independent of the database and API — you can write and test 100% of your engine immediately using `pytest`.

### Shared Schemas to Align With
Before coding, check Famil's Pydantic schemas in [app/schemas/](./app/schemas/) and ORM models in [app/infrastructure/database/models/](./app/infrastructure/database/models/) so your domain dataclasses and enums match their field names and string values.

### Exact Domain Structure & Interfaces to Build

#### 1. `app/domain/enums/`
Create `StrEnum` classes matching Section 2 above:
- `roles.py` -> `UserRole(StrEnum)` (`ORGANIZER = "organizer"`, `CAPTAIN = "captain"`, `ADMIN = "admin"`)
- `tournament_format.py` -> `TournamentFormat(StrEnum)` (`ROUND_ROBIN = "round_robin"`, `SINGLE_ELIMINATION = "single_elimination"`, `DOUBLE_ELIMINATION = "double_elimination"`)
- `tournament_status.py` -> `TournamentStatus(StrEnum)` (`DRAFT`, `REGISTRATION`, `SEEDED`, `IN_PROGRESS`, `FINISHED`, `CANCELLED`)
- `match_status.py` -> `MatchStatus(StrEnum)` (`SCHEDULED`, `LIVE`, `COMPLETED`, `WALKOVER`)

#### 2. `app/domain/entities/`
Pure `@dataclass` models representing domain objects (without ORM dependencies):
- `team.py`: `TeamEntity(id: int, name: str, captain_id: int | None = None)`
- `match.py`: `MatchEntity(id: int | None, round_number: int, home_team_id: int | None, away_team_id: int | None, home_score: int | None = None, away_score: int | None = None, status: MatchStatus = MatchStatus.SCHEDULED, winner_id: int | None = None, next_match_index: int | None = None, is_bye: bool = False)`
- `round.py`: `RoundEntity(round_number: int, name: str, matches: list[MatchEntity])`
- `standing.py`: `StandingEntity(team_id: int, team_name: str, played: int = 0, wins: int = 0, draws: int = 0, losses: int = 0, goals_for: int = 0, goals_against: int = 0, goal_difference: int = 0, points: int = 0, position: int = 0)`
- `tournament.py`: `TournamentEntity(id: int | None, name: str, format: TournamentFormat, status: TournamentStatus, organizer_id: int)`
- `user.py`: `UserEntity(id: int | None, email: str, role: UserRole)`

#### 3. `app/domain/exceptions.py`
Domain-specific exceptions (Famil's API layer catches these and maps them to HTTP 400/409/422):
- `DomainError(Exception)` (base class)
- `ValidationError(DomainError)` (e.g. `< 2` teams, duplicate team IDs, negative score)
- `InvalidStateTransitionError(DomainError)`
- `DrawNotAllowedError(DomainError)` (draw submitted for elimination match)
- `MatchAlreadyCompletedError(DomainError)`

#### 4. `app/domain/strategies/` (Strategy Pattern & Refactoring)
- `bracket_strategy.py`:
  ```python
  class BracketStrategy(ABC):
      @abstractmethod
      def generate(self, teams: list[TeamEntity]) -> list[RoundEntity]:
          """Generate ordered rounds and matches for the given teams."""
  ```
- `round_robin.py` -> `RoundRobinStrategy(BracketStrategy)`:
  - Uses circle method (Berger tables).
  - For `n` teams, generates `n * (n - 1) // 2` real matches (excluding byes).
  - If `n` is odd, insert a bye placeholder so each round skips one team cleanly and no team plays twice in the same round.
- `single_elimination.py` -> `SingleEliminationStrategy(BracketStrategy)`:
  - Pads to next power of two with byes if `n` is not a power of two.
  - Generates all rounds (`Round of 16`, `Quarterfinals`, `Semifinals`, `Final` or `Round 1..K`).
  - Total real matches = `n - 1`. Bye matches advance the single real team automatically.
- `double_elimination.py` -> `DoubleEliminationStrategy(BracketStrategy)` *(Should-have, implement after Must-have is green)*.
- `tie_breaker_strategy.py`, `goal_difference.py`, `head_to_head.py`:
  - `TieBreakerStrategy` interface + `GoalDifferenceTieBreaker` + `HeadToHeadTieBreaker`.

#### 5. `app/domain/services/` (Factory, Observer, Decorator)
- **BracketService Refactoring:**
  1. Initial `BracketService` (`app/domain/services/bracket_service.py`) using `if format == ... / elif format == ...` directly inside `BracketService` is already saved at baseline commit `18c71aa`.
  2. In a follow-up PR, refactor `BracketService` to delegate to `BracketFactory.get_strategy(tournament_format)` + `BracketStrategy` subclasses (`RoundRobinStrategy`, `SingleEliminationStrategy`).
  3. Document identified code smells and before/after maintainability metrics (e.g., cyclomatic complexity, MTTR) in `docs/refactoring.md` with passing tests before and after.
- `standings_service.py` -> `StandingsService`:
  - `calculate(self, teams: list[TeamEntity], matches: list[MatchEntity], tie_breakers: list[TieBreakerStrategy] | None = None) -> list[StandingEntity]`
  - Must be deterministic for identical inputs.
  - Provide a **Decorator** (`CachedStandingsService`) wrapping `StandingsService` with cache invalidation when a match result changes.
- `tournament_service.py`: lifecycle validation (`Draft -> Registration -> Seeded -> In Progress -> Finished` / `Cancelled`) + Observer event dispatching (`MatchResultObserver` updating standings and advancing winners in elimination brackets).
- `simulation_service.py` *(Should-have)*:
  - `run(self, tournament: TournamentEntity, teams: list[TeamEntity], matches: list[MatchEntity], iterations: int = 10_000, rng: random.Random | None = None, strength_mode: str = "equal") -> dict[int, float]`
  - Pure Python, deterministic when passed `random.Random(seed)`, reuses bracket & tie-breaker strategies, supports `"equal"` and `"form"` team strengths, and returns win probability percentages summing to ~100%.

#### 6. `app/domain/commands/report_result.py` (Command Pattern)
- `ReportResultCommand`: encapsulates recording a match result (`execute()`) and undoing/correcting a previously reported result (`undo()`), returning updated match state + audit info so downstream standings/bracket matches can be recalculated safely.

#### 7. `app/domain/monads/` (Functional Error Handling)
Keep these small, typed, and practical:
- `either.py`: `Either[L, R]` (`Left(error)` / `Right(value)` with `map`, `bind`/`flat_map`, `is_right`) — used by bracket validation (`validate_participants` returning `Left(ValidationError)` or `Right(teams)`) and wrapping simulation requests that cannot run (e.g., no matches remaining or invalid bracket).
- `maybe.py`: `Maybe[T]` (`Some(value)` / `Nothing()` with `map`, `bind`, `get_or_else`) — used for values that may not exist yet (tournament winner, team's next scheduled match).
- `writer.py`: `Writer[T]` (`value` + `logs: list[str]` with `map`, `bind`) — used to accumulate an audit log during bracket generation, result entry, and result correction.
- `list_monad.py`: `ListMonad[T]` (`bind` / `flat_map`) — used for Round Robin pair generation.

#### 8. `tests/unit/domain/` (Domain & Property-Based Tests)
- Include **property-based tests** (using `hypothesis` or parametrized invariant checks across team counts `n`) verifying `n*(n-1)/2` Round Robin matches, `n-1` Single Elimination matches, and that no team plays twice in the same round.
- `test_round_robin.py`: exact `n*(n-1)/2` match count, odd vs even team counts, no team plays twice in one round, `< 2` teams rejected.
- `test_single_elimination.py`: `n-1` matches, power-of-two and non-power-of-two byes, winner progression.
- `test_standings.py`: points math, goal difference & head-to-head tie-breakers, determinism, result correction/undo.
- `test_monads_and_patterns.py`: `Either`, `Maybe`, `Writer`, `ListMonad` (`bind`), `ReportResultCommand`, `Observer`, `CachedStandingsService`.
- `test_simulation.py` *(Should-have)*: fixed seed reproducibility, probabilities sum to ~100%, finished tournament gives winner 100%, convergence with larger `N`.

---

## 4. Handoff Notes for Kamran, Danil & Tural

### For Kamran (`app/frontend/` + `scripts/seed_demo_data.py`)
- All API endpoints live under `/api/v1` and their exact request/response JSON shapes are defined in [app/schemas/](./app/schemas/) and documented live at `/docs` (Swagger UI).
- Authentication uses Bearer JWT (`Authorization: Bearer <token>`) returned by `POST /api/v1/auth/login`.
- Never implement tournament rules, tie-breakers, or bracket generation in JavaScript/HTML — always send actions to the backend API and render what the backend returns.
- Build as a separate **React** application inside `app/frontend/` calling `/api/v1` (`CORSMiddleware` is already enabled in `app/main.py` and configurable via `CORS_ORIGINS` in `.env`).
- Optional enhanced endpoints also available on `main`: `GET /api/v1/tournaments/{id}/audit-log`, `GET /api/v1/tournaments/{id}/export?resource=standings|matches`, `POST /api/v1/tournaments/{id}/simulation/what-if`, and `strength_mode: "equal" | "form"` on `POST /api/v1/tournaments/{id}/simulation`.

### For Danil (`docs/` + `docs/uml/`)
- Use Sections 1, 2, 5, 6, 9, 10, 11, and 18 of [docs/BLUEPRINT.md](./docs/BLUEPRINT.md) plus Section 2 of this spec as your source material.
- Store all 7 UML diagrams as PlantUML (`.puml`) or Mermaid files in `docs/uml/` so they stay version-controlled in Git.
- Ensure entity names and endpoints in your diagrams match [app/schemas/](./app/schemas/) and [app/infrastructure/database/models/](./app/infrastructure/database/models/) (currently **8 ORM tables** including `audit_logs` in migration `20261128_0002` and `users.token_version` in `20261201_0003`, plus **9 services** in `docker-compose.yml`: `db`, `redis`, `api`, `api-v2`, `worker`, `frontend`, `nginx`, `prometheus`, `grafana`).

### For Tural (`docker-compose.yml`, `infra/`, `.github/workflows/ci.yml`, `tests/`)
- *(Status: Full Docker Compose stack with Redis, Frontend SPA & active simulation worker, Nginx canary + rate limiting, Prometheus/Grafana, CI build/coverage gates, integration/regression suites, and QA reports are merged on `main` across PRs `#19`–`#23` and `PR #30`; GitHub Issues `#5`, `#6`, `#7`, and `#8` closed.)*
- Start first with a minimal `docker-compose.yml` running PostgreSQL 16 matching `.env` (`POSTGRES_USER=tourneyhub`, `POSTGRES_PASSWORD=tourneyhub`, `POSTGRES_DB=tourneyhub`, port `5432`) and a `.github/workflows/ci.yml` running `ruff check app tests migrations` and `pytest`.
- Do not add Nginx, Prometheus, Grafana, or the separate simulation `worker` service until the core `api` + `db` containers and Must-have tests work reliably.
- Once core containers are stable, add `local`/`staging`/`production` environment configurations, Nginx reverse-proxy routing supporting a **blue-green or canary release** of a new bracket algorithm version with rollback, Prometheus + Grafana tracking HTTP request count, latency, match results entered, and `simulation_duration_seconds`, and a separate simulation `worker` service.
- Use `httpx` / FastAPI `TestClient` with a test database fixture in `tests/conftest.py` for integration and regression tests (including concurrent result updates returning `409 Conflict`), and save coverage, defect reports, and the **defect density** metric in `docs/reports/`.
