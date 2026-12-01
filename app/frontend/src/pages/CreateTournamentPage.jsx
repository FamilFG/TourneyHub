import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { useFeatures } from "../context/FeaturesContext.jsx";

const FORMATS = [
  {
    value: "round_robin",
    title: "Round Robin",
    desc: "Every team plays everyone once (draws allowed, 3/1/0 points).",
  },
  {
    value: "single_elimination",
    title: "Single Elimination",
    desc: "Knockout bracket with automatic byes to next power of two.",
  },
  {
    value: "double_elimination",
    title: "Double Elimination",
    desc: "Winners + Losers brackets with Grand Final.",
  },
];

export default function CreateTournamentPage() {
  const { user, loading } = useAuth();
  const { features } = useFeatures();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [format, setFormat] = useState("round_robin");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (loading) return <p className="muted">Loading...</p>;
  if (!user || (user.role !== "organizer" && user.role !== "admin")) {
    return (
      <div className="card narrow center-text">
        <h2>Organizer Access Required</h2>
        <p className="muted">
          Only organizers or admins can create tournaments.{" "}
          <Link to="/login">Log in</Link> with an organizer account.
        </p>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const created = await api.createTournament({
        name: name.trim(),
        description: description.trim() || null,
        format,
      });
      navigate(`/tournaments/${created.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card" style={{ maxWidth: 680, margin: "24px auto" }}>
      <h2 style={{ marginTop: 0, textTransform: "uppercase", fontSize: "1.7rem" }}>
        Create New Tournament
      </h2>
      <p className="muted small">
        Tournaments start in <strong>draft</strong> status (visible only to you) until you open registration.
      </p>

      <Alert>{error}</Alert>

      <form onSubmit={handleSubmit} className="form">
        <label>
          Tournament Name (min 3 characters)
          <input
            placeholder="e.g. Champions Spring Cup 2026"
            value={name}
            minLength={3}
            maxLength={200}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </label>

        <label>
          Description (optional)
          <textarea
            rows={3}
            placeholder="Rules, schedule notes, or venue details..."
            value={description}
            maxLength={2000}
            onChange={(e) => setDescription(e.target.value)}
          />
        </label>

        <div>
          <div className="small" style={{ fontWeight: 600, marginBottom: 8, color: "var(--text-soft)" }}>
            Competition Format
          </div>
          <div className="choice-grid">
            {FORMATS.map((f) => {
              const disabled =
                f.value === "double_elimination" && !features.double_elimination;
              return (
                <button
                  key={f.value}
                  type="button"
                  disabled={disabled}
                  className={`choice-card ${format === f.value ? "selected" : ""}`}
                  onClick={() => setFormat(f.value)}
                >
                  <strong>{f.title}</strong>
                  <div className="muted small" style={{ marginTop: 4 }}>
                    {disabled ? "Disabled via feature toggle" : f.desc}
                  </div>
                </button>
              );
            })}
          </div>
          {format === "double_elimination" && features.double_elimination && (
            <div style={{ marginTop: 10 }}>
              <Alert type="warning">
                Double Elimination is currently experimental — full Winners/Losers
                bracket progression and simulation are being finalized.
              </Alert>
            </div>
          )}
        </div>

        <div className="btn-row" style={{ justifyContent: "flex-end", marginTop: 6 }}>
          <Link to="/" className="btn btn-secondary">
            Cancel
          </Link>
          <button type="submit" className="btn" disabled={busy}>
            {busy ? "Creating..." : "Create Draft Tournament"}
          </button>
        </div>
      </form>
    </div>
  );
}
