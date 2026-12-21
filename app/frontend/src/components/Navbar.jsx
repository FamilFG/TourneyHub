import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { useFeatures } from "../context/FeaturesContext.jsx";
import { useTheme } from "../context/ThemeContext.jsx";
import { RoleBadge } from "./Badges.jsx";
import { LogoMark, MoonIcon, SunIcon } from "./Icons.jsx";

export default function Navbar() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { version, release_channel: releaseChannel, backendOnline } = useFeatures();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/");
  }

  const canCreate = user && (user.role === "organizer" || user.role === "admin");
  const channelClass = !backendOnline
    ? "offline"
    : releaseChannel === "canary"
    ? "canary"
    : "";

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <div className="nav-left">
          <Link to="/" className="brand">
            <LogoMark size={28} />
            <span>TourneyHub</span>
          </Link>
          <nav className="nav-links">
            <NavLink to="/" end className="nav-link">
              Tournaments
            </NavLink>
            {canCreate && (
              <NavLink to="/tournaments/new" className="nav-link">
                + New Tournament
              </NavLink>
            )}
            {user?.role === "admin" && (
              <NavLink to="/admin" className="nav-link">
                Admin
              </NavLink>
            )}
          </nav>
        </div>

        <div className="nav-right">
          <span
            className={`channel-pill ${channelClass}`}
            title="Live backend status and release channel from /api/v1/features"
          >
            <span className="channel-dot" />
            {backendOnline ? `v${version} · ${releaseChannel} · LIVE` : "API Offline"}
          </span>

          <button
            type="button"
            className="icon-btn"
            onClick={toggleTheme}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            aria-label="Toggle color theme"
          >
            {theme === "dark" ? <SunIcon size={15} /> : <MoonIcon size={15} />}
          </button>

          {user ? (
            <>
              <Link to="/profile" className="nav-user">
                <span className="mono small">{user.email}</span>
                <RoleBadge role={user.role} />
              </Link>
              <button
                type="button"
                className="btn btn-secondary btn-small"
                onClick={handleLogout}
              >
                Logout
              </button>
            </>
          ) : (
            <>
              <span className="badge">Spectator</span>
              <Link to="/login" className="btn btn-secondary btn-small">
                Login
              </Link>
              <Link to="/register" className="btn btn-ink btn-small">
                Register
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
