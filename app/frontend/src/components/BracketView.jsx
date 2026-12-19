import { useState } from "react";
import { StatusBadge } from "./Badges.jsx";
import { EditIcon, TeamMonogram } from "./Icons.jsx";

function MatchCard({
  match,
  teamNames,
  isOwner,
  canEditTournament,
  onSelectMatch,
  selectedTeamId,
}) {
  const hasHome = match.home_team_id !== null && match.home_team_id !== undefined;
  const hasAway = match.away_team_id !== null && match.away_team_id !== undefined;
  const hasWinner = match.winner_id !== null && match.winner_id !== undefined;
  const isSingleBye =
    hasHome !== hasAway &&
    (match.status === "completed" || match.status === "walkover") &&
    hasWinner;
  const isEmptyDoubleBye =
    !hasHome && !hasAway && match.status === "completed" && !hasWinner;
  const isBye = isSingleBye || isEmptyDoubleBye;
  const canSubmit = isOwner && canEditTournament && hasHome && hasAway;
  const isDone = match.status === "completed" || match.status === "walkover";

  const homeName = hasHome ? teamNames[match.home_team_id] ?? `Team #${match.home_team_id}` : null;
  const awayName = hasAway ? teamNames[match.away_team_id] ?? `Team #${match.away_team_id}` : null;

  const homeLabel = homeName ?? (isBye ? "BYE" : "TBD");
  const awayLabel = awayName ?? (isBye ? "BYE" : "TBD");

  const homeWin = Boolean(match.winner_id && match.winner_id === match.home_team_id);
  const awayWin = Boolean(match.winner_id && match.winner_id === match.away_team_id);
  let highlightClass = "";
  if (selectedTeamId) {
    const tid = Number(selectedTeamId);
    const matchesTeam = match.home_team_id === tid || match.away_team_id === tid;
    highlightClass = matchesTeam ? "is-highlighted" : "is-dimmed";
  }

  return (
    <div className={["match-card", highlightClass].filter(Boolean).join(" ")}>
      <div className="match-card-header">
        <span className="mono">
          M#{match.id} · v{match.version}
        </span>
        {isBye ? <span className="badge">BYE</span> : <StatusBadge status={match.status} />}
      </div>

      <div
        className={`match-team ${homeWin ? "is-winner" : awayWin ? "is-loser" : ""} ${!hasHome ? "is-tbd" : ""}`}
      >
        <div className="match-team-name">
          <TeamMonogram name={homeName} muted={!hasHome} size="sm" />
          <span className="match-team-label">{homeLabel}</span>
        </div>
        <span className="match-score">
          {match.home_score !== null && match.home_score !== undefined
            ? match.home_score
            : isBye && homeWin
            ? "W"
            : "–"}
        </span>
      </div>

      <div
        className={`match-team ${awayWin ? "is-winner" : homeWin ? "is-loser" : ""} ${!hasAway ? "is-tbd" : ""}`}
      >
        <div className="match-team-name">
          <TeamMonogram name={awayName} muted={!hasAway} size="sm" />
          <span className="match-team-label">{awayLabel}</span>
        </div>
        <span className="match-score">
          {match.away_score !== null && match.away_score !== undefined
            ? match.away_score
            : isBye && awayWin
            ? "W"
            : "–"}
        </span>
      </div>

      {canSubmit && (
        <div className="match-card-actions">
          <span className="muted small mono">
            {isDone ? "FINAL" : "OPEN"}
          </span>
          <button
            type="button"
            className={`btn btn-small ${isDone ? "btn-secondary" : ""}`}
            onClick={() => onSelectMatch(match)}
          >
            <EditIcon size={12} />
            {isDone ? "Correct" : "Enter Result"}
          </button>
        </div>
      )}
    </div>
  );
}

function groupIntoPairs(matches) {
  const pairs = [];
  for (let i = 0; i < matches.length; i += 2) {
    pairs.push(matches.slice(i, i + 2));
  }
  return pairs;
}

