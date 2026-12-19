import { useState } from "react";
import { ActionBadge } from "./Badges.jsx";
import { RefreshIcon } from "./Icons.jsx";

const ACTION_FILTERS = [
  { value: "bracket_generated", label: "bracket_generated" },
  { value: "match_started", label: "match_started" },
  { value: "result_reported", label: "result_reported" },
  { value: "result_corrected", label: "result_corrected" },
];

export default function AuditLogPanel({ entries, onRefresh }) {
  const [actionFilter, setActionFilter] = useState("");
  const events = entries ?? [];
  const filteredEntries = actionFilter
    ? events.filter((entry) => entry.action === actionFilter)
    : events;

  return (
    <div className="card">
      <div className="page-header" style={{ marginBottom: 14 }}>
        <div>
          <h3>Persistent Audit Log ({events.length})</h3>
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

      {events.length === 0 ? (
        <p className="muted">
          No audit events recorded yet. Events appear automatically once a bracket is generated.
        </p>
      ) : (
        <>
          <div className="filter-pills">
            <button
              type="button"
              className={`pill-btn ${actionFilter === "" ? "active" : ""}`}
              onClick={() => setActionFilter("")}
            >
              All ({events.length})
            </button>
            {ACTION_FILTERS.map(({ value, label }) => {
              const count = events.filter((entry) => entry.action === value).length;
              return (
                <button
                  key={value}
                  type="button"
                  className={`pill-btn ${actionFilter === value ? "active" : ""}`}
                  onClick={() => setActionFilter(value)}
                >
                  {label} ({count})
                </button>
              );
            })}
          </div>
          {filteredEntries.length === 0 ? (
            <p className="muted">No audit events match this action filter.</p>
          ) : (
            <div className="timeline">
              {filteredEntries.map((entry) => (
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
        </>
      )}
    </div>
  );
}
