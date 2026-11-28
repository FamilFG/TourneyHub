# ADR-004: Behavioral & Structural Design Patterns in the Domain

- **Status:** Accepted
- **Date:** 2026-11-24
- **Scope:** `app/domain/strategies/`, `app/domain/services/`, `app/domain/commands/`, `docs/refactoring.md`

## Context
Early `BracketService` logic embedded conditional `if/elif` branching for each tournament format (`round_robin`, `single_elimination`, `double_elimination`), creating a maintainability bottleneck whenever new formats or tie-breakers were introduced. Additionally, standings calculation needed deterministic tie-breakers, result corrections needed reversible undo semantics, and completed matches needed to trigger downstream standings and bracket updates without tight coupling.

## Decision
Refactor the domain engine around five focused GoF patterns documented in `docs/refactoring.md`:
1. **Strategy + Factory (`BracketStrategy`, `BracketFactory`):** Isolate `RoundRobinStrategy`, `SingleEliminationStrategy`, and `DoubleEliminationStrategy` plus `TieBreakerStrategy` (`GoalDifferenceTieBreaker`, `HeadToHeadTieBreaker`) behind abstract interfaces so new formats adhere to the Open/Closed Principle.
2. **Command (`ReportResultCommand`):** Encapsulate score recording in `execute()` and score reversal in `undo()`, enabling safe match result corrections and audit logging.
3. **Observer (`TournamentService` + `BracketProgressionObserver`, `StandingsUpdateObserver`):** Propagate completed match events to downstream bracket slots and standings without tangling match mutation with side effects.
4. **Decorator (`CachedStandingsService`):** Wrap `StandingsService` with cache lookup and explicit invalidation when match results change.

## Alternatives Considered
- **Procedural `if/elif` Dispatch Functions:** Simpler for one format, but causes cyclomatic complexity growth, code duplication, and merge conflicts as elimination/tie-breaker rules expand.

## Consequences
- **Positive:** Adding `DoubleEliminationStrategy` required zero edits to existing Round Robin or Single Elimination classes.
- **Positive:** Cyclomatic complexity of `BracketService.generate` dropped and unit tests can target each strategy independently.
- **Trade-off:** Slightly more files and abstractions inside `app/domain/`, mitigated by cohesive package layout and type annotations.
