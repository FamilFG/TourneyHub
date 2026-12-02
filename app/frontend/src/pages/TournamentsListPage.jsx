import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { FormatBadge, StatusBadge } from "../components/Badges.jsx";
import { ArrowRightIcon, PlusIcon, ShieldIcon } from "../components/Icons.jsx";

const STATUS_PILLS = [
  { value: "", label: "All" },
  { value: "registration", label: "Registration" },
  { value: "seeded", label: "Seeded" },
  { value: "in_progress", label: "In Progress" },
  { value: "finished", label: "Finished" },
  { value: "draft", label: "Draft" },
  { value: "cancelled", label: "Cancelled" },
];

export default function TournamentsListPage() {
  const { user, loading: authLoading } = useAuth();
  const [tournaments, setTournaments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [formatFilter, setFormatFilter] = useState("");
  const [showGuide, setShowGuide] = useState(false);

  useEffect(() => {
    if (authLoading) return;
    setLoading(true);
    setError("");
    api
      .listTournaments()
      .then((data) => {
        setTournaments(data);
        if (data.length === 0) setShowGuide(true);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [authLoading, user?.id]);

  const canCreate = user && (user.role === "organizer" || user.role === "admin");

  const visible = tournaments.filter((t) => {
    const query = search.trim().toLowerCase();
    const matchesText =
      !query ||
      t.name.toLowerCase().includes(query) ||
      (t.description ?? "").toLowerCase().includes(query);
    const matchesStatus = !statusFilter || t.status === statusFilter;
    const matchesFormat = !formatFilter || t.format === formatFilter;
    return matchesText && matchesStatus && matchesFormat;
  });

  const stats = {
    total: tournaments.length,
    registration: tournaments.filter((t) => t.status === "registration").length,
    live: tournaments.filter((t) => t.status === "in_progress" || t.status === "seeded").length,
    finished: tournaments.filter((t) => t.status === "finished").length,
  };

  return (
    <>
      <section className="broadcast-header">
        <div>
          <div className="eyebrow">
            <ShieldIcon size={12} />
            Live Competition Hub
          </div>
          <h1 className="broadcast-title">Tournaments &amp; Brackets</h1>
          <p className="broadcast-subtitle">
            Orchestrate Round Robin, Single &amp; Double Elimination competitions with
            deterministic tie-breakers, persistent audit logs, CSV exports, and
            live Monte Carlo What-If analysis.
          </p>
          <div className="btn-row">
            {canCreate ? (
              <Link to="/tournaments/new" className="btn">
                <PlusIcon size={14} />
                Create Tournament
              </Link>
            ) : !user ? (
              <Link to="/register" className="btn">
                Register as Organizer / Captain
              </Link>
            ) : null}
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setShowGuide((prev) => !prev)}
            >
              {showGuide ? "Hide Workflow Guide" : "How It Works"}
            </button>
          </div>
        </div>

        <div className="telemetry-strip">
          <div className="telemetry-cell">
            <span className="telemetry-label">Total</span>
            <span className="telemetry-value">{stats.total}</span>
          </div>
          <div className="telemetry-cell">
            <span className="telemetry-label">Open Reg</span>
            <span className="telemetry-value" style={{ color: "var(--blue)" }}>
              {stats.registration}
            </span>
          </div>
          <div className="telemetry-cell">
            <span className="telemetry-label">Active</span>
            <span className="telemetry-value" style={{ color: "var(--accent)" }}>
              {stats.live}
            </span>
          </div>
          <div className="telemetry-cell">
            <span className="telemetry-label">Finished</span>
            <span className="telemetry-value" style={{ color: "var(--emerald)" }}>
              {stats.finished}
            </span>
          </div>
        </div>
      </section>

      {showGuide && (
        <section className="card">
          <div className="page-header" style={{ marginBottom: 12 }}>
            <div>
              <h3>How TourneyHub Works</h3>
              <div className="muted small">
                Four roles collaborate across a tournament lifecycle — Spectators browse freely with no login required
              </div>
            </div>
          </div>
          <div className="guide-grid">
            <div className="guide-step">
              <div className="guide-num">01 · ORGANIZER</div>
              <strong>Run Competitions</strong>
              <div className="muted small" style={{ marginTop: 4 }}>
                Create tournaments, open team registration, generate brackets, and enter or correct match scores.
              </div>
            </div>
            <div className="guide-step">
              <div className="guide-num">02 · TEAM CAPTAIN</div>
              <strong>Manage Rosters</strong>
              <div className="muted small" style={{ marginTop: 4 }}>
                Register teams into open events and update team details while registration is open.
              </div>
            </div>
            <div className="guide-step">
              <div className="guide-num">03 · SPECTATOR (NO LOGIN)</div>
              <strong>Follow &amp; Simulate</strong>
              <div className="muted small" style={{ marginTop: 4 }}>
                Browse public brackets, live standings, CSV exports, and run read-only What-If odds immediately.
              </div>
            </div>
            <div className="guide-step">
              <div className="guide-num">04 · ADMIN</div>
              <strong>Platform Oversight</strong>
              <div className="muted small" style={{ marginTop: 4 }}>
                Moderate registered accounts, inspect drafts, and step in across any tournament via the Admin console.
              </div>
            </div>
          </div>
        </section>
      )}

      <div className="toolbar">
        <div className="filter-pills">
          {STATUS_PILLS.map((pill) => (
            <button
              key={pill.value || "all"}
              type="button"
              className={`pill-btn ${statusFilter === pill.value ? "active" : ""}`}
              onClick={() => setStatusFilter(pill.value)}
            >
              {pill.label}
            </button>
          ))}
        </div>

        <div className="filters-inputs">
          <input
            name="search"
            aria-label="Search tournaments"
            placeholder="Search tournaments..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select
            name="format"
            aria-label="Filter by tournament format"
            value={formatFilter}
            onChange={(e) => setFormatFilter(e.target.value)}
          >
            <option value="">All formats</option>
            <option value="round_robin">Round Robin</option>
            <option value="single_elimination">Single Elimination</option>
            <option value="double_elimination">Double Elimination</option>
          </select>
        </div>
      </div>

      <Alert>{error}</Alert>
      {loading && <p className="muted">Loading tournaments...</p>}
      {!loading && !error && visible.length === 0 && (
        <div className="card center-text">
          <h3 style={{ marginTop: 0 }}>No tournaments match your filter</h3>
          <p className="muted">
            {tournaments.length === 0
              ? "No public tournaments yet. Run `python scripts/seed_demo_data.py` to populate sample tournaments or create one as an Organizer."
              : "Try clearing your search or status filter."}
          </p>
        </div>
      )}

      <div className="grid">
        {visible.map((t) => (
          <Link
            key={t.id}
            to={`/tournaments/${t.id}`}
            className={`card tournament-card accent-${t.status}`}
          >
            <div>
              <div className="badge-row">
                <StatusBadge status={t.status} />
                <FormatBadge format={t.format} />
              </div>
              <h3>{t.name}</h3>
              <p className="muted small" style={{ margin: 0, lineHeight: 1.55 }}>
                {t.description || "No description provided."}
              </p>
            </div>
            <div className="tournament-card-footer">
              <span>
                #{t.id} · {new Date(t.created_at).toLocaleDateString()}
              </span>
              <span className="card-arrow">
                Open <ArrowRightIcon size={13} />
              </span>
            </div>
          </Link>
        ))}
      </div>
    </>
  );
}
