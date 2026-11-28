# ADR-006: Optimistic Locking & Transactional Persistent Audit Logs

- **Status:** Accepted
- **Date:** 2026-11-28
- **Scope:** `MatchModel.version`, `AuditLogModel`, `migrations/versions/20261128_0002_add_audit_logs.py`, `app/application/use_cases/`

## Context
Two organizers (or an organizer submitting stale browser tabs) can attempt to enter or correct the same match result concurrently. Overwriting scores silently causes lost updates and corrupted downstream elimination brackets or standings. Furthermore, post-match score corrections must preserve a verifiable historical trail across restarts rather than living only in ephemeral application memory.

## Decision
1. **Optimistic Locking via `MatchModel.version`:** Every match row tracks an integer `version` initialized to `1`. Both `POST /api/v1/matches/{id}/result` and `PATCH /api/v1/matches/{id}/result` require the caller's expected `version`, reject mismatches with HTTP `409 Conflict`, and atomically increment `version` on commit.
2. **Downstream Bracket Cascade Reset:** When a completed elimination match score is corrected, `CorrectMatchResultUseCase` clears/resets downstream played matches that depended on the old winner and transitions a `finished` tournament back to `in_progress` safely.
3. **Transactional `audit_logs` Table (Migration `20261128_0002`):** `AuditLogRepository` writes bracket generation, result entry, result correction, and cascade-reset entries inside the exact same DB transaction (`commit=False` before the outer `db.commit()`) and exposes them via `GET /api/v1/tournaments/{id}/audit-log`.

## Alternatives Considered
- **Pessimistic Database Locks (`SELECT ... FOR UPDATE`):** Requires holding open transactions across slow HTTP cycles or explicit UI checkout locks, adding deadlock and usability issues.
- **In-Memory Python List / Log File Only:** Audit history vanishes on container restarts and cannot easily be queried by the frontend per tournament.

## Consequences
- **Positive:** Stale concurrent updates fail fast with deterministic `409 Conflict`, protecting bracket consistency.
- **Positive:** Persistent audit logs either commit together with the score/bracket change or roll back together on failure.
- **Trade-off:** Frontend forms must pass the latest `match.version` and refresh on `409 Conflict`.
