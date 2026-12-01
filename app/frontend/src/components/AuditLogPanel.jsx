import { ActionBadge } from "./Badges.jsx";
import { RefreshIcon } from "./Icons.jsx";

export default function AuditLogPanel({ entries, onRefresh }) {
  return (
    <div className="card">
      <div className="page-header" style={{ marginBottom: 14 }}>
        <div>
          <h3>Persistent Audit Log ({entries.length})</h3>
          <div className="muted small">
            Transactional audit trail recording bracket generation, results, corrections &amp; cascade resets
          </div>
        </div>
        {onRefresh && (
          <button
            type="button"
            className="btn btn-secondary btn-small"
            onClick={onRefresh}
          >
            <RefreshIcon size={13} />
            Refresh
          </button>
        )}
      </div>

      {!entries || entries.length === 0 ? (
        <p className="muted">
          No audit events recorded yet. Events appear automatically once a bracket is generated.
        </p>
      ) : (
        <div className="timeline">
          {entries.map((entry) => (
            <div key={entry.id} className="timeline-item">
              <span className="timeline-dot" />
              <div className="badge-row" style={{ marginBottom: 6 }}>
                <ActionBadge action={entry.action} />
                {entry.match_id && (
                  <span className="badge">Match #{entry.match_id}</span>
                )}
                {entry.actor_email && (
                  <span className="muted small mono">{entry.actor_email}</span>
                )}
                <span className="muted small mono" style={{ marginLeft: "auto" }}>
                  {new Date(entry.created_at).toLocaleString()}
                </span>
              </div>
              <div>{entry.message}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
