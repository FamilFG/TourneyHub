# TourneyHub — Tournament Management Platform

> A tournament management web application built with **Python, FastAPI, and PostgreSQL**. Organizers create tournaments, teams register, the system generates fixtures/brackets, match results are recorded, and standings are recalculated automatically.

This README is the project’s working blueprint: it explains the product, scope, architecture, repository layout, domain model, API plan, team ownership, development workflow, testing strategy, deployment, and roadmap.

---

## 1. Project at a Glance

### What are we building?

TourneyHub allows an organizer to:

1. Create a tournament and choose its format.
2. Open team registration.
3. Register teams and manage participants.
4. Generate the tournament schedule or elimination bracket.
5. Enter match results.
6. Automatically update standings and bracket progression.
7. Let spectators view the public tournament page, bracket, and standings.

The proposed differentiator is a **Monte Carlo probability simulator**. It simulates the remaining tournament many times and estimates each team's chance of advancing or winning. These values are estimates, not guarantees.

### Main user roles

| Role | Main permissions |
|---|---|
| **Organizer** | Create and manage own tournaments, choose format, enter/correct results |
| **Team Captain** | Register a team, manage team details, view schedule |
| **Spectator** | View public tournament pages, brackets, and standings without signing in |
| **Admin** | Moderate users and tournaments |

Authorization rules must be enforced by the backend, not only by hiding buttons in the UI.

### Technology stack

| Area | Technology |
|---|---|
| Language | Python |
| Backend/API | FastAPI |
| Database | PostgreSQL |
| Database access | SQLAlchemy (implementation choice) |
| Migrations | Alembic (implementation choice) |
| Validation | Pydantic |
| Testing | pytest |
| Containers | Docker Compose |
| CI | GitHub Actions |
| Monitoring | Prometheus + Grafana |
| Reverse proxy | Nginx (deployment component) |

**Frontend decision:** the proposal specifies a web UI but does not mandate a frontend framework. Choose one with the team before implementation (for example, server-rendered templates or a separate JavaScript frontend). Keep it as a client of the documented FastAPI API.

---

## 2. Scope and Priorities

Use MoSCoW to prevent optional features from delaying the core product.

### Must-have — release-critical

- User registration and login.
- Tournament creation.
- Team registration.
- Round Robin format.
- Single Elimination format.
- Match result entry.
- Standings table.
- Bracket/schedule view.

### Should-have — implement after Must-have works end-to-end

- Double Elimination.
- Tie-breakers: goal difference and head-to-head.
- Public tournament page.
- Result correction with full recalculation.
- Monte Carlo win-probability simulator.

### Could-have — only if time remains

- Notifications.
- PDF/CSV export.
- Venue scheduling.
- Team history.

### Won't-have for this project

- Live streaming.
- Payments.
- Native mobile application.

---

## 3. System Architecture

Use a **layered architecture**. Keep HTTP concerns, business rules, and persistence separate.

```text
                  +---------------------------+
                  |       Browser / UI        |
                  +-------------+-------------+
                                |
                                | HTTP / JSON
                                v
                  +---------------------------+
                  |       FastAPI Router      |
                  |  Authentication / RBAC   |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  |      Application Layer    |
                  | Tournament / Match Use   |
                  | Cases and orchestration   |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  |       Domain Layer        |
                  | Entities, Rules, Services |
                  | Bracket Strategies        |
                  | Standings / Simulation    |
                  +-------------+-------------+
                                |
                                v
                  +---------------------------+
                  |    Infrastructure Layer  |
                  | Repositories / SQLAlchemy |
                  | PostgreSQL / Cache        |
                  +---------------------------+
```

### Layer responsibilities

#### 1. Presentation layer

- Pages and UI components.
- Forms for login, tournament creation, team registration, and result entry.
- Bracket and standings visualization.
- Calls the backend API.
- Displays validation errors and permission errors.

The UI must not implement tournament rules. It displays results returned by the backend.

#### 2. API / Controller layer

- FastAPI routers and endpoint definitions.
- Request and response schemas.
- Authentication dependencies.
- Role/ownership checks.
- HTTP status codes and error responses.
- Calls application use cases; does not contain bracket algorithms.

#### 3. Application layer

Coordinates use cases such as:

