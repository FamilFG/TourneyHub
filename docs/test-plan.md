# TourneyHub QA Test Plan

## 1. Testing Pyramid & Scope
- **Unit & Property-Based Tests (`tests/unit/domain/`):** Owned by Yusif; verify pure Python domain logic (bracket strategies, standings calculations, tie-breakers, monads, and Monte Carlo simulation rules) in isolation from HTTP and database layers[cite: 1, 2].
- **API & Database Integration Tests (`tests/integration/`):** Owned by Tural; verify end-to-end HTTP endpoints, authentication/JWT flows, RBAC & tournament visibility, team management, Round Robin & Single Elimination match progression, standings, and simulation caching/history[cite: 1, 2].
- **Edge-Case Regression Tests (`tests/regression/`):** Owned by Tural; lock down tricky boundary conditions including odd team counts (`3`, `5`, `7`), `<2` participants, duplicate generation, draw rules across formats, invalid lifecycle transitions, optimistic locking (`409 Conflict` on stale `version`), and post-finish result corrections resetting downstream matches and tournament status.
- **Baseline API Suites (`tests/test_*_api.py`):** Existing core, match, result/standings, and simulation/metrics tests kept intact as non-regression baselines[cite: 1, 2].

## 2. Test Environments
- **Fast Local & GitHub Actions CI Environment:** Python `3.12` with an isolated SQLite (`:memory:` + `StaticPool`) database per test and automatic resets for the simulation cache and Prometheus metrics around tests[cite: 1, 2].
- **Full Stack Container Environment (Docker Compose):** PostgreSQL `16-alpine` (`db`) with Alembic migrations (`alembic upgrade head`), FastAPI (`api` and canary `api-v2`), simulation `worker`, Nginx (`8080`), Prometheus (`9090`), and Grafana (`3001`).

## 3. Test & Lint Execution Commands
```powershell
.\.venv\Scripts\Activate.ps1
python -m ruff check app tests migrations
python -m pytest -v --cov=app --cov-report=term-missing