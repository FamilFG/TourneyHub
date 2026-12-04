# TourneyHub — Deployment Topology

## Production & CI/CD Topology

```mermaid
flowchart LR
    DEV["Developer / Feature Branch"] -->|"Open Pull Request"| CI["GitHub Actions CI (.github/workflows/ci.yml)"]
    CI -->|"ruff + pytest >= 85% + Vite + Docker"| MERGE["Merge to main"]

    MERGE --> CD["GitHub Actions CD (.github/workflows/cd.yml)"]
    CD -->|"Push latest + sha-<commit>"| GHCR["GHCR (ghcr.io/familfg/tourneyhub)"]

    MERGE -->|"Auto-Deploy Trigger"| RENDER["Render Docker Web Service (Dockerfile: React SPA + FastAPI + Alembic + Seed)"]
    RENDER <-->|"SQLAlchemy / psycopg"| PG[("Render PostgreSQL (tourneyhub-db)")]

    USERS["Users (Browser / API Clients)"] -->|"HTTPS"| RENDER
    UPTIME["UptimeRobot (5-min GET/HEAD /health)"] -->|"Health Probe"| RENDER
```

- **Live Endpoint:** `https://tourneyhub-db5s.onrender.com` (`/health`, `/ready`, `/docs`), built from the root multi-stage [Dockerfile](../../Dockerfile) combining the React 18 / Vite 5 SPA and FastAPI (`uvicorn`).
- **Rollback & Monitoring:** UptimeRobot alerts on `/health` downtime; Render logs and 1-click Rollback restore the previous healthy deployment.

## Local 9-Service Stack ([docker-compose.yml](../../docker-compose.yml))

For full local observability and canary testing (`http://localhost:8080`), `docker compose up --build -d` launches 9 services:

| Service(s) | Role |
|---|---|
| `db`, `redis` | PostgreSQL 16 primary database and Redis 7 simulation cache |
| `api`, `api-v2` | Primary (`stable`) and canary FastAPI backends |
| `worker` | Background Monte Carlo simulation worker (`run_simulation_worker.py`) |
| `frontend`, `nginx` | React 18 SPA container and Nginx reverse proxy (rate limiting + canary routing) |
| `prometheus`, `grafana` | Metrics scraping (`/metrics`) and observability dashboards (`http://localhost:9090` / `:3001`) |
