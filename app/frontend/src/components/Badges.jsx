const pretty = (s) => (s ? s.replace(/_/g, " ") : "");

export function StatusBadge({ status }) {
  return <span className={`badge status-${status}`}>{pretty(status)}</span>;
}

export function FormatBadge({ format }) {
  return <span className="badge badge-format">{pretty(format)}</span>;
}

export function RoleBadge({ role }) {
  return <span className={`badge role-${role}`}>{role}</span>;
}
