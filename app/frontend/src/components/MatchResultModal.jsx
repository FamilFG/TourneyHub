import { useEffect, useState } from "react";
import { api } from "../api/client.js";
import Alert from "./Alert.jsx";
import { RefreshIcon, XIcon } from "./Icons.jsx";

export default function MatchResultModal({
  match,
  format,
  teamNames,
  onClose,
  onSuccess,
  onReloadRequest,
}) {
  const isCorrection = match.status === "completed" || match.status === "walkover";
  const homeName = teamNames[match.home_team_id] ?? `Team #${match.home_team_id}`;
  const awayName = teamNames[match.away_team_id] ?? `Team #${match.away_team_id}`;

  const [homeScore, setHomeScore] = useState(
    match.home_score !== null && match.home_score !== undefined
      ? String(match.home_score)
      : "0"
  );
  const [awayScore, setAwayScore] = useState(
    match.away_score !== null && match.away_score !== undefined
      ? String(match.away_score)
      : "0"
  );
  const [resultStatus, setResultStatus] = useState(
    match.status === "walkover" ? "walkover" : "completed"
  );
  const [winnerId, setWinnerId] = useState(
    match.winner_id ? String(match.winner_id) : String(match.home_team_id)
  );
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [conflictError, setConflictError] = useState(false);

  useEffect(() => {
    setHomeScore(
      match.home_score !== null && match.home_score !== undefined
        ? String(match.home_score)
        : "0"
    );
    setAwayScore(
      match.away_score !== null && match.away_score !== undefined
        ? String(match.away_score)
        : "0"
    );
    setResultStatus(match.status === "walkover" ? "walkover" : "completed");
    setWinnerId(match.winner_id ? String(match.winner_id) : String(match.home_team_id));
    setReason("");
    setError("");
    setConflictError(false);
  }, [match]);

  const isElimination =
    format === "single_elimination" || format === "double_elimination";

  function syncWalkoverScores(selectedWinnerId) {
    const parsedHome = Number.parseInt(homeScore, 10);
    const parsedAway = Number.parseInt(awayScore, 10);
    const bothZero =
      (Number.isNaN(parsedHome) || parsedHome === 0) &&
      (Number.isNaN(parsedAway) || parsedAway === 0);
    const homeSelected = Number(selectedWinnerId) === match.home_team_id;
    const contradicts =
      !Number.isNaN(parsedHome) &&
      !Number.isNaN(parsedAway) &&
      ((homeSelected && parsedHome < parsedAway) ||
        (!homeSelected && parsedAway < parsedHome));
    if (bothZero || contradicts) {
      if (homeSelected) {
        setHomeScore("3");
        setAwayScore("0");
      } else {
        setHomeScore("0");
        setAwayScore("3");
      }
    }
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setConflictError(false);

    const parsedHome = Number.parseInt(homeScore, 10);
    const parsedAway = Number.parseInt(awayScore, 10);
    if (Number.isNaN(parsedHome) || Number.isNaN(parsedAway) || parsedHome < 0 || parsedAway < 0) {
      setError("Scores must be non-negative integers.");
      return;
    }

    if (resultStatus === "completed" && isElimination && parsedHome === parsedAway) {
      setError("Draws are not permitted in elimination formats.");
      return;
    }

    const chosenWinnerId = Number(winnerId);
    if (resultStatus === "walkover") {
      const winnerIsHome = chosenWinnerId === match.home_team_id;
      const contradicts =
        (winnerIsHome && parsedHome < parsedAway) ||
        (!winnerIsHome && parsedAway < parsedHome);
      if (contradicts) {
        setError("Walkover winner cannot have a lower score than the opponent.");
        return;
      }
    }

    const payload = {
      home_score: parsedHome,
      away_score: parsedAway,
      status: resultStatus,
      winner_id: resultStatus === "walkover" ? chosenWinnerId : null,
      version: match.version,
    };

    if (isCorrection) {
      if (reason.trim().length < 3) {
        setError("Please enter a correction reason (at least 3 characters).");
        return;
      }
      payload.reason = reason.trim();
    }

    setBusy(true);
    try {
      const response = isCorrection
        ? await api.correctMatchResult(match.id, payload)
        : await api.reportMatchResult(match.id, payload);
      await onSuccess(response);
    } catch (err) {
      if (err.status === 409) {
        setConflictError(true);
      }
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h3>{isCorrection ? "Correct Match Result" : "Report Match Result"}</h3>
            <div className="muted small mono">
              Match #{match.id} · Version v{match.version}
            </div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-small"
            onClick={onClose}
            aria-label="Close modal"
          >
            <XIcon size={13} />
          </button>
        </div>

        <Alert>{error}</Alert>
        {conflictError && onReloadRequest && (
          <div style={{ marginBottom: 12 }}>
            <button
              type="button"
              className="btn btn-secondary btn-small"
              onClick={() => onReloadRequest(match.id)}
            >
              <RefreshIcon size={13} />
              Reload Latest Match Version
            </button>
          </div>
        )}

        {isCorrection && isElimination && (
          <Alert type="warning">
            Correcting an elimination match resets downstream rounds that depended on
            the previous winner and records the change in the audit log.
          </Alert>
        )}

        <form onSubmit={handleSubmit} className="form">
          <div className="choice-grid">
            <button
              type="button"
              className={`choice-card ${resultStatus === "completed" ? "selected" : ""}`}
              onClick={() => setResultStatus("completed")}
            >
              <strong>Final Score</strong>
              <div className="muted small">Played to completion</div>
            </button>
            <button
              type="button"
              className={`choice-card ${resultStatus === "walkover" ? "selected" : ""}`}
              onClick={() => {
                setResultStatus("walkover");
                syncWalkoverScores(winnerId);
              }}
            >
              <strong>Walkover (Forfeit)</strong>
              <div className="muted small">Award win explicitly</div>
            </button>
          </div>

          <div className="score-inputs">
            <label>
              <span>{homeName} (Home)</span>
              <input
                type="number"
                name="home_score"
                min={0}
                value={homeScore}
                onChange={(e) => setHomeScore(e.target.value)}
                required
              />
            </label>
            <div className="score-vs">VS</div>
            <label>
              <span>{awayName} (Away)</span>
              <input
                type="number"
                name="away_score"
                min={0}
                value={awayScore}
                onChange={(e) => setAwayScore(e.target.value)}
                required
              />
            </label>
          </div>

          {resultStatus === "walkover" && (
            <label>
              Walkover Winner
              <select
                name="winner_id"
                value={winnerId}
                onChange={(e) => {
                  const nextId = e.target.value;
                  setWinnerId(nextId);
                  syncWalkoverScores(nextId);
                }}
              >
                <option value={match.home_team_id}>{homeName}</option>
                <option value={match.away_team_id}>{awayName}</option>
              </select>
            </label>
          )}

          {isElimination && resultStatus === "completed" && (
            <div className="muted small">
              Draws are not permitted in elimination formats.
            </div>
          )}

          {isCorrection && (
            <label>
              Correction Reason (required)
              <input
                name="reason"
                placeholder="e.g. Official referee score review"
                minLength={3}
                maxLength={500}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                required
              />
            </label>
          )}

          <div className="btn-row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn" disabled={busy}>
              {busy
                ? "Saving..."
                : isCorrection
                ? "Save Correction"
                : "Submit Result"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
