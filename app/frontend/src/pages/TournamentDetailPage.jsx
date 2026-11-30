import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { StatusBadge, FormatBadge } from "../components/Badges.jsx";

export default function TournamentDetailPage() {
  const { id } = useParams();
  const { user, loading: authLoading } = useAuth();
  const [tournament, setTournament] = useState(null);
  const [teams, setTeams] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [message, setMessage] = useState("");
  const [teamName, setTeamName] = useState("");
  const [editingTeamId, setEditingTeamId] = useState(null);
  const [editName, setEditName] = useState("");

  const load = useCallback(async () => {
    try {
      const [t, tm] = await Promise.all([api.getTournament(id), api.listTeams(id)]);
      setTournament(t);
      setTeams(tm);
      setError("");
    } catch (err) {
      setError(err.status === 403 ? "This tournament is private (draft)." : err.message);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (authLoading) return;
    setLoading(true);
    load();
  }, [authLoading, user?.id, load]);

  async function run(action, successMessage) {
    setActionError("");
    setMessage("");
    try {
      await action();
      if (successMessage) setMessage(successMessage);
      await load();
      return true;
    } catch (err) {
      setActionError(err.message);
      return false;
    }
  }

  if (loading) return <p className="muted">Loading...</p>;
  if (error) {
    return (
      <>
        <Alert>{error}</Alert>
        <Link to="/">← Back to tournaments</Link>
      </>
    );
  }

  const isOwner = user && (user.role === "admin" || user.id === tournament.organizer_id);
  const isCaptain = user && (user.role === "captain" || user.role === "admin");
  const status = tournament.status;
  const canCancel = status !== "finished" && status !== "cancelled";

  return (
    <>
      <Link to="/">← Back to tournaments</Link>
      <div className="page-header">
        <h1>{tournament.name}</h1>
        <div className="badge-row">
          <StatusBadge status={status} />
          <FormatBadge format={tournament.format} />
        </div>
      </div>
      <p className="muted">{tournament.description || "No description"}</p>

      <Alert>{actionError}</Alert>
      <Alert type="success">{message}</Alert>

      {isOwner && (
        <div className="card">
          <h3>Organizer controls</h3>
          <div className="btn-row">
            {status === "draft" && (
              <button
                className="btn"
                onClick={() =>
                  run(
                    () => api.updateTournament(id, { status: "registration" }),
                    "Registration is now open."
                  )
                }
              >
                Open Registration
              </button>
            )}
            {status === "registration" && (
              <button
                className="btn"
                onClick={() =>
                  run(() => api.generateBracket(id), "Bracket generated! The tournament is in progress.")
                }
              >
                Generate Bracket
              </button>
            )}
            {canCancel && (
              <button
                className="btn btn-danger"
                onClick={() => {
                  if (window.confirm("Cancel this tournament?")) {
                    run(() => api.cancelTournament(id), "Tournament cancelled.");
                  }
                }}
              >
                Cancel Tournament
              </button>
            )}
            {!canCancel && <span className="muted">No actions available.</span>}
          </div>
        </div>
      )}

      <div className="card">
        <h3>Teams ({teams.length})</h3>
        {teams.length === 0 && <p className="muted">No teams registered yet.</p>}
        <ul className="team-list">
          {teams.map((team) => {
            const canRename = user && (user.role === "admin" || user.id === team.captain_id);
            return (
              <li key={team.id}>
                {editingTeamId === team.id ? (
                  <form
                    className="inline-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      run(() => api.renameTeam(team.id, editName), "Team renamed.").then((ok) => {
                        if (ok) setEditingTeamId(null);
                      });
                    }}
                  >
                    <input value={editName} minLength={2} onChange={(e) => setEditName(e.target.value)} required />
                    <button className="btn">Save</button>
                    <button type="button" className="btn btn-secondary" onClick={() => setEditingTeamId(null)}>
                      Cancel
                    </button>
                  </form>
                ) : (
                  <>
                    <span>{team.name}</span>
                    {canRename && (
                      <button
                        className="btn btn-secondary btn-small"
                        onClick={() => {
                          setEditingTeamId(team.id);
                          setEditName(team.name);
                        }}
                      >
                        Rename
                      </button>
                    )}
                  </>
                )}
              </li>
            );
          })}
        </ul>

        {isCaptain && status === "registration" && (
          <form
            className="inline-form"
            onSubmit={(e) => {
              e.preventDefault();
              run(() => api.registerTeam(id, teamName), "Team registered!").then((ok) => {
                if (ok) setTeamName("");
              });
            }}
          >
            <input
              placeholder="New team name"
              value={teamName}
              minLength={2}
              onChange={(e) => setTeamName(e.target.value)}
              required
            />
            <button className="btn">Register Team</button>
          </form>
        )}
        {!user && status === "registration" && (
          <p className="muted">
            <Link to="/login">Log in</Link> as a captain to register a team.
          </p>
        )}
        {user && !isCaptain && status === "registration" && (
          <p className="muted">Only captains can register teams.</p>
        )}
      </div>

      {(status === "in_progress" || status === "finished") && (
        <div className="card">
          <p className="muted">Bracket, schedule and standings will appear here (next step).</p>
        </div>
      )}
    </>
  );
}