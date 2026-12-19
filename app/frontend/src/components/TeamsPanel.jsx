import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { EditIcon, PlusIcon, TeamMonogram } from "./Icons.jsx";

export default function TeamsPanel({
  tournamentId,
  organizerId,
  teams,
  status,
  user,
  runAction,
}) {
  const [teamName, setTeamName] = useState("");
  const [editingTeamId, setEditingTeamId] = useState(null);
  const [editName, setEditName] = useState("");

  const isCaptain = user && (user.role === "captain" || user.role === "admin");

  return (
    <div className="card">
      <div className="page-header" style={{ marginBottom: 12 }}>
        <div>
          <h3>Registered Teams ({teams.length})</h3>
          <div className="muted small">
            Minimum 2 teams required before generating a schedule or bracket
          </div>
        </div>
      </div>

      {teams.length === 0 ? (
        <p className="muted">No teams registered in this tournament yet.</p>
      ) : (
        <div className="teams-grid">
          {teams.map((team) => {
            const canRename =
              user &&
              (user.role === "admin" || user.id === team.captain_id) &&
              status !== "finished" &&
              status !== "cancelled";
            const canWithdraw =
              user &&
              status === "registration" &&
              (user.role === "admin" ||
                user.id === team.captain_id ||
                user.id === organizerId);
            return (
              <div key={team.id} className="team-card">
                <div className="team-card-head">
                  <TeamMonogram name={team.name} size="md" />
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div
                      style={{
                        fontWeight: 700,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {team.name}
                    </div>
                    <div className="muted small mono">
                      Team #{team.id} · Captain #{team.captain_id}
                    </div>
                  </div>
                </div>

                {editingTeamId === team.id ? (
                  <form
                    className="inline-form"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const trimmed = editName.trim();
                      if (trimmed.length < 2) return;
                      runAction(
                        () => api.renameTeam(team.id, trimmed),
                        "Team renamed."
                      ).then((ok) => {
                        if (ok) setEditingTeamId(null);
                      });
                    }}
                  >
                    <input
                      name="edit_team_name"
                      aria-label="Edit team name"
                      value={editName}
                      minLength={2}
                      maxLength={100}
                      onChange={(e) => setEditName(e.target.value)}
                      required
                      style={{ flex: 1, minWidth: 110 }}
                    />
                    <button type="submit" className="btn btn-small">
                      Save
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary btn-small"
                      onClick={() => setEditingTeamId(null)}
                    >
                      Cancel
                    </button>
                  </form>
                ) : (
                  (canRename || canWithdraw) && (
                    <div className="btn-row">
                      {canRename && (
                        <button
                          type="button"
                          className="btn btn-secondary btn-small"
                          onClick={() => {
                            setEditingTeamId(team.id);
                            setEditName(team.name);
                          }}
                        >
                          <EditIcon size={12} />
                          Rename Team
                        </button>
                      )}
                      {canWithdraw && (
                        <button
                          type="button"
                          className="btn btn-danger btn-small"
                          onClick={() => {
                            if (
                              !window.confirm(
                                `Withdraw "${team.name}" from this tournament?`
                              )
                            ) {
                              return;
                            }
                            runAction(
                              () => api.withdrawTeam(tournamentId, team.id),
                              `Team "${team.name}" withdrawn.`
                            );
                          }}
                        >
                          Withdraw
                        </button>
                      )}
                    </div>
                  )
                )}
              </div>
            );
          })}
        </div>
      )}

      {status === "registration" && (
        <div className="card-subtle">
          {isCaptain ? (
            <form
              className="inline-form"
              onSubmit={(e) => {
                e.preventDefault();
                const trimmed = teamName.trim();
                if (trimmed.length < 2) return;
                runAction(
                  () => api.registerTeam(tournamentId, trimmed),
                  "Team registered!"
                ).then((ok) => {
                  if (ok) setTeamName("");
                });
              }}
            >
              <input
                name="team_name"
                aria-label="New team name"
                placeholder="Enter new team name (min 2 chars)"
                value={teamName}
                minLength={2}
                maxLength={100}
                onChange={(e) => setTeamName(e.target.value)}
                required
                style={{ flex: 1, minWidth: 220 }}
              />
              <button type="submit" className="btn">
                <PlusIcon size={14} />
                Register Team
              </button>
            </form>
          ) : !user ? (
            <p className="muted small" style={{ margin: 0 }}>
              <Link to="/login">Log in</Link> as a Team Captain to register your roster.
            </p>
          ) : (
            <p className="muted small" style={{ margin: 0 }}>
              Only Team Captains or Admins can register teams.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
