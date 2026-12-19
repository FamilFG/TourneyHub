import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import Alert from "./Alert.jsx";
import { DeltaBadge } from "./Badges.jsx";
import {
  ActivityIcon,
  DownloadIcon,
  PlayIcon,
  SlidersIcon,
  TeamMonogram,
} from "./Icons.jsx";

const PALETTE = [
  "#FF5500",
  "#38BDF8",
  "#22C55E",
  "#F59E0B",
  "#A855F7",
  "#EC4899",
  "#14B8A6",
  "#EAB308",
];

function ProbabilityHistoryChart({ history, probabilities }) {
  if (!history || history.length === 0 || !probabilities || probabilities.length === 0) {
    return null;
  }

  const width = 760;
  const height = 230;
  const padL = 42;
  const padR = 20;
  const padT = 18;
  const padB = 34;
  const innerW = width - padL - padR;
  const innerH = height - padT - padB;

  const teams = probabilities.slice(0, 8);
  const count = history.length;

  const xFor = (idx) =>
    count === 1 ? padL + innerW / 2 : padL + (idx / (count - 1)) * innerW;
  const yFor = (pct) => padT + innerH - (Math.max(0, Math.min(100, pct)) / 100) * innerH;

  return (
    <div className="card-subtle" style={{ marginTop: 18 }}>
      <h4 style={{ margin: "0 0 4px", textTransform: "uppercase", fontSize: "1rem" }}>
        Win-Probability Progression
      </h4>
      <div className="muted small">
        Snapshot checkpoints captured across simulation runs ({count} point{count > 1 ? "s" : ""})
      </div>
      <div className="chart-wrap">
        <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", maxWidth: width, height: "auto" }}>
          {[0, 25, 50, 75, 100].map((tick) => {
            const y = yFor(tick);
            return (
              <g key={tick}>
                <line
                  x1={padL}
                  y1={y}
                  x2={width - padR}
                  y2={y}
                  stroke="rgba(148,163,184,0.22)"
                  strokeDasharray="4 4"
                />
                <text
                  x={padL - 8}
                  y={y + 4}
                  textAnchor="end"
                  fill="currentColor"
                  opacity="0.65"
                  fontSize="11"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {tick}%
                </text>
              </g>
            );
          })}

          {history.map((point, idx) => (
            <text
              key={`${point.completed_matches}-${idx}`}
              x={xFor(idx)}
              y={height - 10}
              textAnchor="middle"
              fill="currentColor"
              opacity="0.65"
              fontSize="11"
              fontFamily="JetBrains Mono, monospace"
            >
              {point.label}
            </text>
          ))}

          {teams.map((team, tIdx) => {
            const color = PALETTE[tIdx % PALETTE.length];
            const pts = history
              .map((h, idx) => {
                const val = Number(
                  h.probabilities?.[team.team_id] ??
                    h.probabilities?.[String(team.team_id)] ??
                    0
                );
                return `${xFor(idx)},${yFor(val)}`;
              })
              .join(" ");

            return (
              <g key={team.team_id}>
                {count > 1 && (
                  <polyline
                    fill="none"
                    stroke={color}
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    points={pts}
                  />
                )}
                {history.map((h, idx) => {
                  const val = Number(
                    h.probabilities?.[team.team_id] ??
                      h.probabilities?.[String(team.team_id)] ??
                      0
                  );
                  return (
                    <circle
                      key={`${team.team_id}-${idx}`}
                      cx={xFor(idx)}
                      cy={yFor(val)}
                      r="4.2"
                      fill={color}
                    >
                      <title>{`${team.team_name}: ${val.toFixed(1)}% (${h.label})`}</title>
                    </circle>
                  );
                })}
              </g>
            );
          })}
        </svg>
      </div>
      <div className="chart-legend">
        {teams.map((team, idx) => (
          <span key={team.team_id} className="legend-item">
            <span
              className="legend-swatch"
              style={{ background: PALETTE[idx % PALETTE.length] }}
            />
            <span>{team.team_name}</span>
          </span>
        ))}
      </div>
    </div>
  );
}

