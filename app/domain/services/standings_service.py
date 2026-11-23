"""Standings calculation service and caching decorator."""

from collections import defaultdict
from typing import Any

from app.domain.entities import MatchEntity, StandingEntity, TeamEntity
from app.domain.enums import MatchStatus
from app.domain.strategies.goal_difference import GoalDifferenceTieBreaker
from app.domain.strategies.head_to_head import HeadToHeadTieBreaker
from app.domain.strategies.tie_breaker_strategy import TieBreakerStrategy


class StandingsService:
    """Computes deterministic tournament standings using configurable tie-breakers."""

    def calculate(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        tie_breakers: list[TieBreakerStrategy] | None = None,
    ) -> list[StandingEntity]:
        table: dict[int, StandingEntity] = {
            t.id: StandingEntity(team_id=t.id, team_name=t.name)
            for t in teams
        }

        for m in matches:
            if m.is_bye or m.status not in (MatchStatus.COMPLETED, MatchStatus.WALKOVER):
                continue
            if m.home_team_id not in table or m.away_team_id not in table:
                continue

            home = table[m.home_team_id]
            away = table[m.away_team_id]

            if m.status == MatchStatus.WALKOVER:
                if m.winner_id not in (m.home_team_id, m.away_team_id):
                    continue
                home.played += 1
                away.played += 1
                if m.home_score is not None and m.away_score is not None:
                    home.goals_for += m.home_score
                    home.goals_against += m.away_score
                    away.goals_for += m.away_score
                    away.goals_against += m.home_score
                if m.winner_id == m.home_team_id:
                    home.wins += 1
                    home.points += 3
                    away.losses += 1
                else:
                    away.wins += 1
                    away.points += 3
                    home.losses += 1
                continue

            if m.home_score is None or m.away_score is None:
                continue

            home.played += 1
            away.played += 1
            home.goals_for += m.home_score
            home.goals_against += m.away_score
            away.goals_for += m.away_score
            away.goals_against += m.home_score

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

        for s in table.values():
            s.goal_difference = s.goals_for - s.goals_against

        active_tie_breakers: list[TieBreakerStrategy] = (
            tie_breakers
            if tie_breakers is not None
            else [GoalDifferenceTieBreaker(), HeadToHeadTieBreaker()]
        )

        # Group by primary points first, then refine tied groups sequentially.
        points_buckets: dict[int, list[StandingEntity]] = defaultdict(list)
        for item in table.values():
            points_buckets[item.points].append(item)

        ordered: list[StandingEntity] = []
        for pts in sorted(points_buckets.keys(), reverse=True):
            ordered.extend(
                self._refine_tied_group(
                    points_buckets[pts],
                    matches,
                    active_tie_breakers,
                    tb_index=0,
                )
            )

        for idx, standing in enumerate(ordered):
            standing.position = idx + 1

        return ordered

    def _refine_tied_group(
        self,
        group: list[StandingEntity],
        matches: list[MatchEntity],
        tie_breakers: list[TieBreakerStrategy],
        tb_index: int,
    ) -> list[StandingEntity]:
        if len(group) <= 1:
            return group
        if tb_index >= len(tie_breakers):
            return sorted(group, key=lambda item: (-item.goals_for, item.team_name))

        strategy = tie_breakers[tb_index]
        tied_ids = {item.team_id for item in group}
        buckets: dict[Any, list[StandingEntity]] = defaultdict(list)

        for item in group:
            if isinstance(strategy, HeadToHeadTieBreaker):
                key = strategy.sort_key(item, matches, tied_team_ids=tied_ids)
            else:
                key = strategy.sort_key(item, matches)
            buckets[key].append(item)

        refined: list[StandingEntity] = []
        for key in sorted(buckets.keys(), reverse=True):
            refined.extend(
                self._refine_tied_group(
                    buckets[key],
                    matches,
                    tie_breakers,
                    tb_index + 1,
                )
            )
        return refined


class CachedStandingsService:
    """Decorator wrapping StandingsService to cache standings for identical inputs."""

    def __init__(self, inner: StandingsService) -> None:
        self._inner = inner
        self._cache: dict[str, list[StandingEntity]] = {}

    def calculate(
        self,
        teams: list[TeamEntity],
        matches: list[MatchEntity],
        tie_breakers: list[TieBreakerStrategy] | None = None,
    ) -> list[StandingEntity]:
        team_sig = ",".join(str(t.id) for t in sorted(teams, key=lambda t: t.id))
        tb_sig = (
            ",".join(type(tb).__name__ for tb in tie_breakers)
            if tie_breakers is not None
            else "default"
        )
        match_sig = ":".join(
            f"{m.id}_{m.status}_{m.home_score}_{m.away_score}_{m.winner_id}"
            for m in matches
        )
        cache_key = f"{team_sig}|{tb_sig}|{match_sig}"

        if cache_key in self._cache:
            return self._cache[cache_key]

        result = self._inner.calculate(teams, matches, tie_breakers)
        self._cache[cache_key] = result
        return result

    def clear_cache(self) -> None:
        self._cache.clear()
