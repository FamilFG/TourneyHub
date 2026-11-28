# ADR-008: Canary Routing, Feature Toggles, Probes & Observability

- **Status:** Accepted
- **Date:** 2026-11-29
- **Scope:** `docker-compose.yml`, `infra/`, `app/core/config.py`, `app/core/features.py`, `app/api/v1/endpoints/features.py`, `app/main.py`

## Context
Running multiple container replicas (`api` stable + `api-v2` canary behind Nginx) requires operational visibility: operators and clients need to know which release channel served a request, orchestrators need accurate database-backed readiness signals before routing traffic, and optional/advanced capabilities (`what_if_simulation`, `form_strength_simulation`, `csv_export`, `double_elimination`) should be toggleable without redeploying code.

## Decision
1. **Canary Traffic Splitting (`infra/docker/nginx.conf` + `docker-compose.yml`):** Nginx routes traffic across upstream `api` (`RELEASE_CHANNEL=stable`, 80%) and `api-v2` (`RELEASE_CHANNEL=canary`, 20%), allowing instant rollback by adjusting upstream weights.
2. **Liveness vs. Readiness Probes (`app/main.py`):**
   - `GET /health` acts as a fast process liveness probe returning `status="ok"`, `environment`, `release_channel`, and `version`.
   - `GET /ready` executes `SELECT 1` via SQLAlchemy and returns `200 ready` (`database="up"`) or `503 not_ready` (`database="down"`) if PostgreSQL is unreachable.
3. **Request Correlation & Release Response Headers:** HTTP middleware echoes or generates `X-Request-ID` and attaches `X-Release-Channel` and `X-App-Version` to responses for live tracing and canary verification.
4. **Runtime Feature Toggles (`Settings.get_feature_flags`, `GET /api/v1/features`, `ensure_feature_enabled`):** Environment-driven flags gate non-core/advanced routes with deterministic `503 Service Unavailable` kill-switches while leaving core tournament flows uninterrupted.
5. **Prometheus & Grafana (`app/core/metrics.py`, `infra/prometheus/`, `infra/grafana/`):** Tracks HTTP request counters, latency histograms, match results entered, and `simulation_duration_seconds`.

## Alternatives Considered
- **External Feature Flag SaaS / LaunchDarkly:** Adds vendor dependency, API credentials, and network latency unnecessary for self-hosted Docker Compose deployments.
- **Single `/health` Check Without DB Ping:** Masks PostgreSQL outages and causes load balancers to route traffic to broken instances during startup.

## Consequences
- **Positive:** Safe progressive delivery (`stable` vs `canary`), instant configuration-only feature kill-switches, and clear fault-isolation telemetry.
- **Trade-off:** Feature flag changes require process/container env reload because flags are backed by environment variables via `pydantic-settings`.
