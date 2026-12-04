# TourneyHub — Use Case Diagram

```mermaid
flowchart LR
    SPEC["Spectator (Unauthenticated)"]
    CAPT["Captain"]
    ORG["Organizer"]
    ADMIN["Admin"]

    subgraph system["TourneyHub Platform"]
        UC_BROWSE(["Browse Public Tournaments & Brackets"])
        UC_STAND(["View Standings & Audit Log"])
        UC_WHATIF(["Run Read-Only What-If Simulation"])
        UC_CSV(["Export CSV (Standings / Matches)"])

        UC_TEAM(["Register & Manage Own Teams"])
        UC_SIM(["Run Persisted Monte Carlo Simulation"])

        UC_TOURN(["Create / Update / Cancel Own Tournaments"])
        UC_GEN(["Open Registration & Generate Bracket"])
        UC_RES(["Report & Correct Match Results (Optimistic Lock)"])

        UC_MOD(["Moderate Users (GET /api/v1/admin/users)"])
        UC_OVER(["Override Any Tournament / Team / Result"])
    end

    SPEC --> UC_BROWSE
    SPEC --> UC_STAND
    SPEC --> UC_WHATIF
    SPEC --> UC_CSV

    CAPT --> UC_BROWSE
    CAPT --> UC_STAND
    CAPT --> UC_WHATIF
    CAPT --> UC_CSV
    CAPT --> UC_TEAM
    CAPT --> UC_SIM

    ORG --> UC_BROWSE
    ORG --> UC_STAND
    ORG --> UC_WHATIF
    ORG --> UC_CSV
    ORG --> UC_TOURN
    ORG --> UC_GEN
    ORG --> UC_RES
    ORG --> UC_SIM

    ADMIN --> UC_BROWSE
    ADMIN --> UC_STAND
    ADMIN --> UC_WHATIF
    ADMIN --> UC_CSV
    ADMIN --> UC_SIM
    ADMIN --> UC_MOD
    ADMIN --> UC_OVER
```

## Actor Summary

| Actor | Auth Scope | Core Actions |
|---|---|---|
| **Spectator** | Unauthenticated (`OptionalCurrentUser -> None`) | Browse public (non-`draft`) tournaments, brackets, standings, and audit logs; run What-If (`<= 10,000` iterations); export CSV. |
| **Captain** | Authenticated (`captain`) | All Spectator actions, plus register/manage own teams (`teams`) and run persisted Monte Carlo simulations (`POST /simulation`). |
| **Organizer** | Authenticated (`organizer`) | All Spectator actions, plus create/manage own tournaments, open registration, generate brackets, report/correct results, and run persisted simulations. |
| **Admin** | Authenticated (`admin`) | Platform-wide moderation (`GET /api/v1/admin/users`) and cross-tenant override over any tournament (including `draft`), team, or match result. |
