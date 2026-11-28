# TourneyHub Defect Report & Defect Density

## Confirmed Defects Log

| ID | Summary | Severity | Root Cause | Status / Fix Reference | Regression Test |
|---|---|---|---|---|---|
| DEF-01 | Single/Double Elimination Round 1 bye generation on non-power-of-two team counts (`5+` teams) could emit empty `(None, None)` pairs | High | Bracket bye assignment did not eliminate completely empty padded pairings before Round 1 output | Fixed in PR `#16` (`f2a062c`) | `tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts`, `test_double_elimination_has_no_empty_round_one_pairs` |
| DEF-02 | `HeadToHeadTieBreaker` did not strictly scope mini-table comparison to the subset of tied teams | Medium | Tie-breaker included matches outside the tied subset when comparing teams equal on points and goal difference | Fixed in PR `#16` (`f2a062c`) | `tests/unit/domain/test_properties.py::test_true_head_to_head_tie_breaker_between_tied_teams` |
| DEF-03 | Monte Carlo `SimulationService` did not propagate winners across knockout rounds for Single Elimination | Medium | Simulation loop sampled match outcomes independently without advancing simulated winners into downstream elimination slots | Fixed in PR `#16` (`f2a062c`) | `tests/unit/domain/test_properties.py::test_simulation_single_elimination_and_convergence` |
| DEF-04 | Result correction (`PATCH /matches/{id}/result`) and optimistic locking (`409 Conflict`) required atomic downstream reset and `tournament.status` rollback (`finished` -> `in_progress`) | High | Correcting an earlier knockout match needed transactional downstream slot/score cleanup, status revert, and audit log emission | Fixed in PR `#17` (`4d2504d`) | `tests/regression/test_bracket_edge_cases.py::test_draw_rules_optimistic_locking_and_post_finish_correction_reset` |
| DEF-05 | Grafana volume mount in `docker-compose.yml` shadowed `/etc/grafana/provisioning/dashboards` with a non-existent host path, and `api`/`api-v2` raced on `alembic upgrade head` | Medium | Compose mounted `./infra/grafana/dashboards` over provisioned dashboards and started two containers running migrations concurrently | Fixed in PR `#23` (`76b7921`) | Verified via `docker compose config -q` |

> **Note:** For odd team counts (`3`, `5`, `7`), Single Elimination generates a power-of-two bracket tree where Round 1 bye slots auto-advance seeded teams so total playable matches stay `n - 1`; this is expected domain behavior, not a defect.

## Defect Density Calculation
- **Python Lines of Code in `app/` (`*.py`):** `4533` lines (`4.533 KLOC`, `90` files)
- **Total Confirmed Defects:** `5`

$$\text{Defect Density} = \frac{\text{Total Confirmed Defects}}{\text{KLOC (Thousands of Lines of Code in } \texttt{app/}\text{)}} = \frac{5}{4.533} \approx 1.103 \text{ defects/KLOC}$$