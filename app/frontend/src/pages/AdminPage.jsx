import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { FormatBadge, RoleBadge, StatusBadge } from "../components/Badges.jsx";
import { ArrowRightIcon, ShieldIcon } from "../components/Icons.jsx";

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [users, setUsers] = useState([]);
  const [tournaments, setTournaments] = useState([]);
  const [userSearch, setUserSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [tournamentSearch, setTournamentSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (authLoading) return;
    if (!user || user.role !== "admin") {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    Promise.all([api.listAdminUsers(), api.listTournaments()])
      .then(([u, t]) => {
        setUsers(u);
        setTournaments(t);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [authLoading, user]);

  const filteredUsers = users.filter((u) => {
    const query = userSearch.trim().toLowerCase();
    const idQuery = query.replace(/^#/, "");
    const matchesSearch =
      !query ||
      u.email.toLowerCase().includes(query) ||
      (idQuery && String(u.id).includes(idQuery));
    const matchesRole = !roleFilter || u.role === roleFilter;
    return matchesSearch && matchesRole;
  });

  const filteredTournaments = tournaments.filter((t) => {
    const query = tournamentSearch.trim().toLowerCase();
    const matchesSearch =
      !query ||
      t.name.toLowerCase().includes(query) ||
      String(t.id).includes(query);
    const matchesStatus = !statusFilter || t.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  if (authLoading || loading) {
    return <p className="muted">Loading admin workspace...</p>;
  }

  if (!user || user.role !== "admin") {
    return (
      <div className="card narrow center-text">
        <h2>Admin Access Required</h2>
        <p className="muted">
          This moderation panel is restricted to platform administrators.{" "}
          <Link to="/login">Sign in as Admin</Link> or{" "}
          <Link to="/">browse public tournaments</Link>.
        </p>
      </div>
    );
  }

  return (
    <>
      <section className="broadcast-header">
        <div>
          <div className="eyebrow">
            <ShieldIcon size={12} />
            Platform Governance
          </div>
          <h1 className="broadcast-title">Admin Console</h1>
          <p className="broadcast-subtitle" style={{ marginBottom: 0 }}>
            Inspect all registered platform accounts and moderate every tournament, including private organizer drafts.
          </p>
        </div>

        <div className="telemetry-strip">
          <div className="telemetry-cell">
            <span className="telemetry-label">Users</span>
            <span className="telemetry-value">{users.length}</span>
          </div>
          <div className="telemetry-cell">
            <span className="telemetry-label">Organizers</span>
            <span className="telemetry-value" style={{ color: "var(--blue)" }}>
              {users.filter((u) => u.role === "organizer").length}
            </span>
          </div>
          <div className="telemetry-cell">
            <span className="telemetry-label">Captains</span>
            <span className="telemetry-value" style={{ color: "var(--emerald)" }}>
              {users.filter((u) => u.role === "captain").length}
            </span>
          </div>
          <div className="telemetry-cell">
            <span className="telemetry-label">Events</span>
            <span className="telemetry-value" style={{ color: "var(--accent)" }}>
              {tournaments.length}
            </span>
          </div>
        </div>
      </section>

      <Alert>{error}</Alert>

      <div className="two-col">
        <div className="card">
          <h3 style={{ marginTop: 0, textTransform: "uppercase" }}>
            Users Directory ({filteredUsers.length} / {users.length})
          </h3>
          <div className="filters-inputs">
            <input
              name="user_search"
              aria-label="Search users by email or ID"
              placeholder="Search email or #id..."
              value={userSearch}
              onChange={(e) => setUserSearch(e.target.value)}
            />
            <select
              name="user_role_filter"
              aria-label="Filter users by role"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
            >
              <option value="">All roles</option>
              <option value="organizer">Organizer</option>
              <option value="captain">Captain</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          {filteredUsers.length === 0 ? (
            <p className="muted">No users match your filters.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Created</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredUsers.map((u) => (
                    <tr key={u.id}>
                      <td className="mono">#{u.id}</td>
                      <td>{u.email}</td>
                      <td>
                        <RoleBadge role={u.role} />
                      </td>
                      <td className="muted small mono">
                        {new Date(u.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0, textTransform: "uppercase" }}>
            Tournaments Moderation ({filteredTournaments.length} / {tournaments.length})
          </h3>
          <div className="filters-inputs">
            <input
              name="admin_tournament_search"
              aria-label="Search tournaments"
              placeholder="Search tournament..."
              value={tournamentSearch}
              onChange={(e) => setTournamentSearch(e.target.value)}
            />
            <select
              name="admin_tournament_status"
              aria-label="Filter tournaments by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              <option value="draft">Draft</option>
              <option value="registration">Registration</option>
              <option value="seeded">Seeded</option>
              <option value="in_progress">In Progress</option>
              <option value="finished">Finished</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>
          {filteredTournaments.length === 0 ? (
            <p className="muted">No tournaments match your filters.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Format</th>
                    <th>Status</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {filteredTournaments.map((t) => (
                    <tr key={t.id}>
                      <td className="mono">#{t.id}</td>
                      <td>
                        <strong>{t.name}</strong>
                      </td>
                      <td>
                        <FormatBadge format={t.format} />
                      </td>
                      <td>
                        <StatusBadge status={t.status} />
                      </td>
                      <td>
                        <Link
                          to={`/tournaments/${t.id}`}
                          className="btn btn-secondary btn-small"
                        >
                          Manage <ArrowRightIcon size={12} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
