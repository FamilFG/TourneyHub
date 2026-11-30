import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";
import { RoleBadge } from "../components/Badges.jsx";
import { api } from "../api/client.js";

export default function ProfilePage() {
  const { user, loading, refreshUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  if (loading) return <p className="muted">Loading...</p>;
  if (!user) {
    return (
      <div className="card narrow">
        <p>Please <Link to="/login">log in</Link> to see your profile.</p>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSuccess("");
    const changes = {};
    if (email.trim()) changes.email = email.trim();
    if (password) changes.password = password;
    if (Object.keys(changes).length === 0) {
      setError("Enter a new email and/or a new password.");
      return;
    }
    try {
      await api.updateMe(changes);
      await refreshUser();
      setEmail("");
      setPassword("");
      setSuccess("Profile updated.");
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="card narrow">
      <h2>My profile</h2>
      <p>
        {user.email} <RoleBadge role={user.role} />
      </p>
      <Alert>{error}</Alert>
      <Alert type="success">{success}</Alert>
      <form onSubmit={handleSubmit} className="form">
        <label>
          New email (optional)
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          New password (optional, min 8)
          <input type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <button className="btn">Save changes</button>
      </form>
    </div>
  );
}