- `CreateTournament`
- `RegisterTeam`
- `GenerateTournament`
- `ReportMatchResult`
- `CorrectMatchResult`
- `GetStandings`
- `RunSimulation`

It controls transaction boundaries and calls domain services and repositories.

#### 4. Domain layer

Contains the core rules:

- Tournament lifecycle.
- Team and match rules.
- Bracket generation.
- Format strategies.
- Tie-breaker strategies.
- Standings calculation.
- Result correction behavior.
- Probability simulation rules.

The bracket algorithm module should be pure Python and independent of FastAPI and the database. This makes it easy to test.

#### 5. Infrastructure / Data Access layer

- SQLAlchemy models and database session management.
- Repository implementations.
- PostgreSQL integration.
- Password hashing and token implementation.
- Background worker and cache implementation if needed.
- Monitoring and external infrastructure adapters.

### Important dependency rule

Dependencies should point inward:

- API can call application services.
- Application services can call domain services and repository interfaces.
- Infrastructure implements repository interfaces.
- Domain code must not import FastAPI, SQLAlchemy, or HTTP request objects.

---

## 4. Suggested Repository / Folder Structure

The following structure is a practical starting point. It is a proposed implementation layout, not a structure explicitly mandated by the proposal.

```text
tourneyhub/
│
├── README.md
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── alembic.ini
├── Makefile
│
├── app/
│   ├── __init__.py
│   ├── main.py                     # Create FastAPI app; register routers and middleware
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                 # Shared dependencies: DB session, current user
│   │   ├── errors.py               # HTTP exception mapping
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py           # Includes all v1 routers
│   │       └── endpoints/
│   │           ├── auth.py
│   │           ├── users.py
│   │           ├── tournaments.py
│   │           ├── teams.py
│   │           ├── matches.py
│   │           ├── standings.py
│   │           └── simulations.py
│   │
│   ├── core/
│   │   ├── config.py               # Environment-based settings
│   │   ├── security.py             # Password hashing / token helpers
│   │   ├── permissions.py          # Role and ownership policies
│   │   └── logging.py
│   │
│   ├── domain/
│   │   ├── entities/
│   │   │   ├── user.py
│   │   │   ├── tournament.py
│   │   │   ├── team.py
│   │   │   ├── match.py
│   │   │   ├── round.py
│   │   │   └── standing.py
│   │   ├── enums/
│   │   │   ├── roles.py
│   │   │   ├── tournament_status.py
│   │   │   ├── match_status.py
│   │   │   └── tournament_format.py
│   │   ├── strategies/
│   │   │   ├── bracket_strategy.py
│   │   │   ├── round_robin.py
│   │   │   ├── single_elimination.py
│   │   │   ├── double_elimination.py
│   │   │   ├── tie_breaker_strategy.py
│   │   │   ├── goal_difference.py
│   │   │   └── head_to_head.py
│   │   ├── services/
│   │   │   ├── bracket_service.py
│   │   │   ├── standings_service.py
│   │   │   ├── tournament_service.py
│   │   │   └── simulation_service.py
│   │   ├── commands/
│   │   │   └── report_result.py
│   │   ├── monads/
│   │   │   ├── either.py
│   │   │   ├── maybe.py
│   │   │   └── writer.py
│   │   └── exceptions.py
│   │
│   ├── application/
│   │   ├── use_cases/
│   │   │   ├── create_tournament.py
│   │   │   ├── register_team.py
│   │   │   ├── generate_bracket.py
│   │   │   ├── report_match_result.py
│   │   │   ├── correct_match_result.py
│   │   │   ├── get_standings.py
│   │   │   └── run_simulation.py
│   │   └── dto/
│   │       └── ...
│   │
│   ├── infrastructure/
│   │   ├── database/
│   │   │   ├── base.py
│   │   │   ├── session.py
│   │   │   └── models/
│   │   │       ├── user_model.py
│   │   │       ├── tournament_model.py
│   │   │       ├── team_model.py
│   │   │       ├── match_model.py
│   │   │       ├── round_model.py
│   │   │       └── standing_model.py
│   │   ├── repositories/
│   │   │   ├── user_repository.py
│   │   │   ├── tournament_repository.py
│   │   │   ├── team_repository.py
│   │   │   └── match_repository.py
│   │   ├── cache/
│   │   └── workers/
│   │       └── simulation_worker.py
│   │
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── tournament.py
│   │   ├── team.py
│   │   ├── match.py
│   │   ├── standing.py
│   │   └── simulation.py
│   │
│   └── frontend/                   # UI; framework/layout chosen by the team
│       ├── pages/
│       ├── components/
│       ├── styles/
│       └── scripts/
│
├── migrations/
│   ├── env.py
│   └── versions/
│
├── tests/
│   ├── unit/
│   │   ├── domain/
│   │   │   ├── test_round_robin.py
│   │   │   ├── test_single_elimination.py
│   │   │   ├── test_standings.py
│   │   │   └── test_simulation.py
│   ├── integration/
│   │   ├── test_auth_api.py
│   │   ├── test_tournaments_api.py
│   │   └── test_results_api.py
│   ├── regression/
│   │   └── test_bracket_edge_cases.py
│   └── conftest.py
│
├── docs/
│   ├── architecture.md
│   ├── api.md
│   ├── database.md
│   ├── uml/
│   │   ├── use-case.puml
│   │   ├── class.puml
│   │   ├── sequence-result-entry.puml
│   │   ├── tournament-state.puml
│   │   ├── match-state.puml
│   │   └── bracket-activity.puml
│   └── reports/
│
├── infra/
│   ├── docker/
│   │   ├── Dockerfile
│   │   └── nginx.conf
│   ├── prometheus/
│   │   └── prometheus.yml
│   └── grafana/
│       └── dashboards/
│
├── scripts/
│   ├── seed_demo_data.py
│   └── wait_for_db.py
│
├── docker-compose.yml
└── .github/
    └── workflows/
        └── ci.yml
```

