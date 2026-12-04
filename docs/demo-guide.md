# TourneyHub — Live Demo Walkthrough

Step-by-step guide for demonstrating the live production deployment on Render.

- **Live App:** https://tourneyhub-db5s.onrender.com
- **Swagger UI:** https://tourneyhub-db5s.onrender.com/docs
- **Health & Readiness Probes:** https://tourneyhub-db5s.onrender.com/health · https://tourneyhub-db5s.onrender.com/ready

> **Cold-Start Tip:** The service runs on Render's Free tier (`Oregon US West`). Open `/health` ~1 minute before starting your demo so the container wakes up (`~50s` after inactivity) and returns `{"status": "ok"}`.

---

## 1. Demo Accounts

Seeded idempotently by [seed_demo_data.py](../scripts/seed_demo_data.py) — password for all accounts: **`demo12345`**.

| Role | Email | Password | Demo Scope |
|---|---|---|---|
| **Spectator** | *(no login required)* | — | Public tournaments, brackets, standings, What-If (`<= 10,000` iters), CSV export |
| **Organizer** | `organizer@tourneyhub.dev` | `demo12345` | Create/manage tournaments, generate brackets, enter & correct results |
| **Captain 1** | `captain1@tourneyhub.dev` | `demo12345` | Register & manage own teams, run persisted Monte Carlo simulations |
| **Captain 2** | `captain2@tourneyhub.dev` | `demo12345` | Second captain account for multi-team registration demos |
| **Admin** | `admin@tourneyhub.dev` | `demo12345` | `/admin` user moderation console and cross-tenant overrides |

---

## 2. Seeded Demo Tournaments

| Tournament | Format | Status | State & Best Use in Demo |
|---|---|---|---|
| **Champions Spring League** | `round_robin` | `in_progress` | 4 teams (`Nova Falcons`, `Apex Wolves`, `Iron Titans`, `Pulse United`), 3 matches played — ideal for Standings, What-If / Monte Carlo & CSV export |
| **Baku Esports Cup 2026** | `single_elimination` | `in_progress` | 8 teams, 3 quarterfinals completed — ideal for knockout bracket tree, match result entry & correction |
| **Autumn Open Qualifiers** | `round_robin` | `registration` | 3 teams registered — ideal for Captain team registration and Organizer bracket generation |
| **Winter Invitational 2025** | `single_elimination` | `finished` | 4 teams, completed bracket — ideal for showing finished champion view |

---

## 3. Step-by-Step Walkthrough

### Step 1 — Spectator View (Unauthenticated)
1. Open https://tourneyhub-db5s.onrender.com without signing in.
2. Click **Champions Spring League** to show the live standings table and fixture list.
3. Open the **Simulation / What-If** panel, enter a hypothetical score for a remaining match, and run a read-only **What-If** forecast (`POST /api/v1/tournaments/{id}/simulation/what-if`) to show probability shifts without modifying database state.
4. Click **Export CSV** (`standings` or `matches`) to download a formula-safe CSV report (`GET /api/v1/tournaments/{id}/export`).

### Step 2 — Team Captain (`captain1@tourneyhub.dev`)
1. Sign in as `captain1@tourneyhub.dev` / `demo12345`.
2. Open **Autumn Open Qualifiers** (status `registration`) and register a 4th team.
3. Show that the registered team immediately appears in the participant roster.

### Step 3 — Organizer & Double Elimination (`organizer@tourneyhub.dev`)
1. Sign out and sign in as `organizer@tourneyhub.dev` / `demo12345`.
2. Create a 4-team **Double Elimination** tournament (or open **Baku Esports Cup 2026** / **Autumn Open Qualifiers**), open registration, register 4 teams, and click **Generate Bracket** to display the **Winners Bracket**, **Losers Bracket**, and **Grand Final**.
3. Enter a match score (`POST /api/v1/matches/{id}/result`) to watch winners advance and losers drop automatically.
4. Click **`Correct`** on a completed match (`PATCH /api/v1/matches/{id}/result`), provide a correction reason, and submit:
   - Optimistic locking (`matches.version`) prevents stale overwrites (`409 Conflict` on mismatch).
   - Downstream elimination slots cascade-reset and standings recalculate automatically.
5. Open the **Audit Log** tab (`GET /api/v1/tournaments/{id}/audit-log`) to show the persistent PostgreSQL event trail (`result_reported`, `result_corrected`).

### Step 4 — Admin Console (`admin@tourneyhub.dev`)
1. Sign in as `admin@tourneyhub.dev` / `demo12345` and navigate to **`/admin`**.
2. Show the platform user list (`GET /api/v1/admin/users`) and cross-tenant tournament/team moderation capabilities.

### Step 5 — Swagger UI & Health Probes
1. Open https://tourneyhub-db5s.onrender.com/docs to display the live OpenAPI v1 endpoints (`auth`, `tournaments`, `matches`, `simulations`).
2. Open https://tourneyhub-db5s.onrender.com/health (`{"status": "ok"}`) and `/ready` (`database: "up"`), matching the UptimeRobot monitor.

---

## 4. Quick Demo Checklist

- [ ] Wake Render by hitting `/health` (`200 OK`)
- [ ] **Spectator:** `Champions Spring League` → What-If simulation + CSV export
- [ ] **Organizer:** Double Elimination bracket → report score → **`Correct`** result → **Audit Log**
- [ ] **Admin:** `/admin` moderation view (`admin@tourneyhub.dev`)
- [ ] **API / Ops:** Swagger `/docs` + `/health` & `/ready`
