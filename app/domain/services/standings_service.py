"""Standings calculation service and caching decorator."""

from app.domain.entities import MatchEntity, StandingEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.strategies.goal_difference import GoalDifferenceTieBreaker
from app.domain.strategies.head_to_head import HeadToHeadTieBreaker
from app.domain.strategies.tie_breaker_strategy import TieBreakerStrategy


class StandingsService:
    #computes round robin standings table according to locked rules
    def calculate(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        tie_breakers: list[TieBreakerStrategy] | None = None,
    ) -> list[StandingEntity]:
        #initialize empty stats for all teams
        table: dict[int, StandingEntity] = {
            t.id: StandingEntity(team_id=t.id, team_name=t.name)
            for t in teams
        }

        #process all completed matches
        for m in matches:
            if m.status != MatchStatus.COMPLETED or m.is_bye:
                continue

            if m.home_team_id not in table or m.away_team_id not in table:
                continue

            if m.home_score is None or m.away_score is None:
                continue

            home = table[m.home_team_id]
            away = table[m.away_team_id]

            home.played += 1
            away.played += 1

            home.goals_for += m.home_score
            home.goals_against += m.away_score

            away.goals_for += m.away_score
            away.goals_against += m.home_score

            #win = 3 pts, draw = 1 pt, loss = 0 pts
            if m.home_score > m.away_score:
                home.wins += 1
                home.points += 3
                away.losses += 1
            elif m.home_score < m.away_score:
                away.wins += 1
                away.points += 3
                home.losses += 1
            else:
                home.draws += 1
                home.points += 1
                away.draws += 1
                away.points += 1

        #calculate goal difference for all
        for s in table.values():
            s.goal_difference = s.goals_for - s.goals_against

        #default tie breakers if not passed: goal difference then head to head
        gd_strategy = GoalDifferenceTieBreaker()
        h2h_strategy = HeadToHeadTieBreaker()

        standings_list = list(table.values())

        #deterministic sorting order:
        #1. points (descending)
        #2. goal difference (descending)
        #3. head-to-head points and gd (descending)
        #4. goals for (descending)
        #5. team name (alphabetical ascending fallback for 100% determinism)
        def sort_key(item: StandingEntity):
            h2h_pts, h2h_gd = h2h_strategy.sort_key(item, matches)
            return (
                -item.points,
                -gd_strategy.sort_key(item, matches),
                -h2h_pts,
                -h2h_gd,
                -item.goals_for,
                item.team_name,
            )

        standings_list.sort(key=sort_key)

        #assign position 1, 2, 3...
        for idx, s in enumerate(standings_list):
            s.position = idx + 1

        return standings_list


class CachedStandingsService:
    #decorator pattern: wraps StandingsService to cache results until matches change
    def __init__(self, inner: StandingsService):
        self._inner = inner
        self._cache: dict[str, list[StandingEntity]] = {}

    def calculate(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        tie_breakers: list[TieBreakerStrategy] | None = None,
    ) -> list[StandingEntity]:
        #build cache key from match ids, statuses, and scores
        key_parts = [
            f"{m.id}_{m.status}_{m.home_score}_{m.away_score}"
            for m in matches
        ]
        cache_key = ":".join(key_parts)

        if cache_key in self._cache:
            #return cached result
            return self._cache[cache_key]

        result = self._inner.calculate(teams, matches, tie_breakers)
        self._cache[cache_key] = result
        return result

    def clear_cache(self) -> None:
        self._cache.clear()