### What belongs where?

| Folder | Purpose |
|---|---|
| `api/` | HTTP routes and request handling |
| `application/` | User-facing use cases and orchestration |
| `domain/` | Business rules and pure tournament logic |
| `infrastructure/` | Database, repositories, workers, cache |
| `schemas/` | Pydantic request/response schemas |
| `frontend/` | Browser UI |
| `migrations/` | Database schema history |
| `tests/` | Unit, integration, and regression tests |
| `docs/` | Architecture, API, UML, reports |
| `infra/` | Docker, Nginx, Prometheus, Grafana |
| `scripts/` | Development and demo helper scripts |

Do not create every file at once. Start with the minimum structure and add modules as features are implemented.

---

## 5. Domain Model and Database Design

The proposal identifies these main domain concepts: `User`, `Tournament`, `Team`, `Match`, `Round`, and `Standing`.

### Core entities

#### User

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `email` | Unique login identifier |
| `password_hash` | Hashed password; never store plain text |
| `role` | Organizer, Team Captain, or Admin |
| `created_at` | Account creation timestamp |

A user may organize tournaments and/or act as a team captain, depending on the permissions chosen by the team.

#### Tournament

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `name` | Tournament name |
| `description` | Optional description |
| `format` | Round Robin, Single Elimination, Double Elimination |
| `status` | Draft, Registration, Seeded, In Progress, Finished, Cancelled |
| `organizer_id` | User who owns the tournament |
| `created_at` | Creation timestamp |

#### Team

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `name` | Team name |
| `captain_id` | User who registered/manages the team |
| `created_at` | Creation timestamp |

Tournament membership should be represented explicitly (for example, with a `tournament_teams` association table), because a team can potentially participate in more than one tournament.

#### Match

| Field | Purpose |
|---|---|
| `id` | Primary key |
| `tournament_id` | Parent tournament |
| `round_id` | Round containing the match |
| `home_team_id` | First participant; may be empty before bracket progression |
| `away_team_id` | Second participant; may be empty before bracket progression |
| `home_score` | Score for first team |
| `away_score` | Score for second team |
| `status` | Scheduled, Live, Completed, Walkover |
| `winner_id` | Winner after a completed match |
| `created_at` | Creation timestamp |

#### Round

Represents a round or stage within a tournament. It groups matches and provides ordering within the tournament.

#### Standing

Represents a team's calculated position and statistics in a tournament or group. Typical calculated values include played, wins, draws, losses, points, goals for, goals against, and goal difference. The exact scoring rules should be agreed before implementation.

### Suggested relationships

