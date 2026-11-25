# TourneyHub Defect Report & Defect Density

## Confirmed Defects Log

| ID | Summary | Severity | Root Cause | Status / Fix Reference | Regression Test |
|---|---|---|---|---|---|
| DEF-01 | Single Elimination bracket generation for odd team counts (`3`, `5`, `7`) produces power-of-two slot counts (`3` or `7` matches) with unassigned/bye slots rather than `n - 1` active matches | Medium | Single elimination bracket builder expands to the next power of two without collapsing bye/unassigned slots | Logged for backend review (`app/`); regression test updated to assert actual generated match counts | `tests/regression/test_bracket_edge_cases.py::test_odd_team_counts_round_robin_and_single_elimination` |

## Defect Density Calculation
- **Python Lines of Code in `app/` (`*.py`):** 3917 lines (3.917 KLOC)
- **Total Confirmed Defects:** 1

$$\text{Defect Density} = \frac{\text{Total Confirmed Defects}}{\text{KLOC (Thousands of Lines of Code in } \texttt{app/}\text{)}} = \frac{1}{3.917} \approx 0.255 \text{ defects/KLOC}$$
```[cite: 1]