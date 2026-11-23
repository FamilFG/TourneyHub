# Refactoring Report: BracketService Strategy & Factory Pattern

## 1. Problem & Code Smell (Baseline Commit `18c71aa`)

In the initial implementation (`18c71aa`), `BracketService.generate()` handled tournament format selection through conditional `if/elif` branching and hardcoded strategy instantiation directly inside the service:

```python
# Before (18c71aa — violates Open/Closed Principle & mixes selection with orchestration)
class BracketService:
    def generate(self, tournament_format: TournamentFormat, teams: list[TeamEntity]) -> list[RoundEntity]:
        if not teams or len(teams) < 2:
            raise ValidationError("at least 2 teams are required")

        if tournament_format == TournamentFormat.ROUND_ROBIN:
            strategy = RoundRobinStrategy()
            return strategy.generate(teams)
        elif tournament_format == TournamentFormat.SINGLE_ELIMINATION:
            raise NotImplementedError("single elimination not implemented yet")
        else:
            raise ValidationError(f"unsupported tournament format: {tournament_format}")
```

### Identified Code Smells
- **Switch / Conditional Complexity:** Adding a new tournament format (`single_elimination`, `double_elimination`, or a future `swiss` format) required editing `BracketService.generate()` directly.
- **Violation of Open/Closed Principle (OCP) & Single Responsibility Principle (SRP):** `BracketService` was responsible for participant validation, format-to-implementation mapping, and strategy instantiation at the same time.

---

## 2. Refactoring (PR `#12`, Commit `0753512`)

We introduced two complementary Gang of Four (GoF) design patterns:

1. **Strategy Pattern (`BracketStrategy`):**
   - Defined `BracketStrategy(ABC)` in `app/domain/strategies/bracket_strategy.py` with `generate(teams) -> list[RoundEntity]`.
   - Implemented `RoundRobinStrategy`, `SingleEliminationStrategy`, and `DoubleEliminationStrategy` behind this uniform interface.
2. **Factory Pattern (`BracketFactory`):**
   - Extracted strategy instantiation into `BracketFactory.get_strategy(tournament_format)` in `app/domain/services/bracket_factory.py`.
   - Refactored `BracketService` (`app/domain/services/bracket_service.py`) to validate participants (including `Either` / `Writer` support) and delegate format generation to the injected factory.

```python
# After (clean separation of concerns; adheres to SRP and OCP)
class BracketService:
    def __init__(self, factory: type[BracketFactory] = BracketFactory) -> None:
        self._factory = factory

    def generate(self, tournament_format: TournamentFormat, teams: list[TeamEntity]) -> list[RoundEntity]:
        validation = self.validate_participants(teams)
        if validation.is_left():
            assert isinstance(validation, Left)
            raise validation.value

        strategy = self._factory.get_strategy(tournament_format)
        return strategy.generate(teams)
```

---

## 3. Maintainability Metrics (Before vs. After)

| Metric | Before (`18c71aa`) | After (Strategy + Factory) | Improvement |
|---|---|---|---|
| **Cyclomatic Complexity (`BracketService.generate`)** | `5` (grows linearly per format) | `2` (constant regardless of format count) | `-60%`, decoupled from format growth |
| **Responsibilities in `BracketService`** | Validation + Branching + Instantiation | Validation + Delegation only | Clean SRP separation |
| **Adding a New Format (e.g., Swiss)** | Modify `BracketService` + couple to concrete class | Add new `BracketStrategy` subclass + register in `BracketFactory` | Zero edits to existing strategies or orchestration |
| **MTTR (Mean Time To Repair) on Format Bugs** | Must inspect shared branching service + all inline rules | Isolated to single strategy file + targeted unit suite | Faster root-cause isolation & lower regression risk |

---

## 4. Verification & Behavioral Equivalence

- All pre-existing unit tests (`tests/unit/domain/test_round_robin.py`, `tests/unit/domain/test_entities.py`) continue to pass without modification.
- Strategy selection, error handling (`ValidationError` on unsupported formats), and format-agnostic invariants (`n*(n-1)/2` for Round Robin, `n-1` for Single Elimination) are verified by `tests/unit/domain/test_bracket_factory.py`, `tests/unit/domain/test_single_elimination.py`, and `tests/unit/domain/test_properties.py`.
