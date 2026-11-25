# TourneyHub Infrastructure & Canary Rollback Guide

## Ports & Services
- **Nginx Reverse Proxy:** `http://localhost:8080` (proxies `/`, `/api/*`, `/docs`, `/health`, `/metrics`)
- **API v1 (Stable):** `http://localhost:8000` (`weight=8` in Nginx upstream)
- **API v2 (Canary):** internal `api-v2:8000` (`weight=2` in Nginx upstream)
- **Prometheus:** `http://localhost:9090` (scrapes `/metrics` every `5s`)
- **Grafana:** `http://localhost:3001` (proxies to container port `3000`)
- **PostgreSQL 16:** `localhost:5432`

## Zero-Downtime Canary Rollback
If canary (`api-v2`) exhibits errors or elevated latency:
1. Edit `infra/docker/nginx.conf` and set `server api-v2:8000 weight=2 down;` (or set `weight=0` / comment out the `api-v2` line).
2. Reload Nginx without dropping connections:
   ```powershell
   docker compose exec nginx nginx -s reload