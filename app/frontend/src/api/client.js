// All communication with the FastAPI backend lives here.
// Rule: NO tournament rules or scoring logic in JS - send actions to /api/v1 and render server responses.

const DEFAULT_API_PROTOCOL =
  typeof window !== "undefined" && window.location?.protocol
    ? window.location.protocol
    : "http:";
const DEFAULT_API_HOST =
  typeof window !== "undefined" && window.location?.hostname
    ? window.location.hostname
    : "127.0.0.1";

const BASE_URL =
  import.meta.env.VITE_API_BASE_URL ??
  `${DEFAULT_API_PROTOCOL}//${DEFAULT_API_HOST}:8000/api/v1`;
const TOKEN_KEY = "tourneyhub_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);

export const setToken = (token) => {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function formatDetail(detail, status) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc)
          ? item.loc.filter((part) => part !== "body").join(".")
          : "";
        return field ? `${field}: ${item.msg}` : item.msg;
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
      `Cannot reach the backend server at ${BASE_URL}. Make sure FastAPI is running.`
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 401 && token && path !== "/auth/login") {
      setToken(null);
    }
    throw new ApiError(
      response.status,
      formatDetail(data?.detail, response.status)
    );
  }
  return data;
}

async function downloadCsv(tournamentId, resource = "standings") {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(
      `${BASE_URL}/tournaments/${tournamentId}/export?resource=${encodeURIComponent(resource)}`,
      { method: "GET", headers }
    );
  } catch {
    throw new ApiError(
      0,
      `Cannot reach the backend server at ${BASE_URL}. Make sure FastAPI is running.`
    );
  }

  if (!response.ok) {
    let detail = null;
    try {
      const payload = await response.json();
      detail = payload?.detail;
    } catch {
      detail = null;
    }
    throw new ApiError(response.status, formatDetail(detail, response.status));
  }

  const rawCsv = await response.text();
  const normalizedCsv = rawCsv.replace(/\r?\n/g, "\r\n");
  const excelCsv = `sep=,\r\n${normalizedCsv}`;
  const blob = new Blob([excelCsv], { type: "text/csv;charset=utf-8;" });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `tourneyhub-${tournamentId}-${resource}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
}

export const api = {
  // Feature flags & metadata
  getFeatures: () => request("/features"),

  // Auth & users
  register: (email, password, role) =>
    request("/auth/register", { method: "POST", body: { email, password, role } }),
  login: (email, password) =>
    request("/auth/login", { method: "POST", body: { email, password } }),
  me: () => request("/auth/me"),
  updateMe: (changes) => request("/users/me", { method: "PATCH", body: changes }),
  listAdminUsers: () => request("/admin/users"),

  // Tournaments
  listTournaments: () => request("/tournaments"),
  getTournament: (id) => request(`/tournaments/${id}`),
  createTournament: (payload) =>
    request("/tournaments", { method: "POST", body: payload }),
  updateTournament: (id, changes) =>
    request(`/tournaments/${id}`, { method: "PATCH", body: changes }),
  deleteTournament: (id) =>
    request(`/tournaments/${id}`, { method: "DELETE" }),
  cancelTournament: (id) =>
    request(`/tournaments/${id}/cancel`, { method: "POST" }),
  generateBracket: (id) =>
    request(`/tournaments/${id}/generate`, { method: "POST" }),
  getAuditLog: (id, limit = 100) =>
    request(`/tournaments/${id}/audit-log?limit=${limit}`),
  exportCsv: (id, resource = "standings") => downloadCsv(id, resource),

  // Teams
  listTeams: (tournamentId) => request(`/tournaments/${tournamentId}/teams`),
  registerTeam: (tournamentId, name) =>
    request(`/tournaments/${tournamentId}/teams`, {
      method: "POST",
      body: { name },
    }),
  withdrawTeam: (tournamentId, teamId) =>
    request(`/tournaments/${tournamentId}/teams/${teamId}`, {
      method: "DELETE",
    }),
  renameTeam: (teamId, name) =>
    request(`/teams/${teamId}`, { method: "PATCH", body: { name } }),

  // Brackets, matches & standings
  getBracket: (id) => request(`/tournaments/${id}/bracket`),
  listMatches: (id) => request(`/tournaments/${id}/matches`),
  startMatch: (matchId) =>
    request(`/matches/${matchId}/start`, { method: "POST" }),
  reportMatchResult: (matchId, payload) =>
    request(`/matches/${matchId}/result`, { method: "POST", body: payload }),
  correctMatchResult: (matchId, payload) =>
    request(`/matches/${matchId}/result`, { method: "PATCH", body: payload }),
  getStandings: (id) => request(`/tournaments/${id}/standings`),

  // Monte Carlo simulations & read-only What-If
  getSimulation: (id) => request(`/tournaments/${id}/simulation`),
  runSimulation: (id, payload) =>
    request(`/tournaments/${id}/simulation`, { method: "POST", body: payload }),
  runWhatIf: (id, payload) =>
    request(`/tournaments/${id}/simulation/what-if`, {
      method: "POST",
      body: payload,
    }),
};
