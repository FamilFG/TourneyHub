# TourneyHub Infrastructure & Canary Rollback Guide

## Ports & Services
- **Nginx Reverse Proxy:** `http://localhost:8080` (routes `/` to React SPA `frontend`, proxies `/api/*`, `/docs`, `/health`, `/ready`, `/metrics`, and enforces rate limiting on `/api/v1/auth/` and `/simulation/what-if`)
- **Frontend SPA:** internal `frontend:80` (multi-stage React 18 / Vite 5 build served via Nginx)
- **API v1 (Stable):** `http://localhost:8000` (`weight=8` in Nginx upstream)
- **API v2 (Canary):** internal `api-v2:8000` (`weight=2` in Nginx upstream)
- **Simulation Worker:** internal `worker` (background Monte Carlo precomputation loop populating Redis snapshots)
- **Redis 7:** `localhost:6379` (backing `SimulationCache` with fallback to in-memory cache)
- **Prometheus:** `http://localhost:9090` (scrapes `/metrics` every `5s`)
- **Grafana:** `http://localhost:3001` (proxies to container port `3000`)
- **PostgreSQL 16:** `localhost:5432`

## Zero-Downtime Canary Rollback
If canary (`api-v2`) exhibits errors or elevated latency:
1. Edit `infra/docker/nginx.conf` and mark `server api-v2:8000 weight=2 down;` (or comment out the `api-v2` line).
2. Reload Nginx without dropping connections:
   ```powershell
   docker compose exec nginx nginx -s reload
   ```

## Multi-Environment Configuration (`local` / `staging` / `production`)
Keep the non-committed environment templates locally under `infra/env/` (gitignored via `env/`):
- `infra/env/local.env`
- `infra/env/staging.env`
- `infra/env/production.env`

Compose loads `.env` first (for `SECRET_KEY`) and then `infra/env/${APP_ENV:-local}.env` when present:
```powershell
# Default (local)
docker compose up --build

# Switch to staging or production in PowerShell
$env:APP_ENV="staging"; docker compose up --build
$env:APP_ENV="production"; docker compose up --build
```