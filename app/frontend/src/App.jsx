import { Routes, Route, Link } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import TournamentsListPage from "./pages/TournamentsListPage.jsx";
import CreateTournamentPage from "./pages/CreateTournamentPage.jsx";
import TournamentDetailPage from "./pages/TournamentDetailPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import RegisterPage from "./pages/RegisterPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";

export default function App() {
  return (
    <>
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<TournamentsListPage />} />
          <Route path="/tournaments/new" element={<CreateTournamentPage />} />
          <Route path="/tournaments/:id" element={<TournamentDetailPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route
            path="*"
            element={
              <div className="card">
                <h2>Page not found</h2>
                <Link to="/">Back to tournaments</Link>
              </div>
            }
          />
        </Routes>
      </main>
    </>
  );
}
