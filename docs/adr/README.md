# Architecture Decision Records (ADRs)

This directory documents the major architectural and engineering decisions made while building **TourneyHub**. Each record captures the problem context, the chosen solution, considered alternatives, and concrete trade-offs so contributors and reviewers can understand *why* the system is structured the way it is.

## Index

| ID | Title | Status | Focus Area |
|---|---|---|---|
| [ADR-001](./001-clean-architecture-and-pure-python-domain.md) | Clean Architecture and Pure Python Domain Engine | Accepted | Layer boundaries & AST fitness functions |
| [ADR-002](./002-fastapi-sqlalchemy2-postgresql-alembic-stack.md) | FastAPI, SQLAlchemy 2.0, PostgreSQL 16 & Alembic | Accepted | Backend stack & schema migrations |
| [ADR-003](./003-jwt-stateless-auth-and-rbac-visibility.md) | Stateless JWT Authentication, RBAC & Draft Visibility | Accepted | Security & access control |
| [ADR-004](./004-strategy-factory-observer-command-decorator-patterns.md) | Behavioral & Structural Design Patterns in the Domain | Accepted | Refactoring & OOP extensibility |
| [ADR-005](./005-functional-monads-for-domain-validation-and-audit.md) | Functional Monads for Validation & Audit Accumulation | Accepted | Composable error & state handling |
| [ADR-006](./006-optimistic-locking-and-transactional-audit-logs.md) | Optimistic Locking & Transactional Persistent Audit Logs | Accepted | Concurrency & traceability |
| [ADR-007](./007-seeded-monte-carlo-simulation-and-what-if-isolation.md) | Seeded Monte Carlo Simulator & Read-Only What-If Isolation | Accepted | Probabilistic modeling & safety |
| [ADR-008](./008-canary-deployment-feature-toggles-and-observability.md) | Canary Routing, Feature Toggles, Probes & Observability | Accepted | Operations, rollout & fault tolerance |
| [ADR-009](./009-decoupled-react-spa-and-csv-export.md) | Decoupled React SPA Client & API-Driven CSV Export | Accepted | Client/server boundary & thin UI |
| [ADR-010](./010-defer-local-ml-semantic-search-for-mvp.md) | Defer Local ML Semantic Search (LaBSE) from MVP | Accepted | Scope management & resource budgets |

## Record Format

Every ADR follows a consistent structure:
1. **Metadata** (`Status`, `Date`, `Owners / Scope`)
2. **Context** — The technical problem, constraint, or quality requirement.
3. **Decision** — The concrete choice implemented in the repository.
4. **Alternatives Considered** — Viable options evaluated and why they were not chosen.
5. **Consequences** — Positive outcomes, trade-offs, and verification mechanisms.
