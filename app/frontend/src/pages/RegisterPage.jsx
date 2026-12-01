import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { ArrowRightIcon, EyeIcon } from "../components/Icons.jsx";

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("organizer");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (new TextEncoder().encode(password).length > 72) {
      setError("Password must be at most 72 bytes (UTF-8).");
      return;
    }
    setBusy(true);
    try {
      await register(email, password, role);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card narrow">
      <div className="eyebrow" style={{ marginBottom: 6 }}>
        New Account
      </div>
      <h2 style={{ margin: "0 0 6px", textTransform: "uppercase", fontSize: "1.75rem" }}>
        Create Your Account
      </h2>
      <p className="muted small" style={{ marginTop: 0 }}>
        Select your operational role — spectators do not need to sign up.
      </p>
      <Alert>{error}</Alert>
      <form onSubmit={handleSubmit} className="form">
        <label>
          Email
          <input
            type="email"
            name="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Password (min 8 characters)
          <input
            type="password"
            name="password"
            autoComplete="new-password"
            placeholder="At least 8 characters"
            minLength={8}
            maxLength={72}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>

        <div>
          <div className="small" style={{ fontWeight: 600, marginBottom: 8, color: "var(--text-soft)" }}>
            Select Role
          </div>
          <div className="choice-grid">
            <button
              type="button"
              className={`choice-card ${role === "organizer" ? "selected" : ""}`}
              onClick={() => setRole("organizer")}
            >
              <strong>Organizer</strong>
              <div className="muted small">Create tournaments, brackets &amp; score matches</div>
            </button>
            <button
              type="button"
              className={`choice-card ${role === "captain" ? "selected" : ""}`}
              onClick={() => setRole("captain")}
            >
              <strong>Team Captain</strong>
              <div className="muted small">Register &amp; manage teams in open events</div>
            </button>
          </div>
        </div>

        <button type="submit" className="btn" disabled={busy}>
          {busy ? "Creating account..." : "Create Account"}
        </button>
      </form>
      <p className="muted small">
        Already registered? <Link to="/login">Sign in</Link>
      </p>

      <div className="card-subtle" style={{ marginTop: 14 }}>
        <strong
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            marginBottom: 4,
          }}
        >
          <EyeIcon size={15} />
          Just watching as a Spectator?
        </strong>
        <p className="muted small" style={{ margin: "0 0 10px", lineHeight: 1.5 }}>
          Spectators do not need an account. Browse all public tournaments, live
          brackets, standings, CSV exports, and interactive What-If simulations right away.
        </p>
        <Link to="/" className="btn btn-secondary btn-small">
          Browse Public Tournaments
          <ArrowRightIcon size={13} />
        </Link>
      </div>
    </div>
  );
}