function BracketLane({
  rounds,
  teamNames,
  isOwner,
  canEditTournament,
  onSelectMatch,
  selectedTeamId,
}) {
  return (
    <div className="bracket-scroll">
      <div className="bracket-columns">
        {rounds.map((round, roundIdx) => {
          const nextRound = rounds[roundIdx + 1];
          const feedsHalf =
            nextRound &&
            round.matches.length >= 2 &&
            nextRound.matches.length * 2 === round.matches.length;

          return (
            <div key={round.id} className="bracket-round">
              <div className="bracket-round-title">{round.name}</div>
              <div className="bracket-matches-col">
                {feedsHalf
                  ? groupIntoPairs(round.matches).map((pair, pairIdx) => (
                      <div
                        key={`${round.id}-pair-${pairIdx}`}
                        className={`bracket-pair ${pair.length === 2 ? "has-connector" : ""}`}
                      >
                        {pair.map((match) => (
                          <MatchCard
                            key={match.id}
                            match={match}
                            teamNames={teamNames}
                            isOwner={isOwner}
                            canEditTournament={canEditTournament}
                            onSelectMatch={onSelectMatch}
                            selectedTeamId={selectedTeamId}
                          />
                        ))}
                      </div>
                    ))
                  : round.matches.map((match) => (
                      <MatchCard
                        key={match.id}
                        match={match}
                        teamNames={teamNames}
                        isOwner={isOwner}
                        canEditTournament={canEditTournament}
                        onSelectMatch={onSelectMatch}
                        selectedTeamId={selectedTeamId}
                      />
                    ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function partitionDoubleEliminationLanes(rounds) {
  const winners = [];
  const losers = [];
  const grandFinal = [];
  const other = [];

  for (const round of rounds) {
    const name = round.name ?? "";
    if (name.startsWith("Winners Bracket")) {
      winners.push(round);
    } else if (name.startsWith("Losers Bracket")) {
      losers.push(round);
    } else if (name === "Grand Final") {
      grandFinal.push(round);
    } else {
      other.push(round);
    }
  }

  return [
    { key: "winners", title: "Winners Bracket", tone: "winners", rounds: winners },
    { key: "losers", title: "Losers Bracket", tone: "losers", rounds: losers },
    { key: "grand-final", title: "Grand Final", tone: "grand-final", rounds: grandFinal },
    { key: "other", title: "Other Rounds", tone: "winners", rounds: other },
  ].filter((lane) => lane.rounds.length > 0);
}

export default function BracketView({
  bracket,
  teams,
  isOwner,
  tournamentStatus,
  onSelectMatch,
}) {
  const [selectedTeamId, setSelectedTeamId] = useState("");

  if (!bracket || !bracket.rounds || bracket.rounds.length === 0) {
    return (
      <div className="card">
        <h3>Bracket &amp; Match Schedule</h3>
        <p className="muted">
          No schedule generated yet. Register at least 2 teams and click{" "}
          <strong>Generate Bracket</strong> once registration opens.
        </p>
      </div>
    );
  }

  const teamNames = Object.fromEntries(teams.map((t) => [t.id, t.name]));
  const canEditTournament =
    tournamentStatus !== "cancelled" && tournamentStatus !== "draft";
  const sortedTeams = [...teams].sort((a, b) => a.name.localeCompare(b.name));
  const isDoubleElim = bracket.format === "double_elimination";
  const isTree = bracket.format === "single_elimination" || isDoubleElim;
  const deLanes = isDoubleElim ? partitionDoubleEliminationLanes(bracket.rounds) : [];

  return (
    <div className="card">
      <div className="page-header" style={{ marginBottom: 12 }}>
        <div>
          <h3>{isTree ? "Elimination Bracket" : "Matchday Schedule"}</h3>
          <div className="muted small">
            {bracket.rounds.length} round(s) ·{" "}
            {isOwner
              ? "Click Enter Result or Correct on any active fixture"
              : "Live scores and automatic progression"}
          </div>
        </div>
        <select
          name="team_filter"
          aria-label="Filter matches by team"
          value={selectedTeamId}
          onChange={(e) => setSelectedTeamId(e.target.value)}
        >
          <option value="">All teams</option>
          {sortedTeams.map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </select>
      </div>

      {isDoubleElim ? (
        <div className="bracket-lanes">
          {deLanes.map((lane) => (
            <section key={lane.key} className="bracket-lane">
              <div className="bracket-lane-header">
                <span className={`bracket-lane-dot ${lane.tone}`} />
                <span className="bracket-lane-title">{lane.title}</span>
                <span className="muted small mono">
                  {lane.rounds.length} round{lane.rounds.length > 1 ? "s" : ""}
                </span>
              </div>
              <BracketLane
                rounds={lane.rounds}
                teamNames={teamNames}
                isOwner={isOwner}
                canEditTournament={canEditTournament}
                onSelectMatch={onSelectMatch}
                selectedTeamId={selectedTeamId}
              />
            </section>
          ))}
        </div>
      ) : isTree ? (
        <BracketLane
          rounds={bracket.rounds}
          teamNames={teamNames}
          isOwner={isOwner}
          canEditTournament={canEditTournament}
          onSelectMatch={onSelectMatch}
          selectedTeamId={selectedTeamId}
        />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          {bracket.rounds.map((round) => (
            <div key={round.id}>
              <div className="bracket-round-title" style={{ marginBottom: 10 }}>
                {round.name}
              </div>
              <div className="round-grid">
                {round.matches.map((match) => (
                  <MatchCard
                    key={match.id}
                    match={match}
                    teamNames={teamNames}
                    isOwner={isOwner}
                    canEditTournament={canEditTournament}
                    onSelectMatch={onSelectMatch}
                    selectedTeamId={selectedTeamId}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