```text
User 1 -------- N Tournament       (organizer)
User 1 -------- N Team             (captain)
Tournament N -- N Team             (through tournament_teams)
Tournament 1 -- N Round
Round 1 ------- N Match
Team 1 -------- N Match            (home participant)
Team 1 -------- N Match            (away participant)
Tournament 1 -- N Standing
Team 1 -------- N Standing
```

### Important data rules

- A team must not be registered twice in the same tournament.
- A tournament must meet its minimum participant requirement before bracket generation.
- A match cannot be completed without valid participants and a valid result.
- A team must not play twice in the same round.
- A completed match must have a consistent winner (or a draw if the format permits it).
- Correcting a result must trigger recalculation of dependent standings and bracket progression.
- Use database transactions for result entry and correction.
- Protect concurrent result updates with optimistic locking or another concurrency-control mechanism.

The proposal does not specify every column, scoring rule, or database constraint. Finalize these details in the class diagram and database design before implementation.

---

## 6. Tournament Lifecycle and Main Workflows

### Tournament state

```text
Draft
  |
  v
Registration
  |
  v
Seeded
  |
  v
In Progress
  |
  v
Finished

Draft / Registration / Seeded / In Progress
  |
  v
Cancelled
```

### Match state

```text
Scheduled ---> Live ---> Completed
      \----------------> Walkover
```

### Workflow A — Create a tournament

1. Organizer signs in.
2. Organizer submits tournament details and format.
3. API validates the request and permissions.
4. Application use case creates the tournament.
5. Repository persists it.
6. API returns the created tournament.

### Workflow B — Register a team

1. Team Captain signs in.
2. Captain selects an open tournament.
3. Captain submits team details.
4. API checks registration status and duplicate membership.
5. Application use case registers the team.
6. Team appears in the tournament participant list.

### Workflow C — Generate a tournament

1. Organizer closes registration or triggers generation.
2. System validates participant count and tournament configuration.
3. `BracketService` selects a `BracketStrategy`.
4. Strategy generates rounds and matches.
5. Application persists the generated structure.
6. Tournament status changes to `Seeded` or `In Progress`, according to the agreed workflow.

### Workflow D — Report a match result

1. Organizer submits the match result.
2. API checks organizer permissions and validates the payload.
3. `ReportResult` command records the result.
4. Match is marked completed and winner is determined.
5. Observer-style event handling triggers standings and bracket updates.
6. Simulation results are invalidated/refreshed if the simulator is enabled.
7. API returns the updated match and relevant tournament state.

### Workflow E — Correct a result

1. Organizer submits a correction.
2. System stores enough information to audit the change.
3. Command/undo behavior or a correction operation restores a consistent state.
4. Affected standings and downstream bracket matches are recalculated.
5. Audit log records who made the correction and when.

---

## 7. Bracket and Standings Logic

### Bracket Strategy

Use the Strategy pattern so each tournament format implements the same interface.

Conceptual interface:

```python
class BracketStrategy:
    def generate(self, teams):
        raise NotImplementedError
```

Concrete strategies:

- `RoundRobinStrategy`
- `SingleEliminationStrategy`
- `DoubleEliminationStrategy` (Should-have)

The `BracketService` selects the correct strategy based on the tournament format. Avoid a large chain of `if format == ...` conditions spread throughout the codebase.

### Round Robin

Every team plays every other team once.

For `n` teams, the expected number of matches is:

\[
\frac{n(n-1)}{2}
\]

The generator must ensure that no team appears twice in the same round. If the number of teams is odd, the schedule needs a bye in each round.

### Single Elimination

A team is eliminated after losing a match. The winner advances to the next round.

For `n` teams, a completed single-elimination tournament requires `n - 1` matches. If the participant count is not a power of two, some teams receive byes.

### Standings

The `StandingsService` calculates table rows from completed match results. Tie-breaker rules must be applied in a deterministic order.

Proposed tie-breakers from the project proposal:

1. Goal difference.
2. Head-to-head.

The team must agree on the points system and exact tie-breaker order before implementing standings.

---

## 8. Monte Carlo Probability Simulator

The simulator is a differentiating feature, but it is **Should-have**, not a blocker for the first working release.

### Purpose

Estimate each team's probability of:

- Advancing from its group, where group advancement applies.
- Winning the whole tournament.

### Conceptual algorithm

