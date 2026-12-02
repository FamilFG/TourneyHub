# TourneyHub QA Test Plan

## 1. Testing Pyramid & Scope
- **Unit & Property-Based Tests (`tests/unit/domain/`):** Owned by Yusif; verify pure Python domain logic (bracket strategies, standings calculations, tie-breakers, monads, and Monte Carlo simulation rules) in isolation from HTTP and database layers.
- **API & Database Integration Tests (`tests/integration/`):** Owned by Tural; verify end-to-end HTTP endpoints, authentication/JWT flows, RBAC & tournament visibility, team management, Round Robin & Single Elimination match progression, standings, and simulation caching/history.
- **Edge-Case Regression Tests (`tests/regression/`):** Owned by Tural; lock down tricky boundary conditions including odd team counts (`3`, `5`, `7`), `<2` participants, duplicate generation, draw rules across formats, invalid lifecycle transitions, optimistic locking (`409 Conflict` on stale `version`), post-finish result corrections resetting downstream matches and tournament status, and security/business regression checks (`tests/regression/test_security_and_business_bugs.py`).
- **Baseline API & NFR Suites (`tests/test_*_api.py`, `tests/test_architecture.py`, `tests/test_performance_nfr.py`):** Existing core, match, result/standings, simulation/metrics, advanced-features, architecture guard, and performance NFR suites (`143 passed` total, `92.30%` coverage).

## 2. Test Environments
- **Fast Local & GitHub Actions CI Environment:** Isolated SQLite (`:memory:` + `StaticPool`) database per test with automatic resets for the simulation cache and Prometheus metrics around tests.
- **Full Stack Container Environment (Docker Compose):** PostgreSQL `16-alpine` (`db`), Redis `7-alpine` (`redis`), FastAPI (`api` and canary `api-v2`), active simulation `worker`, containerized React SPA (`frontend`), Nginx (`8080`) with rate limiting and API/SPA routing, Prometheus (`9090`), and Grafana (`3001`).

## 3. Test & Lint Execution Commands
```powershell
.\.venv\Scripts\Activate.ps1
python -m ruff check app tests migrations scripts
python -m pytest -v --cov=app --cov-fail-under=85 --cov-report=term-missing
docker compose config -q
```

## 4. Definition of Done
A feature, bug fix, or release candidate is considered done when:
- All unit, property-based, integration, regression, architecture and NFR tests pass locally and in GitHub Actions CI (`pytest`).
- Linting completes with zero errors (`ruff check app tests migrations scripts`).
- Docker Compose configuration validates cleanly (`docker compose config -q`) and stack smoke checks succeed (`docker compose up --build -d`).
- Code is peer-reviewed and merged via Pull Request into protected `main`.
- QA coverage and defect reports (`docs/reports/`) are updated to reflect the latest verified state.