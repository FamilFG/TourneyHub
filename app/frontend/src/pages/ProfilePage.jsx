import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { RoleBadge } from "../components/Badges.jsx";
import { useFeatures } from "../context/FeaturesContext.jsx";

export default function ProfilePage() {
  const { user, loading, refreshUser, login } = useAuth();
  const { features, version, release_channel: releaseChannel } = useFeatures();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  if (loading) return <p className="muted">Loading...</p>;
  if (!user) {
    return (
      <div className="card narrow center-text">
        <h2>Sign In Required</h2>
        <p className="muted">
          Please <Link to="/login">log in</Link> to manage your account.
        </p>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSuccess("");
    const changes = {};
    if (email.trim()) changes.email = email.trim();
    if (password) {
      if (new TextEncoder().encode(password).length > 72) {
        setError("Password must be at most 72 bytes (UTF-8).");
        return;
      }
      changes.password = password;
    }
    if (Object.keys(changes).length === 0) {
      setError("Enter a new email and/or a new password.");
      return;
    }
    try {
      await api.updateMe(changes);
      if (changes.password) {
        await login(changes.email || user.email, changes.password);
      } else {
        await refreshUser();
      }
      setEmail("");
      setPassword("");
      setSuccess("Profile updated.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="two-col">
      <div className="card">
        <h2 style={{ marginTop: 0, textTransform: "uppercase", fontSize: "1.65rem" }}>
          My Profile
        </h2>
        <div className="badge-row" style={{ marginBottom: 14 }}>
          <span className="mono small">{user.email}</span>
          <RoleBadge role={user.role} />
          <span className="badge">ID #{user.id}</span>
        </div>

        <Alert>{error}</Alert>
        <Alert type="success">{success}</Alert>

        <form onSubmit={handleSubmit} className="form" autoComplete="off">
          <label>
            New Email (optional)
            <input
              type="email"
              name="new_profile_email"
              autoComplete="off"
              placeholder={user.email}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label>
            New Password (optional, min 8)
            <input
              type="password"
              name="new_profile_password"
              autoComplete="new-password"
              minLength={8}
              maxLength={72}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <button type="submit" className="btn">
            Save Changes
          </button>
        </form>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0, textTransform: "uppercase", fontSize: "1.35rem" }}>
          Runtime Feature Toggles
        </h3>
        <p className="muted small">
          Live configuration reported by <span className="mono">/api/v1/features</span> (v{version} · <strong>{releaseChannel}</strong>).
        </p>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Feature Flag</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(features).map(([flag, enabled]) => (
                <tr key={flag}>
                  <td className="mono small">{flag}</td>
                  <td>
                    <span className={`badge ${enabled ? "delta-pos" : "delta-neg"}`}>
                      {enabled ? "Enabled" : "Disabled"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
