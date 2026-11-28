# ADR-005: Functional Monads for Validation & Audit Accumulation

- **Status:** Accepted
- **Date:** 2026-11-24
- **Scope:** `app/domain/monads/`, `app/domain/services/`, `app/domain/commands/`

## Context
Tournament engine operations frequently combine validation gates (participant count, duplicate team IDs, simulation preconditions), optional values (unassigned winners, next scheduled match), cartesian fixture construction, and structured audit trail accumulation. Relying exclusively on `try/except` control flow or nullable `None` checks scatters branching logic across callers and blurs explicit validation errors with unexpected bugs.

## Decision
Implement a lightweight, zero-dependency functional monad toolkit in `app/domain/monads/`:
1. `Either[L, R]` (`Left` / `Right` with `map`, `bind`, `is_right`): used by `BracketService.validate_participants` / `generate_safe` and `SimulationService.run_safe` so validation failures propagate explicitly without exceptions when desired.
2. `Maybe[T]` (`Some` / `Nothing` with `map`, `bind`, `get_or_else`): models optional tournament winners and upcoming fixtures safely without bare `None` propagation.
3. `Writer[T]` (paired value + immutable `logs` trace): accumulates deterministic audit messages inside `BracketService.generate_with_audit` and `ReportResultCommand`.
4. `ListMonad[T]` (`bind` / `flat_map`): expresses Round Robin fixture pair construction declaratively.

## Alternatives Considered
- **External FP Libraries (`returns`, `toolz`):** Adds third-party runtime dependencies inside `app/domain/`, violating ADR-001's pure Python standard-library constraint.
- **Pure Exceptions & `Optional` Everywhere:** Leaves valid domain rejections indistinguishable from runtime errors unless carefully wrapped at every call site.

## Consequences
- **Positive:** Zero external dependencies; clean composition between pure validation, command execution, and audit log generation.
- **Positive:** Application use cases can inspect `result.is_left()` deterministically and translate domain errors directly into HTTP `400`/`422` responses.
- **Trade-off:** Contributors unfamiliar with `Either`/`Writer` need brief onboarding via `tests/unit/domain/test_monads_and_patterns.py`.
