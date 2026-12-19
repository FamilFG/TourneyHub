import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import AuditLogPanel from "../components/AuditLogPanel.jsx";
import { FormatBadge, StatusBadge } from "../components/Badges.jsx";
import BracketView from "../components/BracketView.jsx";
import {
  ArrowLeftIcon,
  DownloadIcon,
  EditIcon,
  LockIcon,
  PlayIcon,
  PrinterIcon,
  ShareIcon,
} from "../components/Icons.jsx";
import MatchResultModal from "../components/MatchResultModal.jsx";
import SimulationPanel from "../components/SimulationPanel.jsx";
import StandingsTable from "../components/StandingsTable.jsx";
import TeamsPanel from "../components/TeamsPanel.jsx";
import { useFeatures } from "../context/FeaturesContext.jsx";

const LIFECYCLE_STEPS = [
  { key: "draft", label: "01. Draft" },
  { key: "registration", label: "02. Registration" },
  { key: "in_progress", label: "03. Seeded / Live" },
  { key: "finished", label: "04. Finished" },
];

function stepState(stepKey, currentStatus) {
  if (currentStatus === "cancelled") return "";
  const order = { draft: 0, registration: 1, seeded: 2, in_progress: 2, finished: 3 };
  const idx = order[stepKey] ?? 0;
  const cur = order[currentStatus] ?? 0;
  if (idx < cur) return "done";
  if (idx === cur) return currentStatus === "finished" ? "done" : "current";
  return "";
}

function isByeMatch(match) {
  const hasHome = match.home_team_id !== null && match.home_team_id !== undefined;
  const hasAway = match.away_team_id !== null && match.away_team_id !== undefined;
  const hasWinner = match.winner_id !== null && match.winner_id !== undefined;
  const isSingleBye =
    hasHome !== hasAway &&
    (match.status === "completed" || match.status === "walkover") &&
    hasWinner;
  const isEmptyDoubleBye =
    !hasHome && !hasAway && match.status === "completed" && !hasWinner;
  return isSingleBye || isEmptyDoubleBye;
}

