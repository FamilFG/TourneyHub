import { Link, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import CreateTournamentPage from "./pages/CreateTournamentPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import TournamentDetailPage from "./pages/TournamentDetailPage.jsx";
import TournamentsListPage from "./pages/TournamentsListPage.jsx";

export default function App() {
  return (
    <div className="app-shell">
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<TournamentsListPage />} />
          <Route path="/tournaments/new" element={<CreateTournamentPage />} />
          <Route path="/tournaments/:id" element={<TournamentDetailPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route
            path="*"
            element={
              <div className="card narrow center-text">
                <h2>404 — Page not found</h2>
                <p className="muted">The requested route does not exist.</p>
                <Link to="/" className="btn">
                  Back to tournaments
                </Link>
              </div>
            }
          />
        </Routes>
      </main>
    </div>
  );
}