1. Read completed results and remaining fixtures.
2. Estimate each remaining match outcome using team strength.
3. If no team history exists, use equal odds.
4. Simulate the remaining tournament many times (proposal default: 10,000).
5. Apply the active bracket and tie-breaker strategies in every simulation.
6. Count how often each team advances or wins.
7. Divide each count by the number of simulations and return percentages.

### Design requirements

- Keep simulation logic in pure functions where practical.
- Pass a seeded random generator into the simulation so tests are reproducible.
- Reuse bracket and tie-breaker strategies; do not duplicate format rules.
- Run heavy simulations in a background worker so API requests remain responsive.
- Cache results and refresh/invalidate them after a new result is reported.
- Clearly label probabilities as estimates and display the simulation count and assumptions.

### Required simulator tests

- A fixed seed produces reproducible results.
- Probabilities across all mutually exclusive tournament winners sum to approximately 100%.
- A finished tournament gives the winner 100% and all other teams 0%.
- Results converge as the simulation count increases, within a defined tolerance.
- Invalid brackets or unsupported states return a controlled error.

---

## 9. API Design (Proposed Contract)

Use a versioned API prefix: `/api/v1`.

The endpoints below are a proposed starting contract. Confirm request fields and response schemas with the team before implementation.

### Authentication

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `POST` | `/auth/register` | Create account | Public |
| `POST` | `/auth/login` | Authenticate | Public |
| `GET` | `/auth/me` | Get current user | Authenticated |

### Users

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `GET` | `/users/me` | Get own profile | Authenticated |
| `PATCH` | `/users/me` | Update own profile | Authenticated |
| `GET` | `/admin/users` | List users | Admin |

### Tournaments

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `POST` | `/tournaments` | Create tournament | Organizer |
| `GET` | `/tournaments` | List public/visible tournaments | Public or authenticated |
| `GET` | `/tournaments/{id}` | Tournament details | Public if published |
| `PATCH` | `/tournaments/{id}` | Update tournament | Owner/Admin |
| `POST` | `/tournaments/{id}/generate` | Generate schedule/bracket | Owner/Admin |
| `POST` | `/tournaments/{id}/cancel` | Cancel tournament | Owner/Admin |

### Teams and registration

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `POST` | `/tournaments/{id}/teams` | Register a team in tournament | Team Captain |
| `GET` | `/tournaments/{id}/teams` | List tournament teams | Public if published |
| `GET` | `/teams/{id}` | Team details | Public/authenticated |
| `PATCH` | `/teams/{id}` | Update team details | Captain/Admin |

### Matches and standings

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `GET` | `/tournaments/{id}/matches` | List matches | Public if published |
| `GET` | `/matches/{id}` | Match details | Public if published |
| `POST` | `/matches/{id}/result` | Report result | Owner/Admin |
| `PATCH` | `/matches/{id}/result` | Correct result | Owner/Admin |
| `GET` | `/tournaments/{id}/standings` | Get standings | Public if published |
| `GET` | `/tournaments/{id}/bracket` | Get bracket view data | Public if published |

### Simulation

| Method | Endpoint | Purpose | Access |
|---|---|---|---|
| `POST` | `/tournaments/{id}/simulation` | Start simulation | Authenticated/allowed viewer |
| `GET` | `/tournaments/{id}/simulation` | Get latest simulation result | Public if published |

### API conventions

- Use Pydantic schemas for input and output.
- Return appropriate HTTP status codes (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `422`, `500`).
- Never expose password hashes or internal secrets.
- Validate permissions on every protected endpoint.
- Use consistent error response shapes.
- Document the API with FastAPI's OpenAPI/Swagger output.
- Avoid returning SQLAlchemy model objects directly from endpoints.

---

## 10. Design Patterns and Course Topic Mapping

The project proposal aims to demonstrate LC01–LC12. The following is how the proposed implementation maps the named concepts to real features.

### LC07 — OOP, SOLID, Design Patterns

| Pattern / Principle | TourneyHub usage |
|---|---|
| Strategy | Different bracket formats and tie-breaker algorithms |
| Factory | Create the correct bracket strategy from tournament format |
| Observer | A reported result triggers standings and other dependent updates |
| Command | `ReportResult` command; support undo/correction |
| Decorator | Add caching around `StandingsService` |
| Singleton | Shared application configuration/database connection management where appropriate |
| OCP | Add a new bracket format without rewriting existing strategies |
| SRP | Keep API, bracket logic, standings, persistence, and simulation responsibilities separate |

