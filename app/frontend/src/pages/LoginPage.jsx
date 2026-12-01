import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { EyeIcon, PlayIcon } from "../components/Icons.jsx";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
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
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function fillDemoAccount(demoEmail) {
    setEmail(demoEmail);
    setPassword("demo12345");
    setError("");
  }

  return (
    <div className="card narrow">
      <div className="eyebrow" style={{ marginBottom: 6 }}>
        Authentication
      </div>
      <h2 style={{ margin: "0 0 6px", textTransform: "uppercase", fontSize: "1.75rem" }}>
        Sign In to TourneyHub
      </h2>
      <p className="muted small" style={{ marginTop: 0 }}>
        Sign in to manage tournaments, teams, or official match scores.
      </p>

      <Alert>{error}</Alert>

      <form onSubmit={handleSubmit} className="form">
        <label>
          Email
          <input
            type="email"
            name="email"
            autoComplete="username"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            name="password"
            autoComplete="current-password"
            placeholder="••••••••"
            maxLength={72}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <div className="btn-row">
          <button type="submit" className="btn" disabled={busy} style={{ flex: 1 }}>
            {busy ? "Signing in..." : "Sign In"}
          </button>
          <Link to="/" className="btn btn-secondary">
            <EyeIcon size={14} />
            Continue as Spectator
          </Link>
        </div>
      </form>

      <p className="muted small">
        No account yet? <Link to="/register">Create Organizer or Captain account</Link>
      </p>

      <div className="card-subtle" style={{ marginTop: 14 }}>
        <strong
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            marginBottom: 8,
          }}
        >
          <PlayIcon size={13} />
          Quick Demo Accounts
        </strong>
        <div className="btn-row" style={{ marginBottom: 8 }}>
          <button
            type="button"
            className="btn btn-secondary btn-small"
            onClick={() => fillDemoAccount("organizer@tourneyhub.dev")}
          >
            Organizer
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-small"
            onClick={() => fillDemoAccount("captain1@tourneyhub.dev")}
          >
            Team Captain
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-small"
            onClick={() => fillDemoAccount("admin@tourneyhub.dev")}
          >
            Admin
          </button>
        </div>
        <div className="muted small">
          Prefills credentials (<span className="mono">demo12345</span>) seeded by{" "}
          <span className="mono">python scripts/seed_demo_data.py</span>.
        </div>
      </div>
    </div>
  );
}
