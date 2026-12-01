import { XIcon } from "./Icons.jsx";

export default function Alert({ type = "error", onClose, children }) {
  if (!children) return null;
  return (
    <div className={`alert alert-${type}`} role="alert">
      <span>{children}</span>
      {onClose && (
        <button
          type="button"
          className="btn btn-secondary btn-small"
          onClick={onClose}
          aria-label="Dismiss message"
        >
          <XIcon size={12} />
        </button>
      )}
    </div>
  );
}
