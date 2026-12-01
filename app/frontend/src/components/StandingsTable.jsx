import { DownloadIcon, TeamMonogram } from "./Icons.jsx";

export default function StandingsTable({
  standings,
  csvExportEnabled,
  onExportCsv,
}) {
  return (
    <div className="card">
      <div className="page-header" style={{ marginBottom: 10 }}>
        <div>
          <h3>Tournament Standings</h3>
          <div className="muted small">
            Deterministic tie-breaker pipeline: Points → Goal Diff → Head-to-Head → Goals For → Name
          </div>
        </div>
        {csvExportEnabled && onExportCsv && (
          <button
            type="button"
            className="btn btn-secondary btn-small"
            onClick={() => onExportCsv("standings")}
          >
            <DownloadIcon size={13} />
            Export Standings CSV
          </button>
        )}
      </div>

      {!standings || standings.length === 0 ? (
        <p className="muted">Standings will appear after the bracket is generated.</p>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Pos</th>
                <th>Team</th>
                <th>P</th>
                <th>W</th>
                <th>D</th>
                <th>L</th>
                <th>GF</th>
                <th>GA</th>
                <th>GD</th>
                <th>PTS</th>
              </tr>
            </thead>
            <tbody>
              {standings.map((row) => {
                const rankCls =
                  row.position <= 3 ? `rank-badge rank-${row.position}` : "rank-badge";
                const gdCls =
                  row.goal_difference > 0
                    ? "gd-pos"
                    : row.goal_difference < 0
                    ? "gd-neg"
                    : "";
                const gdText =
                  row.goal_difference > 0
                    ? `+${row.goal_difference}`
                    : `${row.goal_difference}`;
                const displayName = row.team_name ?? `Team #${row.team_id}`;
                return (
                  <tr key={row.id ?? row.team_id}>
                    <td>
                      <span className={rankCls}>{row.position}</span>
                    </td>
                    <td>
                      <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
                        <TeamMonogram name={displayName} size="sm" />
                        <strong>{displayName}</strong>
                      </div>
                    </td>
                    <td>{row.played}</td>
                    <td>{row.wins}</td>
                    <td>{row.draws}</td>
                    <td>{row.losses}</td>
                    <td>{row.goals_for}</td>
                    <td>{row.goals_against}</td>
                    <td className={gdCls}>{gdText}</td>
                    <td>
                      <strong>{row.points}</strong>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
