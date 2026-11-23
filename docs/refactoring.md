# LC11 Refactoring Report: BracketService Strategy & Factory Pattern

## 1. What was the problem? (Code Smell)
In the initial version of `BracketService`, the tournament format was checked using hardcoded `if/elif` statements:

```python
# Before (code smell: violated Open/Closed Principle)
class BracketService:
    def generate(self, tournament_format: TournamentFormat, teams: list[TeamEntity]):
        if tournament_format == TournamentFormat.ROUND_ROBIN:
            return RoundRobinStrategy().generate(teams)
        elif tournament_format == TournamentFormat.SINGLE_ELIMINATION:
            return SingleEliminationStrategy().generate(teams)
        else:
            raise ValidationError(...)
```

Every time we wanted to add a new tournament format (like double elimination or swiss system), we had to edit and modify `BracketService` directly, which violates the **Open/Closed Principle (OCP)**.

---

## 2. The Refactoring
We applied two Gang of Four (GoF) design patterns:
1. **Strategy Pattern (`BracketStrategy`):**
   - Created `BracketStrategy` abstract base class defining `generate(teams) -> list[RoundEntity]`.
   - Both `RoundRobinStrategy` and `SingleEliminationStrategy` inherit from `BracketStrategy`.
2. **Factory Pattern (`BracketFactory`):**
   - Decoupled strategy instantiation into `BracketFactory.get_strategy(tournament_format)`.
   - `BracketService` now delegates strategy creation to the factory and calls `strategy.generate(teams)`.

```python
# After (clean: adheres to OCP and SRP)
class BracketService:
    def __init__(self, factory: type[BracketFactory] = BracketFactory):
        self._factory = factory

    def generate(self, tournament_format: TournamentFormat, teams: list[TeamEntity]):
        if not teams or len(teams) < 2:
            raise ValidationError("at least 2 teams are required")
        strategy = self._factory.get_strategy(tournament_format)
        return strategy.generate(teams)
```

---

## 3. Verification & Safety
All existing unit tests (`test_round_robin.py` and `test_single_elimination.py`) pass without modification, proving that the refactoring changed zero external behavior while making the design clean and extensible.
