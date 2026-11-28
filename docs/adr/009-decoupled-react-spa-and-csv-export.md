# ADR-009: Decoupled React SPA Client & API-Driven CSV Export

- **Status:** Accepted
- **Date:** 2026-11-28
- **Scope:** `app/frontend/`, `app/main.py` (CORS), `app/application/use_cases/export_tournament.py`, `app/api/v1/endpoints/tournaments.py`

## Context
TourneyHub must provide a responsive web UI for organizers, captains, and spectators while preserving a single authoritative source of truth for bracket generation, tie-breakers, permissions, optimistic locking, and reporting. Duplicating bracket math or standings sorting in browser JavaScript risks client/server drift and inconsistent tournament tables.

## Decision
1. **Thin Decoupled React SPA (`app/frontend/`):** Build the frontend as an independent React application communicating strictly with `/api/v1` over HTTP/JSON with Bearer JWT headers and environment-configured `CORS_ORIGINS`. Zero scoring, tie-breaker, or bracket algorithms are duplicated in JavaScript.
2. **Backend-Generated CSV Export (`ExportTournamentUseCase` + `GET /api/v1/tournaments/{id}/export?resource=standings|matches`):** Generate canonical CSV downloads on the backend using Python's standard `csv` module, guaranteeing exported files match server standings (`points`, `goal_difference`, `head_to_head`) and match schedules byte-for-byte.

## Alternatives Considered
- **Server-Side Jinja2 Templates:** Tightly couples UI iteration cycles to FastAPI reloads and degrades interactive live bracket/what-if UX.
- **Client-Side CSV Construction from Partial UI State:** Risks stale/incomplete pagination or tie-breaker mismatches compared to persisted standings.

## Consequences
- **Positive:** Frontend and backend teams iterate independently against locked Pydantic schemas and live `/docs`.
- **Positive:** Single authoritative computation of brackets, standings, probabilities, and exports.
- **Trade-off:** Requires maintaining explicit CORS configuration (`CORS_ORIGINS`) when running separate frontend/backend dev ports.
