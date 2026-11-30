import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client.js";
import { useAuth } from "../auth/AuthContext.jsx";
import Alert from "../components/Alert.jsx";

export default function CreateTournamentPage() {
  const { user, loading } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [format, setFormat] = useState("round_robin");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (loading) return <p className="muted">Loading...</p>;
  if (!user || (user.role !== "organizer" && user.role !== "admin")) {
    return (
      <div className="card narrow">
        <p>Only organizers can create tournaments. <Link to="/login">Log in</Link> as an organizer.</p>
      </div>
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const t = await api.createTournament({
        name,
        description: description || null,
        format,
      });
      navigate(`/tournaments/${t.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card narrow">
      <h2>Create tournament</h2>
      <Alert>{error}</Alert>
      <form onSubmit={handleSubmit} className="form">
        <label>
          Name (min 3 characters)
          <input value={name} minLength={3} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label>
          Description
          <textarea rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        <label>
          Format
          <select value={format} onChange={(e) => setFormat(e.target.value)}>
            <option value="round_robin">Round robin</option>
            <option value="single_elimination">Single elimination</option>
            <option value="double_elimination">Double elimination</option>
          </select>
        </label>
        <button className="btn" disabled={busy}>{busy ? "Creating..." : "Create (draft)"}</button>
      </form>
    </div>
  );
}
