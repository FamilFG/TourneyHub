# TourneyHub — State Machines

## 1. Tournament Lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: Organizer creates tournament
    draft --> registration: Open registration (PATCH)
    registration --> seeded: Generate bracket (POST /generate)
    seeded --> in_progress: First match starts or result reported
    in_progress --> finished: All matches completed or walkover
    finished --> in_progress: Elimination result corrected (cascade reset)

    draft --> cancelled: Organizer or Admin cancels
    registration --> cancelled: Organizer or Admin cancels
    seeded --> cancelled: Organizer or Admin cancels
    in_progress --> cancelled: Organizer or Admin cancels

    finished --> [*]
    cancelled --> [*]
```

## 2. Match Lifecycle

```mermaid
stateDiagram-v2
    [*] --> scheduled: Bracket generated (or bye auto-completed)
    scheduled --> live: Start match (POST /matches/{id}/start)
    scheduled --> completed: Report score (POST /matches/{id}/result)
    live --> completed: Report score (POST /matches/{id}/result)
    scheduled --> walkover: Record walkover (POST /matches/{id}/result)

    completed --> completed: Correct score (PATCH /matches/{id}/result)
    walkover --> completed: Correct result to played score (PATCH)

    completed --> scheduled: Elimination cascade reset on upstream correction
    live --> scheduled: Elimination cascade reset on upstream correction
    walkover --> scheduled: Elimination cascade reset on upstream correction
```

> **Implementation Notes:**
> - Tournament status transitions are enforced in [permissions.py](../../app/core/permissions.py) (`ALLOWED_TOURNAMENT_TRANSITIONS`, `MANUAL_TOURNAMENT_TRANSITIONS`) and resolved after match updates by `resolve_tournament_status` in [\_match\_sync.py](../../app/application/use_cases/_match_sync.py).
> - Elimination result corrections and downstream cascade resets (including `finished -> in_progress` rollback) run atomically inside [correct\_match\_result.py](../../app/application/use_cases/correct_match_result.py).