Do not use a pattern just to claim that it exists. Each pattern should solve a real design problem and have a clear implementation.

### LC08 — Monads / Functional Error Handling

The proposal names these concepts:

- **Either:** bracket validation returns an error or a valid bracket.
- **Writer:** audit log records actions such as draw, result, and correction.
- **Maybe:** represents values that may not exist yet, such as a tournament winner or a team's next match.
- **List / bind:** can be demonstrated in round-robin pair generation.

Keep these abstractions small and explain why they are useful in the code and report.

### LC09 — Testing

- Unit tests for pure bracket and standings logic.
- Integration tests for API and database behavior.
- Regression tests for known bracket edge cases.
- Coverage reporting and defect reports.
- Seeded randomness for simulator tests.

Useful properties:

- Round Robin with `n` teams generates exactly `n(n-1)/2` matches.
- Single Elimination with `n` teams requires `n-1` matches to complete.
- No team plays twice in the same round.
- Invalid participant configurations are rejected.
- Standings are deterministic for the same match results.

### LC10 — Version Control and CI

- Use feature branches and Pull Requests.
- Run pytest and a linter in GitHub Actions.
- Pin dependencies.
- Use release stages: alpha, beta, release candidate, 1.0.

### LC11 — Refactoring

Document one clear refactoring:

1. Start with a simple `if format == ...` implementation in the initial `BracketService`.
2. Identify the code smell (conditional complexity / growing responsibility).
3. Refactor into `BracketStrategy` and concrete strategies.
4. Add or preserve tests to prove behavior did not change.
5. Compare maintainability and explain the improvement.

### LC12 — Deployment and Operations

Proposed Docker Compose services:

- `api`
- `db`
- `nginx`
- `prometheus`
- `grafana`
- Optional worker service for simulations

Environments:

- Local development.
- Staging.
- Production.

Track metrics such as:

- HTTP request count.
- Request latency.
- Number of match results entered.
- Simulation execution time.

The proposal also mentions blue-green or canary release of a new bracket algorithm version, with rollback.

---

## 11. UML Diagrams to Produce

Store source files for diagrams in `docs/uml/`.

1. **Use Case Diagram:** four actors and use cases including Register Team and Enter Result.
2. **Class Diagram:** `Tournament`, `Team`, `Match`, `Round`, `Standing`, `User`, plus important services/strategies.
3. **Sequence Diagram:** result entry flow — UI → Controller/API → Command → Match → Observer → Standings.
4. **Tournament Statechart:** Draft → Registration → Seeded → In Progress → Finished (or Cancelled).
5. **Match Statechart:** Scheduled → Live → Completed (or Walkover).
6. **Activity Diagram:** bracket generation, branching by format, including participant-count/parity validation.
7. **Docker Compose Architecture Diagram:** API, DB, Nginx, monitoring, and optional simulation worker.

---

## 12. Five-Person Team Responsibilities

Every person owns a primary area. All five share responsibility for integration, code review, and the final demo.

### Person 1 — Product Owner / Business Analyst

**Owns:** requirements and product scope.

Tasks:
- Write SRS and Product Backlog.
- Define user stories and acceptance criteria.
- Document the four user roles and permissions.
- Prepare Use Case Diagram.
- Maintain Must/Should/Could priorities.
- Review features against acceptance criteria.

Deliverables:
- `docs/requirements.md`
- `docs/product-backlog.md`
- `docs/uml/use-case.puml`

### Person 2 — Scrum Master / QA Coordinator

**Owns:** planning, risks, and quality coordination.

Tasks:
- Maintain sprint plan and Gantt chart.
- Track progress, blockers, and risks.
- Coordinate test plan and regression testing.
- Collect defect reports and coverage results.
- Coordinate final documentation and demo checklist.

Deliverables:
- `docs/project-plan.md`
- `docs/risk-register.md`
- `docs/test-plan.md`
- `docs/reports/`

### Person 3 — Backend Engineer 1: API, Database, Authentication

**Owns:** API foundation and persistence.

Tasks:
- Set up FastAPI application.
- Implement database models and migrations.
- Implement registration, login, and role/ownership checks.
- Implement tournament creation and team registration endpoints.
- Write API and database integration tests.