export default function TournamentDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const { features } = useFeatures();

  const [tournament, setTournament] = useState(null);
  const [teams, setTeams] = useState([]);
  const [bracket, setBracket] = useState(null);
  const [standings, setStandings] = useState([]);
  const [auditEntries, setAuditEntries] = useState([]);

  const [activeTab, setActiveTab] = useState("auto");
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [simRefreshKey, setSimRefreshKey] = useState(0);
  const [editingDetails, setEditingDetails] = useState(false);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [message, setMessage] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [t, tm] = await Promise.all([api.getTournament(id), api.listTeams(id)]);
      setTournament(t);
      setTeams(tm);
      setError("");

      const hasStarted = t.status !== "draft" && t.status !== "registration";

      if (hasStarted) {
        const [brRes, stRes, audRes] = await Promise.allSettled([
          api.getBracket(id),
          api.getStandings(id),
          api.getAuditLog(id),
        ]);
        setBracket(brRes.status === "fulfilled" ? brRes.value : null);
        setStandings(stRes.status === "fulfilled" ? stRes.value : []);
        setAuditEntries(audRes.status === "fulfilled" ? audRes.value : []);
      } else {
        setBracket(null);
        setStandings([]);
        setAuditEntries([]);
      }
    } catch (err) {
      setError(
        err.status === 403
          ? "This tournament is currently a private draft owned by another organizer."
          : err.message
      );
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (authLoading) return;
    setLoading(true);
    loadAll();
  }, [authLoading, user?.id, loadAll]);

  const resolvedTab = useMemo(() => {
    if (activeTab !== "auto") return activeTab;
    if (!tournament) return "teams";
    return tournament.status === "draft" || tournament.status === "registration"
      ? "teams"
      : "bracket";
  }, [activeTab, tournament]);

  const progress = useMemo(() => {
    if (!bracket?.rounds) return { total: 0, completed: 0, pct: 0 };
    const playableMatches = bracket.rounds
      .flatMap((r) => r.matches)
      .filter((m) => !isByeMatch(m));
    const total = playableMatches.length;
    const completed = playableMatches.filter(
      (m) => m.status === "completed" || m.status === "walkover"
    ).length;
    const pct = total > 0 ? Math.round((completed / total) * 100) : 0;
    return { total, completed, pct };
  }, [bracket]);

  async function runAction(action, successMessage) {
    setActionError("");
    setMessage("");
    try {
      await action();
      if (successMessage) setMessage(successMessage);
      await loadAll();
      setSimRefreshKey((k) => k + 1);
      return true;
    } catch (err) {
      setActionError(err.message);
      return false;
    }
  }

  async function handleExportCsv(resource) {
    setActionError("");
    try {
      await api.exportCsv(id, resource);
      setMessage(`Downloaded ${resource} CSV export.`);
    } catch (err) {
      setActionError(err.message);
    }
  }

  async function handleCopyShareLink() {
    setActionError("");
    try {
      await navigator.clipboard.writeText(window.location.href);
      setMessage(
        "Public link copied — spectators can open this tournament without signing in!"
      );
    } catch {
      setMessage(`Share URL: ${window.location.href}`);
    }
  }

  async function handleMatchResultSaved(resultResponse) {
    setSelectedMatch(null);
    const latestAudit =
      resultResponse?.audit_log?.length > 0
        ? ` — ${resultResponse.audit_log[resultResponse.audit_log.length - 1]}`
        : "";
    setMessage(`Match result saved${latestAudit}`);
    await loadAll();
    setSimRefreshKey((k) => k + 1);
  }

  async function handleReloadLatestMatch(matchId) {
    await loadAll();
    try {
      const freshBracket = await api.getBracket(id);
      const allMatches = freshBracket.rounds.flatMap((r) => r.matches);
      const freshMatch = allMatches.find((m) => m.id === matchId);
      if (freshMatch) setSelectedMatch(freshMatch);
    } catch {
      setSelectedMatch(null);
    }
  }

  if (loading) return <p className="muted">Loading tournament workspace...</p>;
  if (error || !tournament) {
    return (
      <div className="card">
        <Alert>{error || "Tournament not found."}</Alert>
        <Link to="/" className="btn btn-secondary btn-small">
          <ArrowLeftIcon size={13} />
          Back to tournaments
        </Link>
      </div>
    );
  }

  const isOwner = user && (user.role === "admin" || user.id === tournament.organizer_id);
  const status = tournament.status;
  const canCancel = status !== "finished" && status !== "cancelled";
  const canDelete = isOwner && (status === "draft" || status === "cancelled");
  const teamNames = Object.fromEntries(teams.map((t) => [t.id, t.name]));

  return (
    <>
      <Link
        to="/"
        className="muted small"
        style={{ display: "inline-flex", alignItems: "center", gap: 6 }}
      >
        <ArrowLeftIcon size={13} />
        Back to all tournaments
      </Link>

      <div className="page-header" style={{ marginTop: 10 }}>
        <div>
          <div className="badge-row">
            <StatusBadge status={status} />
            <FormatBadge format={tournament.format} />
            <span className="badge">ID #{tournament.id}</span>
          </div>
          <h1>{tournament.name}</h1>
          <p className="muted" style={{ margin: 0 }}>
            {tournament.description || "No description provided."}
          </p>
        </div>

        <div className="btn-row">
          {status === "draft" ? (
            <span className="badge">
              <LockIcon size={12} />
              Private Draft
            </span>
          ) : (
            <button
              type="button"
              className="btn btn-secondary btn-small"
              onClick={handleCopyShareLink}
            >
              <ShareIcon size={13} />
              Share Public Link
            </button>
          )}
          {bracket && features.csv_export && (
            <>
              <button
                type="button"
                className="btn btn-secondary btn-small"
                onClick={() => handleExportCsv("standings")}
              >
                <DownloadIcon size={13} />
                Standings CSV
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-small"
                onClick={() => handleExportCsv("matches")}
              >
                <DownloadIcon size={13} />
                Matches CSV
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-small"
                onClick={() => window.print()}
              >
                <PrinterIcon size={13} />
                Print / PDF
              </button>
            </>
          )}
        </div>
      </div>

      <div className="card">
        <div className="stepper">
          {LIFECYCLE_STEPS.map((step) => (
            <div key={step.key} className={`step-item ${stepState(step.key, status)}`}>
              <span>{step.label}</span>
            </div>
          ))}
        </div>

        {progress.total > 0 && (
          <div>
            <div
              className="small muted"
              style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}
            >
              <span>Tournament Completion</span>
              <span className="mono">
                {progress.completed} / {progress.total} matches ({progress.pct}%)
              </span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${progress.pct}%` }} />
            </div>
          </div>
        )}
      </div>

      <Alert type="error" onClose={() => setActionError("")}>
        {actionError}
      </Alert>
      <Alert type="success" onClose={() => setMessage("")}>
        {message}
      </Alert>

      {isOwner && (
        <div className="card">
          <div className="page-header" style={{ marginBottom: 0 }}>
            <div>
              <h3>Organizer Controls</h3>
              <div className="muted small">
                Manage lifecycle transitions and bracket generation
              </div>
            </div>
            <div className="btn-row">
              {status === "draft" && (
                <button
                  type="button"
                  className="btn"
                  onClick={() =>
                    runAction(
                      () => api.updateTournament(id, { status: "registration" }),
                      "Registration is now open!"
                    )
                  }
                >
                  Open Registration
                </button>
              )}
              {status === "registration" && (
                <button
                  type="button"
                  className="btn btn-emerald"
                  onClick={() =>
                    runAction(
                      () => api.generateBracket(id),
                      "Bracket generated! Matches and standings are ready."
                    ).then((ok) => {
                      if (ok) setActiveTab("bracket");
                    })
                  }
                >
                  <PlayIcon size={13} />
                  Generate Bracket ({teams.length} teams)
                </button>
              )}
              {canCancel && (
                <button
                  type="button"
                  className="btn btn-secondary btn-small"
                  onClick={() => {
                    if (!editingDetails) {
                      setEditName(tournament.name || "");
                      setEditDescription(tournament.description || "");
                    }
                    setEditingDetails((prev) => !prev);
                  }}
                >
                  <EditIcon size={12} />
                  {editingDetails ? "Close Editor" : "Edit Details"}
                </button>
              )}
              {canCancel && (
                <button
                  type="button"
                  className="btn btn-danger btn-small"
                  onClick={() => {
                    if (window.confirm("Cancel this tournament? This cannot be undone.")) {
                      runAction(() => api.cancelTournament(id), "Tournament cancelled.");
                    }
                  }}
                >
                  Cancel Tournament
                </button>
              )}
              {!canCancel && (
                <span className="muted small">
                  {status === "finished"
                    ? "Tournament finished — match scores can still be corrected below."
                    : "Tournament is cancelled (locked)."}
                </span>
              )}
              {canDelete && (
                <button
                  type="button"
                  className="btn btn-danger btn-small"
                  onClick={async () => {
                    if (!window.confirm("Permanently delete this tournament? This cannot be undone.")) {
                      return;
                    }
                    setActionError("");
                    try {
                      await api.deleteTournament(id);
                      navigate("/");
                    } catch (err) {
                      setActionError(err.message);
                    }
                  }}
                >
                  Delete Tournament
                </button>
              )}
            </div>
          </div>

          {editingDetails && canCancel && (
            <form
              className="form card-subtle"
              style={{ marginTop: 14 }}
              onSubmit={(e) => {
                e.preventDefault();
                const trimmedName = editName.trim();
                if (trimmedName.length < 3) {
                  setActionError("Tournament name must be at least 3 characters.");
                  return;
                }
                runAction(
                  () =>
                    api.updateTournament(id, {
                      name: trimmedName,
                      description: editDescription.trim() || null,
                    }),
                  "Tournament details updated."
                ).then((ok) => {
                  if (ok) setEditingDetails(false);
                });
              }}
            >
              <label>
                Tournament Name (min 3 characters)
                <input
                  name="tournament_name"
                  value={editName}
                  minLength={3}
                  maxLength={200}
                  onChange={(e) => setEditName(e.target.value)}
                  required
                />
              </label>
              <label>
                Description (optional)
                <textarea
                  name="tournament_description"
                  rows={2}
                  value={editDescription}
                  maxLength={2000}
                  onChange={(e) => setEditDescription(e.target.value)}
                />
              </label>
              <div className="btn-row" style={{ justifyContent: "flex-end" }}>
                <button
                  type="button"
                  className="btn btn-secondary btn-small"
                  onClick={() => setEditingDetails(false)}
                >
                  Cancel
                </button>
                <button type="submit" className="btn btn-small">
                  Save Details
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      <div className="tabs-bar" role="tablist">
        <button
          type="button"
          className={`tab-btn ${resolvedTab === "bracket" ? "active" : ""}`}
          onClick={() => setActiveTab("bracket")}
        >
          Bracket &amp; Matches{" "}
          {progress.total > 0 ? `(${progress.completed}/${progress.total})` : ""}
        </button>
        <button
          type="button"
          className={`tab-btn ${resolvedTab === "standings" ? "active" : ""}`}
          onClick={() => setActiveTab("standings")}
        >
          Standings
        </button>
        <button
          type="button"
          className={`tab-btn ${resolvedTab === "simulation" ? "active" : ""}`}
          onClick={() => setActiveTab("simulation")}
        >
          Monte Carlo &amp; What-If
        </button>
        <button
          type="button"
          className={`tab-btn ${resolvedTab === "teams" ? "active" : ""}`}
          onClick={() => setActiveTab("teams")}
        >
          Teams ({teams.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${resolvedTab === "audit" ? "active" : ""}`}
          onClick={() => setActiveTab("audit")}
        >
          Audit Log ({auditEntries.length})
        </button>
      </div>

      {resolvedTab === "bracket" && (
        <BracketView
          bracket={bracket}
          teams={teams}
          isOwner={Boolean(isOwner)}
          tournamentStatus={status}
          onSelectMatch={setSelectedMatch}
          onStartMatch={(match) =>
            runAction(
              () => api.startMatch(match.id),
              `Match #${match.id} is now LIVE.`
            )
          }
        />
      )}

      {resolvedTab === "standings" && (
        <StandingsTable
          standings={standings}
          csvExportEnabled={features.csv_export}
          onExportCsv={handleExportCsv}
        />
      )}

      {resolvedTab === "simulation" && (
        <SimulationPanel
          tournamentId={id}
          tournamentStatus={status}
          bracket={bracket}
          teams={teams}
          user={user}
          features={features}
          refreshKey={simRefreshKey}
        />
      )}

      {resolvedTab === "teams" && (
        <TeamsPanel
          tournamentId={id}
          organizerId={tournament.organizer_id}
          teams={teams}
          status={status}
          user={user}
          runAction={runAction}
        />
      )}

      {resolvedTab === "audit" && (
        <AuditLogPanel entries={auditEntries} onRefresh={loadAll} />
      )}

      {selectedMatch && (
        <MatchResultModal
          match={selectedMatch}
          format={tournament.format}
          teamNames={teamNames}
          onClose={() => setSelectedMatch(null)}
          onSuccess={handleMatchResultSaved}
          onReloadRequest={handleReloadLatestMatch}
        />
      )}
    </>
  );
}
