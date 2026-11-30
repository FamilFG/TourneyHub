import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { StatusBadge, FormatBadge } from "../components/Badges.jsx";

const STATUSES = ["draft", "registration", "seeded", "in_progress", "finished", "cancelled"];

export default function TournamentsListPage() {
  const { user, loading: authLoading } = useAuth();
  const [tournaments, setTournaments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  // Reload when login state changes (organizers also see their own drafts).
  useEffect(() => {
    if (authLoading) return;
    setLoading(true);
    setError("");
    api
      .listTournaments()
      .then(setTournaments)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [authLoading, user?.id]);

  const canCreate = user && (user.role === "organizer" || user.role === "admin");

  const visible = tournaments.filter(
    (t) =>
      t.name.toLowerCase().includes(search.toLowerCase()) &&
      (!statusFilter || t.status === statusFilter)
  );

  return (
    <>
      <div className="page-header">
        <h1>Tournaments</h1>
        {canCreate && (
          <Link to="/tournaments/new" className="btn">+ Create Tournament</Link>
        )}
      </div>

      <div className="filters">
        <input
          placeholder="Search by name..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{s.replace("_", " ")}</option>
          ))}
        </select>
      </div>

      <Alert>{error}</Alert>
      {loading && <p className="muted">Loading tournaments...</p>}
      {!loading && !error && visible.length === 0 && (
        <p className="muted">No tournaments found.</p>
      )}

      <div className="grid">
        {visible.map((t) => (
          <Link key={t.id} to={`/tournaments/${t.id}`} className="card tournament-card">
            <h3>{t.name}</h3>
            <p className="muted">{t.description || "No description"}</p>
            <div className="badge-row">
              <StatusBadge status={t.status} />
              <FormatBadge format={t.format} />
            </div>
          </Link>
        ))}
      </div>
    </>
  );
}