export default function SimulationPanel({
  tournamentId,
  tournamentStatus,
  bracket,
  teams,
  user,
  features,
  refreshKey,
}) {
  const [sim, setSim] = useState(null);
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  const [iterations, setIterations] = useState("10000");
  const [seed, setSeed] = useState("42");
  const [strengthMode, setStrengthMode] = useState("equal");

  const [draftScores, setDraftScores] = useState({});
  const [whatIfResult, setWhatIfResult] = useState(null);
  const [whatIfBusy, setWhatIfBusy] = useState(false);
  const [whatIfError, setWhatIfError] = useState("");

  const teamNames = useMemo(
    () => Object.fromEntries(teams.map((t) => [t.id, t.name])),
    [teams]
  );

  const simulatable =
    tournamentStatus !== "draft" &&
    tournamentStatus !== "registration" &&
    tournamentStatus !== "cancelled" &&
    Boolean(bracket?.rounds?.length);
  const sorted =
    sim?.probabilities?.length > 0
      ? [...sim.probabilities].sort(
          (a, b) => b.win_probability - a.win_probability
        )
      : [];
  const favorite = sorted[0];
  const runnerUp = sorted[1];
  const margin =
    favorite?.win_probability - (runnerUp?.win_probability ?? 0);

  const openMatches = useMemo(() => {
    if (!bracket?.rounds) return [];
    return bracket.rounds
      .flatMap((round) =>
        round.matches.map((m) => ({ ...m, roundName: round.name }))
      )
      .filter(
        (m) =>
          m.home_team_id !== null &&
          m.away_team_id !== null &&
          m.status !== "completed" &&
          m.status !== "walkover"
      );
  }, [bracket]);

  const loadLatest = useCallback(async () => {
    if (!simulatable) return;
    setLoading(true);
    setError("");
    try {
      const data = await api.getSimulation(tournamentId);
      setSim(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [tournamentId, simulatable]);

  useEffect(() => {
    setDraftScores({});
    setWhatIfResult(null);
    setWhatIfError("");
  }, [tournamentId]);

  useEffect(() => {
    setWhatIfResult(null);
    loadLatest();
  }, [loadLatest, refreshKey]);

  async function handleRunSimulation(e) {
    e.preventDefault();
    setError("");
    setRunning(true);
    try {
      const parsedSeed = seed.trim() ? Number.parseInt(seed, 10) : null;
      const data = await api.runSimulation(tournamentId, {
        iterations: Number.parseInt(iterations, 10),
        seed: Number.isNaN(parsedSeed) ? null : parsedSeed,
        strength_mode: strengthMode,
      });
      setSim(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  }

  function updateDraftScore(matchId, side, value) {
    setDraftScores((prev) => ({
      ...prev,
      [matchId]: {
        home_score: prev[matchId]?.home_score ?? "",
        away_score: prev[matchId]?.away_score ?? "",
        [side]: value,
      },
    }));
  }

  async function handleRunWhatIf(e) {
    e.preventDefault();
    setWhatIfError("");

    const isElimination =
      bracket?.format === "single_elimination" ||
      bracket?.format === "double_elimination";

    const hypothetical_results = [];
    for (const m of openMatches) {
      const entry = draftScores[m.id];
      const hasHome = entry && entry.home_score !== "";
      const hasAway = entry && entry.away_score !== "";
      if (!hasHome && !hasAway) continue;
      if (!hasHome || !hasAway) {
        setWhatIfError("Please enter both Home and Away scores for every scenario row you modify.");
        return;
      }
      const parsedHome = Number.parseInt(entry.home_score, 10);
      const parsedAway = Number.parseInt(entry.away_score, 10);
      if (Number.isNaN(parsedHome) || Number.isNaN(parsedAway) || parsedHome < 0 || parsedAway < 0) {
        setWhatIfError("Hypothetical scores must be non-negative integers.");
        return;
      }
      if (isElimination && parsedHome === parsedAway) {
        setWhatIfError("Draws are not allowed in elimination formats.");
        return;
      }
      hypothetical_results.push({
        match_id: m.id,
        home_score: parsedHome,
        away_score: parsedAway,
      });
    }

    if (hypothetical_results.length === 0) {
      setWhatIfError("Enter hypothetical scores for at least one open match above.");
      return;
    }

    setWhatIfBusy(true);
    try {
      const parsedSeed = seed.trim() ? Number.parseInt(seed, 10) : null;
      const data = await api.runWhatIf(tournamentId, {
        hypothetical_results,
        iterations: Math.min(Number.parseInt(iterations, 10) || 5000, 10000),
        seed: Number.isNaN(parsedSeed) ? null : parsedSeed,
        strength_mode: strengthMode,
      });
      setWhatIfResult(data);
    } catch (err) {
      setWhatIfError(err.message);
    } finally {
      setWhatIfBusy(false);
    }
  }

  if (!simulatable) {
    return (
      <div className="card">
        <h3>Monte Carlo Probability &amp; What-If Simulator</h3>
        <p className="muted">
          Generate a bracket first so the simulator has scheduled fixtures to evaluate.
        </p>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div className="card">
        <div className="page-header" style={{ marginBottom: 10 }}>
          <div>
            <h3>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                <ActivityIcon size={17} />
                Monte Carlo Win-Probability Forecast
              </span>
            </h3>
            <div className="muted small">
              Seeded pure-Python stochastic model evaluating remaining bracket paths
            </div>
          </div>
          {sim && (
            <div className="badge-row">
              <span className="badge">{sim.iterations.toLocaleString()} trials</span>
              <span className="badge">Mode: {sim.strength_mode}</span>
              {sim.seed !== null && <span className="badge">Seed #{sim.seed}</span>}
              <span className="badge">{sim.cached ? "Cached" : "Fresh Run"}</span>
            </div>
          )}
        </div>

        <Alert>{error}</Alert>
        {loading && <p className="muted">Running Monte Carlo simulation...</p>}

        {sim && (
          <>
            <Alert type="info">
              <span>
                <strong>
                  Statistical Estimate ({sim.completed_matches} played, {sim.remaining_matches} remaining):
                </strong>{" "}
                {sim.assumptions}
              </span>
            </Alert>

            {sim?.probabilities?.length > 0 && (
              <div className="card-subtle" style={{ marginTop: 14 }}>
                <div className="page-header" style={{ marginBottom: 0, alignItems: "center" }}>
                  <div>
                    <strong>
                      Title Favorite: {favorite.team_name}
                    </strong>{" "}
                    <span className="mono">
                      ({favorite.win_probability.toFixed(2)}%)
                    </span>
                    {runnerUp && (
                      <span className="muted small">
                        {" "}
                        (+{margin.toFixed(2)}% lead over {runnerUp.team_name})
                      </span>
                    )}
                  </div>
                  <button
                    type="button"
                    className="btn btn-secondary btn-small"
                    onClick={() => {
                      const blob = new Blob([JSON.stringify(sim, null, 2)], {
                        type: "application/json",
                      });
                      const url = window.URL.createObjectURL(blob);
                      const link = document.createElement("a");
                      link.href = url;
                      link.download = `tourneyhub-${tournamentId}-forecast.json`;
                      document.body.appendChild(link);
                      link.click();
                      document.body.removeChild(link);
                      window.URL.revokeObjectURL(url);
                    }}
                  >
                    <DownloadIcon size={13} />
                    Export Forecast JSON
                  </button>
                </div>
              </div>
            )}

            <div className="prob-list" style={{ marginTop: 14 }}>
              {sim.probabilities.map((item, idx) => (
                <div key={item.team_id}>
                  <div className="prob-row-top">
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                      <TeamMonogram name={item.team_name} size="sm" />
                      <span>{item.team_name}</span>
                    </span>
                    <span className="mono">{item.win_probability.toFixed(2)}%</span>
                  </div>
                  <div className="prob-bar-track">
                    <div
                      className="prob-bar-fill"
                      style={{
                        width: `${item.win_probability > 0 ? Math.max(item.win_probability, 1.5) : 0}%`,
                        background: PALETTE[idx % PALETTE.length],
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <ProbabilityHistoryChart
              history={sim.history}
              probabilities={sim.probabilities}
            />
          </>
        )}

        <div className="card-subtle" style={{ marginTop: 18 }}>
          <h4 style={{ margin: "0 0 10px", textTransform: "uppercase", fontSize: "0.95rem" }}>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <SlidersIcon size={14} />
              Custom Simulation Parameters
            </span>
          </h4>
          {user ? (
            <form onSubmit={handleRunSimulation} className="inline-form">
              <label className="small">
                Iterations
                <select
                  name="iterations"
                  value={iterations}
                  onChange={(e) => setIterations(e.target.value)}
                >
                  <option value="1000">1,000</option>
                  <option value="5000">5,000</option>
                  <option value="10000">10,000 (Default)</option>
                  <option value="25000">25,000</option>
                </select>
              </label>

              <label className="small">
                Strength Mode
                <select
                  name="strength_mode"
                  value={strengthMode}
                  onChange={(e) => setStrengthMode(e.target.value)}
                >
                  <option value="equal">Equal Baseline</option>
                  <option
                    value="form"
                    disabled={!features.form_strength_simulation}
                  >
                    {features.form_strength_simulation
                      ? "Form-Weighted"
                      : "Form-Weighted (Disabled by toggle)"}
                  </option>
                </select>
              </label>

              <label className="small">
                RNG Seed (optional)
                <input
                  type="number"
                  name="seed"
                  placeholder="42"
                  value={seed}
                  onChange={(e) => setSeed(e.target.value)}
                  style={{ width: 120 }}
                />
              </label>

              <button
                type="submit"
                className="btn"
                disabled={running}
                style={{ alignSelf: "flex-end" }}
              >
                <PlayIcon size={13} />
                {running ? "Simulating..." : "Run Monte Carlo"}
              </button>
            </form>
          ) : (
            <p className="muted small" style={{ margin: 0 }}>
              Spectators can inspect live probabilities and run What-If scenarios below.{" "}
              <Link to="/login">Sign in</Link> to trigger custom tournament-wide simulation runs.
            </p>
          )}
        </div>
      </div>

      <div className="card">
        <div className="page-header" style={{ marginBottom: 8 }}>
          <div>
            <h3>Interactive What-If Lab</h3>
            <div className="muted small">
              Test hypothetical scores to preview title odds shifts without modifying database state
            </div>
          </div>
          <span className="badge">Read-Only Sandbox</span>
        </div>

        {!features.what_if_simulation ? (
          <Alert type="warning">
            What-If Simulation is currently disabled by runtime feature toggle (FEATURE_WHAT_IF_SIMULATION=false).
          </Alert>
        ) : openMatches.length === 0 ? (
          <p className="muted">
            All currently assigned matches are completed — no open fixtures left for What-If analysis.
          </p>
        ) : (
          <form onSubmit={handleRunWhatIf}>
            <Alert>{whatIfError}</Alert>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Round</th>
                    <th>Home</th>
                    <th>Hypothetical Score</th>
                    <th>Away</th>
                  </tr>
                </thead>
                <tbody>
                  {openMatches.slice(0, 8).map((m) => {
                    const entry = draftScores[m.id] ?? { home_score: "", away_score: "" };
                    return (
                      <tr key={m.id}>
                        <td className="muted small mono">{m.roundName}</td>
                        <td>
                          <strong>{teamNames[m.home_team_id] ?? `Team #${m.home_team_id}`}</strong>
                        </td>
                        <td>
                          <div className="inline-form">
                            <input
                              type="number"
                              name={`whatif-home-${m.id}`}
                              aria-label={`Hypothetical home score for match ${m.id}`}
                              min={0}
                              placeholder="-"
                              value={entry.home_score}
                              onChange={(e) =>
                                updateDraftScore(m.id, "home_score", e.target.value)
                              }
                              style={{ width: 64 }}
                            />
                            <span className="muted mono">:</span>
                            <input
                              type="number"
                              name={`whatif-away-${m.id}`}
                              aria-label={`Hypothetical away score for match ${m.id}`}
                              min={0}
                              placeholder="-"
                              value={entry.away_score}
                              onChange={(e) =>
                                updateDraftScore(m.id, "away_score", e.target.value)
                              }
                              style={{ width: 64 }}
                            />
                          </div>
                        </td>
                        <td>
                          <strong>{teamNames[m.away_team_id] ?? `Team #${m.away_team_id}`}</strong>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="btn-row" style={{ marginTop: 14 }}>
              <button type="submit" className="btn" disabled={whatIfBusy}>
                <PlayIcon size={13} />
                {whatIfBusy ? "Comparing..." : "Simulate What-If Impact"}
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setDraftScores({});
                  setWhatIfResult(null);
                  setWhatIfError("");
                }}
              >
                Clear Scenarios
              </button>
            </div>
          </form>
        )}

        {whatIfResult && (
          <div className="card-subtle" style={{ marginTop: 18 }}>
            <div className="page-header" style={{ marginBottom: 8 }}>
              <h4 style={{ margin: 0, textTransform: "uppercase", fontSize: "1rem" }}>
                Baseline vs. Hypothetical Comparison
              </h4>
              <span className="badge">
                {whatIfResult.iterations.toLocaleString()} trials · Seed #{whatIfResult.seed}
              </span>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Team</th>
                    <th>Baseline</th>
                    <th>Scenario</th>
                    <th>Impact</th>
                  </tr>
                </thead>
                <tbody>
                  {whatIfResult.comparison.map((row) => (
                    <tr key={row.team_id}>
                      <td>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <TeamMonogram name={row.team_name} size="sm" />
                          <strong>{row.team_name}</strong>
                        </div>
                      </td>
                      <td className="mono">{row.baseline_probability.toFixed(2)}%</td>
                      <td className="mono">{row.scenario_probability.toFixed(2)}%</td>
                      <td>
                        <DeltaBadge delta={row.delta} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
