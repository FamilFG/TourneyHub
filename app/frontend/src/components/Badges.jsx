const pretty = (value) => (value ? String(value).replace(/_/g, " ") : "");

export function StatusBadge({ status }) {
  return (
    <span className={`badge status-${status}`}>
      {status === "in_progress" && <span className="badge-dot" />}
      {pretty(status)}
    </span>
  );
}

export function FormatBadge({ format }) {
  return <span className="badge badge-format">{pretty(format)}</span>;
}

export function RoleBadge({ role }) {
  return <span className={`badge role-${role}`}>{pretty(role)}</span>;
}

export function ActionBadge({ action }) {
  return <span className="badge">{pretty(action)}</span>;
}

export function DeltaBadge({ delta }) {
  const num = Number(delta || 0);
  const cls = num > 0 ? "delta-pos" : num < 0 ? "delta-neg" : "delta-zero";
  const sign = num > 0 ? "+" : "";
  return (
    <span className={`badge ${cls}`}>
      {sign}
      {num.toFixed(2)}%
    </span>
  );
}
