# TourneyHub — Sequence Diagram: Match Result Entry

Flow for `POST /api/v1/matches/{id}/result` with optimistic locking (`matches.version`), elimination progression, standings recalculation, and transactional audit logging.

```mermaid
sequenceDiagram
    autonumber
    actor UI as React UI
    participant API as matches.py
    participant UC as ReportMatchResultUseCase
    participant CMD as ReportResultCommand
    participant OBS as BracketProgressionObserver
    participant STD as StandingsService
    participant AUD as AuditLogRepository
    participant DB as PostgreSQL

    UI->>API: POST /api/v1/matches/{id}/result (scores, version)
    API->>UC: execute(match_id, payload, current_user)
    UC->>DB: Load match & tournament
    DB-->>UC: MatchModel, TournamentModel
    UC->>UC: Check RBAC (owner/admin) & status guards

    UC->>CMD: execute() via validate_and_apply_result_command
    CMD-->>UC: validated scores, status, winner_id, audit_logs

    UC->>DB: UPDATE matches SET ... version = version + 1 WHERE id = :id AND version = :expected

    alt Version mismatch (0 rows updated)
        DB-->>UC: 0 rows affected
        UC->>DB: ROLLBACK
        UC-->>API: HTTPException 409 Conflict
        API-->>UI: 409 Conflict ("Match was modified concurrently")
    else Version matched (1 row updated)
        DB-->>UC: Updated row (new version)
        UC->>DB: Load tournament rounds & matches

        opt Elimination format (single / double)
            UC->>OBS: notify_match_completed(source_entity)
            OBS-->>UC: Downstream winner/loser slots & bye advances
        end

        UC->>STD: sync_standings(..., commit=False)
        STD->>DB: Stage updated standings rows
        UC->>UC: resolve_tournament_status()
        UC->>AUD: record_many(tournament_id, "result_reported", audit_logs, commit=False)
        AUD->>DB: INSERT INTO audit_logs
        UC->>DB: COMMIT transaction
        DB-->>UC: Committed
        UC->>UC: Invalidate SimulationCache & record Prometheus metric
        UC-->>API: MatchResultResponse (match, tournament_status, audit_log)
        API-->>UI: 200 OK (MatchResultResponse)
    end
```