Deliverables:
- `app/api/`
- `app/core/`
- `app/infrastructure/database/`
- `app/infrastructure/repositories/`
- Related schemas and tests.

### Person 4 — Backend Engineer 2: Tournament Engine

**Owns:** tournament domain logic.

Tasks:
- Implement Round Robin and Single Elimination.
- Implement bracket and tie-breaker strategies.
- Implement match result processing and standings calculation.
- Implement result correction/undo behavior.
- Add domain validation and edge-case tests.
- Implement Monte Carlo simulation after core functionality is stable.

Deliverables:
- `app/domain/`
- Relevant application use cases.
- `tests/unit/domain/`
- Algorithm documentation.

### Person 5 — Frontend Engineer / DevOps

**Owns:** user interface and runtime infrastructure.

Tasks:
- Build login and registration screens.
- Build tournament creation and team registration UI.
- Build tournament details, bracket, and standings views.
- Connect the UI to the API.
- Configure Docker Compose and Nginx.
- Configure GitHub Actions, Prometheus, and Grafana.
- Add simulator visualization if the simulator is delivered.

Deliverables:
- `app/frontend/`
- `docker-compose.yml`
- `infra/`
- `.github/workflows/ci.yml`

### Shared ownership

- Agree on API contracts and domain interfaces before parallel implementation.
- Review each other's Pull Requests.
- Keep tests passing on the main branch.
- Pair-program on difficult integration issues.
- Prepare and rehearse the final demonstration together.

---

## 13. Roadmap and Sprint Plan

### Sprint 0 — Setup (short project setup phase)

- Create GitHub repository.
- Agree on folder structure and coding conventions.
- Agree on core database entities and API contracts.
- Create initial UML diagrams.
- Set up FastAPI, PostgreSQL, pytest, and CI skeleton.

**Exit condition:** every team member can run the starter project locally.

### Sprint 1 — Foundation

- Database models and migrations.
- Registration and login.
- Tournament creation.
- Team registration.
- Round Robin generation.

**Exit condition:** an organizer can create a tournament and captains can register teams; a Round Robin schedule can be generated.

### Sprint 2 — Core tournament experience

- Single Elimination generation.
- Match result entry.
- Standings calculation.
- Bracket and standings UI.
- CI pipeline runs tests and linting.

**Exit condition:** a complete basic tournament can be run from creation through results and standings.

### Sprint 3 — Advanced logic and operations

- Result correction and Command/undo.
- Tie-breakers.
- Double Elimination if time allows.
- Docker Compose and monitoring.
- Monte Carlo simulation engine if Must-have features are stable.

**Exit condition:** advanced features work without breaking the core tournament flow.

### Sprint 4 — Quality and delivery

- Unit, integration, and regression testing.
- Coverage report and defect report.
- Strategy-pattern refactoring evidence.
- Simulator UI if implemented.
- Deployment, documentation, and demo preparation.

**Exit condition:** clean setup instructions, passing tests, working deployment, and a rehearsed demo.

---

## 14. Local Development Setup

The exact commands may need small adjustments once the team chooses its dependency versions and frontend approach.

### Prerequisites

- Python 3.11+ (recommended baseline; confirm version as a team).
- Docker and Docker Compose.
- Git.
- PostgreSQL, if running the database outside Docker.

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd tourneyhub
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\\Scripts\\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and fill in local values.

Example `.env.example`:

