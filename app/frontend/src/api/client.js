// All communication with the backend lives here.
// Rule: NO business logic in the frontend - just send requests and show results.

const BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
const TOKEN_KEY = "tourneyhub_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token) => {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

// FastAPI errors: `detail` is a string (400/401/403/404/409)
// or an array of validation problems (422).
function formatDetail(detail, status) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => {
        const field = Array.isArray(d.loc)
          ? d.loc.filter((p) => p !== "body").join(".")
          : "";
        return field ? `${field}: ${d.msg}` : d.msg;
      })
      .join("; ");
  }
  return `Request failed (${status})`;
}

async function request(path, { method = "GET", body } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(
      0,
      "Cannot reach the server. Is the backend running on " + BASE_URL + " ?"
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null; // empty body
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      formatDetail(data?.detail, response.status)
    );
  }
  return data;
}

export const api = {
  // Auth & users
  register: (email, password, role) =>
    request("/auth/register", { method: "POST", body: { email, password, role } }),
  login: (email, password) =>
    request("/auth/login", { method: "POST", body: { email, password } }),
  me: () => request("/auth/me"),
  updateMe: (changes) => request("/users/me", { method: "PATCH", body: changes }),

  // Tournaments
  listTournaments: () => request("/tournaments"),
  getTournament: (id) => request(`/tournaments/${id}`),
  createTournament: (payload) =>
    request("/tournaments", { method: "POST", body: payload }),
  updateTournament: (id, changes) =>
    request(`/tournaments/${id}`, { method: "PATCH", body: changes }),
  cancelTournament: (id) =>
    request(`/tournaments/${id}/cancel`, { method: "POST" }),
  generateBracket: (id) =>
    request(`/tournaments/${id}/generate`, { method: "POST" }),

  // Teams
  listTeams: (tournamentId) => request(`/tournaments/${tournamentId}/teams`),
  registerTeam: (tournamentId, name) =>
    request(`/tournaments/${tournamentId}/teams`, { method: "POST", body: { name } }),
  renameTeam: (teamId, name) =>
    request(`/teams/${teamId}`, { method: "PATCH", body: { name } }),
};
