# ADR-003: Stateless JWT Authentication, RBAC & Draft Visibility

- **Status:** Accepted
- **Date:** 2026-11-22
- **Scope:** `app/core/security.py`, `app/core/permissions.py`, `app/api/deps.py`, `app/api/v1/endpoints/auth.py`

## Context
TourneyHub serves four distinct personas: **Organizers** (who manage tournaments and record results), **Team Captains** (who register and manage teams), **Admins** (platform moderation), and unauthenticated **Spectators** (who browse active tournaments, brackets, standings, and simulations). At the same time, unfinished `draft` tournaments must remain hidden from public visitors and rival users, and self-registration must never allow privilege escalation to `admin`.

## Decision
Implement **stateless Bearer JWT authentication** (`pyjwt` with HS256 and `bcrypt` password hashing) combined with centralized RBAC helpers:
1. `POST /api/v1/auth/register` validates passwords and allows only `"organizer"` or `"captain"` roles on public sign-up (`403` / validation error otherwise).
2. Reusable FastAPI dependencies (`CurrentUser`, `OptionalCurrentUser`, `OrganizerOrAdminUser`, `CaptainOrAdminUser`, `AdminUser`) enforce identity and role checks uniformly.
3. Resource-level ownership and draft-visibility rules live in `app/core/permissions.py` (`can_view_tournament`, `ensure_tournament_owner_or_admin`, `validate_tournament_transition`), returning `403` when a spectator or unrelated user inspects a `draft` tournament.

## Alternatives Considered
- **Server-Side Cookie Sessions (Redis/DB Session Table):** Adds stateful session storage complexity, complicates CORS across decoupled frontend origins, and is unnecessary for a REST API consumed by a separate React SPA.
- **API-Gateway-Only Auth:** Insufficient on its own because resource ownership (e.g., whether an organizer owns *this specific* tournament) depends on database state.

## Consequences
- **Positive:** Horizontally scalable across `api` and `api-v2` containers without shared session state.
- **Positive:** Public read endpoints seamlessly support both anonymous spectators (`OptionalCurrentUser -> None`) and authenticated owners viewing drafts.
- **Trade-off:** Individual JWTs remain valid until `access_token_expire_minutes` expires unless a token revocation list is introduced later.
