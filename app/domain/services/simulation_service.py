"""Monte Carlo simulation service for estimating tournament outcomes."""

import random

from app.domain.entities import MatchEntity, TeamEntity, TournamentEntity
from app.domain.enums import MatchStatus, TournamentFormat
from app.domain.services.standings_service import StandingsService


class SimulationService:
    #monte carlo simulator running N iterations to predict team advancement/win odds
    def __init__(self, standings_service: StandingsService | None = None):
        self._standings_service = standings_service or StandingsService()

    def run(
        self,
        tournament: TournamentEntity,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        iterations: int = 10_000,
        rng: random.Random | None = None,
    ) -> dict[int, float]:
        if not teams:
            return {}

        #use provided seeded RNG or fresh one
        generator = rng if rng is not None else random.Random()

        #tally of first place finishes across iterations
        wins_count: dict[int, int] = {t.id: 0 for t in teams}

        #find matches that still need to be played
        unplayed_matches = [
            m for m in matches
            if m.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) and not m.is_bye
        ]

        #if all matches are already completed, determine existing winner
        if not unplayed_matches:
            actual_standings = self._standings_service.calculate(teams, matches)
            if actual_standings:
                winner_id = actual_standings[0].team_id
                return {t.id: (100.0 if t.id == winner_id else 0.0) for t in teams}
            return {t.id: 0.0 for t in teams}

        #run monte carlo iterations
        for _ in range(iterations):
            simulated_matches: list[MatchEntity] = []

            #copy existing completed matches
            for m in matches:
                if m.status in (MatchStatus.COMPLETED, MatchStatus.WALKOVER) or m.is_bye:
                    simulated_matches.append(m)

            #simulate unplayed matches with random realistic scores
            for m in unplayed_matches:
                #generate scores between 0 and 4 goals
                home_goals = generator.randint(0, 4)
                away_goals = generator.randint(0, 4)

                #if elimination format, draws are not allowed
                if tournament.format in (TournamentFormat.SINGLE_ELIMINATION, TournamentFormat.DOUBLE_ELIMINATION):
                    while home_goals == away_goals:
                        home_goals = generator.randint(0, 4)
                        away_goals = generator.randint(0, 4)

                winner = m.home_team_id if home_goals > away_goals else m.away_team_id

                sim_match = MatchEntity(
                    id=m.id,
                    round_number=m.round_number,
                    home_team_id=m.home_team_id,
                    away_team_id=m.away_team_id,
                    home_score=home_goals,
                    away_score=away_goals,
                    status=MatchStatus.COMPLETED,
                    winner_id=winner,
                )
                simulated_matches.append(sim_match)

            #evaluate tournament standings for this simulation run
            standings = self._standings_service.calculate(teams, simulated_matches)
            if standings:
                winner_id = standings[0].team_id
                wins_count[winner_id] += 1

        #convert counts to percentage (0.0 to 100.0)
        probabilities: dict[int, float] = {
            team_id: round((count / iterations) * 100.0, 2)
            for team_id, count in wins_count.items()
        }

        return probabilities