```dotenv
APP_NAME=TourneyHub
ENVIRONMENT=local
DEBUG=true
SECRET_KEY=replace-this-for-local-development

DATABASE_URL=postgresql+psycopg://tourneyhub:tourneyhub@localhost:5432/tourneyhub

ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Do not commit `.env` or real secrets.

### 5. Start infrastructure

```bash
docker compose up -d db
```

Or start the complete stack once the Compose configuration is ready:

```bash
docker compose up --build
```

### 6. Apply migrations

```bash
alembic upgrade head
```

### 7. Run the API

```bash
uvicorn app.main:app --reload
```

Open:

- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 8. Run tests

```bash
pytest
```

If configured:

```bash
pytest --cov=app --cov-report=term-missing
```

---

## 15. Environment Variables

| Variable | Description |
|---|---|
| `APP_NAME` | Application name |
| `ENVIRONMENT` | local, staging, production |
| `DEBUG` | Enables development debugging |
| `SECRET_KEY` | Secret used by the authentication implementation |
| `DATABASE_URL` | PostgreSQL connection string |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Authentication token lifetime |

Add new variables to `.env.example` when the application needs them. Never add real passwords, tokens, or production secrets to Git.

---

## 16. Git and Pull Request Workflow

### Branch naming

```text
main
develop
feature/authentication
feature/tournament-creation
feature/round-robin
feature/single-elimination
feature/standings
feature/bracket-ui
fix/result-correction
docs/project-architecture
```

The team may use either a simple `main` + feature branches workflow or `main` + `develop` + feature branches. Choose one and document it.

### Standard workflow

1. Pull the latest shared branch.
2. Create a feature branch.
3. Implement one focused task.
4. Add or update tests.
5. Run tests and linting locally.
6. Open a Pull Request.
7. Request at least one teammate review.
8. Fix review comments.
9. Merge only when CI passes.

### Commit message examples

```text
feat: add tournament creation endpoint
feat: implement round robin generator
fix: prevent duplicate team registration
test: cover odd team count bracket cases
docs: add database architecture
refactor: extract bracket strategy interface
```

---

## 17. Testing Strategy

### Unit tests

Test pure domain logic without a running API or database:

- Round Robin pair generation.
- Single Elimination bracket generation.
- Bye handling.
- Standings calculation.
- Tie-breaker ordering.
- Result correction behavior.
- Simulation reproducibility.

### Integration tests

Test the real interaction between API, application services, and a test database:

- Registration and login.
- Creating a tournament.
- Registering a team.
- Generating a bracket.
- Reporting a match result.
- Reading updated standings.
- Rejecting unauthorized operations.

### Regression tests

Keep a test for every discovered bug, especially:

- Odd participant counts.
- Duplicate teams.
- Too few participants.
- Byes.
- A team appearing twice in one round.
- Correcting a result after later rounds have started.
- Two users attempting to update the same result.
- Invalid tournament state transitions.

### Definition of Done

A task is done when:

- The implementation matches its acceptance criteria.
- Tests are added or updated and pass.
- The code is reviewed and merged through a Pull Request.
- No existing core workflow is broken.
- Relevant documentation is updated.

---

## 18. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Bracket bugs (byes, odd team counts) | Add property-based and edge-case tests early |
| Result correction breaks later matches | Use Command/undo or controlled recalculation; test downstream effects |
| Double Elimination takes too long | Keep it Should-have; deliver a working core without it |
| Concurrent result updates | Use optimistic locking or transaction-level protection |
| Simulation is slow | Cap simulation count, run in a worker, cache results |
| Probabilities are misunderstood | Label estimates and show simulation count and assumptions |
| Weak team-strength model | Start with equal odds; make Elo an optional enhancement |
| Not enough time | Reduce simulator scope to group advancement or defer it |
| Team member unavailable | Shared code ownership, clear documentation, pair programming |

---

## 19. Demo Plan

A clear final demo should show one complete user journey:

1. Log in as an Organizer.
2. Create a tournament.
3. Log in as a Team Captain and register a team (repeat for enough teams).
4. Return as Organizer and generate the tournament.
5. Open the bracket or schedule.
6. Enter a match result.
7. Show the updated bracket and standings.
8. Open the public tournament page as a Spectator.
9. If completed, show the simulator and monitoring dashboard.
10. Briefly show tests, CI workflow, Docker Compose, and the Strategy-pattern implementation.

Do not make the demo depend on optional features. Prepare seed data and a fallback recording or screenshots.

---

## 20. First Tasks — Start Here

Before writing all features, complete these tasks in order:

- [ ] Create the GitHub repository and add this README.
- [ ] Assign the five owners listed above.
- [ ] Agree on frontend approach and Python/dependency versions.
- [ ] Confirm entity fields, relationships, scoring rules, and tournament state transitions.
- [ ] Draw the Use Case, Class, and Docker Architecture diagrams.
- [ ] Agree on API request/response contracts.
- [ ] Create the FastAPI starter app and PostgreSQL connection.
- [ ] Add Docker Compose for API and database.
- [ ] Add pytest and GitHub Actions CI.
- [ ] Implement the first end-to-end flow: create tournament → register teams → generate Round Robin → enter results → view standings.

**Recommended project rule:** get one complete, tested tournament flow working before starting optional features. A smaller working product is better than many unfinished modules.
