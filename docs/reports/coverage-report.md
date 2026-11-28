# TourneyHub Test Coverage Report

## Execution Command
```powershell
python -m pytest -v --cov=app --cov-report=term-missing
```

## Full Pytest & Coverage Output
```text
============================= test session starts =============================
platform win32 -- Python 3.14.7, pytest-8.4.2, pluggy-1.7.0 -- <repo-root>\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: <repo-root>
plugins: anyio-4.16.0, cov-6.3.0
collecting ... collected 94 items

tests/integration/test_auth_api.py::test_register_organizer_and_captain_and_reject_duplicates_or_admin PASSED [  1%]
tests/integration/test_auth_api.py::test_login_profile_endpoints_and_admin_restriction PASSED [  2%]
tests/integration/test_results_api.py::test_round_robin_full_flow_standings_and_simulation_cache PASSED [  3%]
tests/integration/test_results_api.py::test_single_elimination_full_flow_and_winner_simulation PASSED [  4%]
tests/integration/test_tournaments_api.py::test_draft_visibility_and_lifecycle_transitions PASSED [  5%]
tests/integration/test_tournaments_api.py::test_team_registration_duplicates_and_captain_ownership PASSED [  6%]
tests/regression/test_bracket_edge_cases.py::test_odd_team_counts_round_robin_and_single_elimination[3] PASSED [  7%]
tests/regression/test_bracket_edge_cases.py::test_odd_team_counts_round_robin_and_single_elimination[5] PASSED [  8%]
tests/regression/test_bracket_edge_cases.py::test_odd_team_counts_round_robin_and_single_elimination[7] PASSED [  9%]
tests/regression/test_bracket_edge_cases.py::test_fewer_than_two_teams_duplicate_generation_and_invalid_transitions PASSED [ 10%]
tests/regression/test_bracket_edge_cases.py::test_draw_rules_optimistic_locking_and_post_finish_correction_reset PASSED [ 11%]
tests/test_core_api.py::test_health_endpoint PASSED                      [ 12%]
tests/test_core_api.py::test_auth_and_profile_flow PASSED                [ 13%]
tests/test_core_api.py::test_tournament_and_team_registration_flow PASSED [ 14%]
tests/test_core_api.py::test_cors_preflight_allows_react_frontend PASSED [ 15%]
tests/test_matches_api.py::test_generate_round_robin_even_teams_and_public_read PASSED [ 17%]
tests/test_matches_api.py::test_generate_round_robin_odd_teams_with_byes PASSED [ 18%]
tests/test_matches_api.py::test_generate_bracket_permissions_and_edge_cases PASSED [ 19%]
tests/test_results_and_standings_api.py::test_round_robin_results_standings_and_correction PASSED [ 20%]
tests/test_results_and_standings_api.py::test_single_elimination_progression_and_cascade_correction PASSED [ 21%]
tests/test_results_and_standings_api.py::test_optimistic_locking_rbac_and_validation_errors PASSED [ 22%]
tests/test_simulation_and_metrics_api.py::test_simulation_reproducibility_caching_history_and_invalidation PASSED [ 23%]
tests/test_simulation_and_metrics_api.py::test_simulation_single_elimination_finished_and_metrics PASSED [ 24%]
tests/test_simulation_and_metrics_api.py::test_simulation_rbac_and_validation_errors PASSED [ 25%]
tests/unit/domain/test_bracket_factory.py::test_factory_returns_round_robin PASSED [ 26%]
tests/unit/domain/test_bracket_factory.py::test_factory_returns_single_elimination PASSED [ 27%]
tests/unit/domain/test_bracket_factory.py::test_factory_returns_double_elimination PASSED [ 28%]
tests/unit/domain/test_bracket_factory.py::test_factory_rejects_unsupported_format PASSED [ 29%]
tests/unit/domain/test_bracket_factory.py::test_refactored_bracket_service_runs_all PASSED [ 30%]
tests/unit/domain/test_entities.py::test_user_and_tournament_enums PASSED [ 31%]
tests/unit/domain/test_entities.py::test_team_entity_creation PASSED     [ 32%]
tests/unit/domain/test_entities.py::test_match_entity_defaults PASSED    [ 34%]
tests/unit/domain/test_entities.py::test_standing_entity_defaults PASSED [ 35%]
tests/unit/domain/test_entities.py::test_domain_exceptions_can_be_raised PASSED [ 36%]
tests/unit/domain/test_monads_and_patterns.py::test_command_report_result_and_undo PASSED [ 37%]
tests/unit/domain/test_monads_and_patterns.py::test_command_rejects_draw_in_elimination PASSED [ 38%]
tests/unit/domain/test_monads_and_patterns.py::test_command_rejects_negative_score PASSED [ 39%]
tests/unit/domain/test_monads_and_patterns.py::test_observer_standings_updates_on_result PASSED [ 40%]
tests/unit/domain/test_monads_and_patterns.py::test_observer_bracket_progression PASSED [ 41%]
tests/unit/domain/test_monads_and_patterns.py::test_tournament_service_state_transitions PASSED [ 42%]
tests/unit/domain/test_monads_and_patterns.py::test_monad_either PASSED  [ 43%]
tests/unit/domain/test_monads_and_patterns.py::test_monad_maybe PASSED   [ 44%]
tests/unit/domain/test_monads_and_patterns.py::test_monad_writer PASSED  [ 45%]
tests/unit/domain/test_monads_and_patterns.py::test_monad_list PASSED    [ 46%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[2] PASSED [ 47%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[3] PASSED [ 48%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[4] PASSED [ 50%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[5] PASSED [ 51%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[6] PASSED [ 52%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[7] PASSED [ 53%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[8] PASSED [ 54%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[9] PASSED [ 55%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[10] PASSED [ 56%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[11] PASSED [ 57%]
tests/unit/domain/test_properties.py::test_round_robin_invariants_across_team_counts[12] PASSED [ 58%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[2] PASSED [ 59%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[3] PASSED [ 60%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[4] PASSED [ 61%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[5] PASSED [ 62%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[6] PASSED [ 63%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[7] PASSED [ 64%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[8] PASSED [ 65%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[9] PASSED [ 67%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[10] PASSED [ 68%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[11] PASSED [ 69%]
tests/unit/domain/test_properties.py::test_single_elimination_invariants_across_team_counts[12] PASSED [ 70%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[2] PASSED [ 71%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[3] PASSED [ 72%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[4] PASSED [ 73%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[5] PASSED [ 74%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[6] PASSED [ 75%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[7] PASSED [ 76%]
tests/unit/domain/test_properties.py::test_double_elimination_has_no_empty_round_one_pairs[8] PASSED [ 77%]
tests/unit/domain/test_properties.py::test_true_head_to_head_tie_breaker_between_tied_teams PASSED [ 78%]
tests/unit/domain/test_properties.py::test_standings_supports_walkover_matches PASSED [ 79%]
tests/unit/domain/test_properties.py::test_simulation_single_elimination_and_convergence PASSED [ 80%]
tests/unit/domain/test_properties.py::test_wired_monads_across_domain_services_and_commands PASSED [ 81%]
tests/unit/domain/test_round_robin.py::test_round_robin_even_teams PASSED [ 82%]
tests/unit/domain/test_round_robin.py::test_round_robin_odd_teams_with_byes PASSED [ 84%]
tests/unit/domain/test_round_robin.py::test_round_robin_rejects_single_team PASSED [ 85%]
tests/unit/domain/test_round_robin.py::test_round_robin_rejects_duplicates PASSED [ 86%]
tests/unit/domain/test_round_robin.py::test_bracket_service_round_robin PASSED [ 87%]
tests/unit/domain/test_simulation.py::test_simulation_already_finished_tournament PASSED [ 88%]
tests/unit/domain/test_simulation.py::test_simulation_reproducibility_with_seed PASSED [ 89%]
tests/unit/domain/test_single_elimination.py::test_single_elimination_power_of_two PASSED [ 90%]
tests/unit/domain/test_single_elimination.py::test_single_elimination_odd_teams_with_byes PASSED [ 91%]
tests/unit/domain/test_single_elimination.py::test_single_elimination_eight_teams PASSED [ 92%]
tests/unit/domain/test_single_elimination.py::test_single_elimination_validation PASSED [ 93%]
tests/unit/domain/test_single_elimination.py::test_bracket_service_single_elimination PASSED [ 94%]
tests/unit/domain/test_standings.py::test_standings_basic_calculation PASSED [ 95%]
tests/unit/domain/test_standings.py::test_standings_draw_points PASSED   [ 96%]
tests/unit/domain/test_standings.py::test_standings_goal_difference_tie_breaker PASSED [ 97%]
tests/unit/domain/test_standings.py::test_standings_head_to_head_tie_breaker PASSED [ 98%]
tests/unit/domain/test_standings.py::test_cached_standings_service_decorator PASSED [100%]

=============================== tests coverage ================================
_______________ coverage: platform win32, python 3.14.7-final-0 _______________

Name                                                       Stmts   Miss  Cover   Missing
----------------------------------------------------------------------------------------
app\__init__.py                                                0      0   100%
app\api\__init__.py                                            0      0   100%
app\api\deps.py                                               56      3    95%   38-39, 43
app\api\v1\__init__.py                                         0      0   100%
app\api\v1\endpoints\__init__.py                               0      0   100%
app\api\v1\endpoints\auth.py                                  24      1    96%   40
app\api\v1\endpoints\matches.py                               35      0   100%
app\api\v1\endpoints\simulations.py                           12      0   100%
app\api\v1\endpoints\standings.py                              8      0   100%
app\api\v1\endpoints\teams.py                                 39      5    87%   82-88, 102
app\api\v1\endpoints\tournaments.py                           33      0   100%
app\api\v1\endpoints\users.py                                 22      2    91%   31, 42
app\api\v1\router.py                                          10      0   100%
app\application\__init__.py                                    0      0   100%
app\application\use_cases\__init__.py                          7      0   100%
app\application\use_cases\_match_sync.py                      76      2    97%   119, 179
app\application\use_cases\correct_match_result.py            105     24    77%   43, 52, 59, 64, 69, 111-112, 135-137, 158, 161, 166, 172, 186, 200-208, 220
app\application\use_cases\generate_bracket.py                 40      2    95%   68-69
app\application\use_cases\get_bracket.py                      14      0   100%
app\application\use_cases\get_standings.py                    24      6    75%   42-48
app\application\use_cases\report_match_result.py              71      9    87%   57, 64, 74, 81, 113-114, 134-136
app\application\use_cases\run_simulation.py                   66      3    95%   92, 142-143
app\core\__init__.py                                           0      0   100%
app\core\config.py                                            16      0   100%
app\core\logging.py                                           11      0   100%
app\core\metrics.py                                           68      0   100%
app\core\permissions.py                                       26      1    96%   64
app\core\security.py                                          23      2    91%   51-52
app\domain\__init__.py                                         0      0   100%
app\domain\commands\__init__.py                                2      0   100%
app\domain\commands\report_result.py                          45      2    96%   73, 83
app\domain\entities.py                                        33      0   100%
app\domain\enums\__init__.py                                   5      0   100%
app\domain\enums\match_status.py                               6      0   100%
app\domain\enums\roles.py                                      5      0   100%
app\domain\enums\tournament_format.py                          5      0   100%
app\domain\enums\tournament_status.py                          8      0   100%
app\domain\exceptions.py                                      10      0   100%
app\domain\monads\__init__.py                                  5      0   100%
app\domain\monads\either.py                                   24      0   100%
app\domain\monads\list_monad.py                               16      0   100%
app\domain\monads\maybe.py                                    25      2    92%   28, 40
app\domain\monads\writer.py                                   15      0   100%
app\domain\services\bracket_factory.py                        16      0   100%
app\domain\services\bracket_service.py                        34      3    91%   26, 55-56
app\domain\services\simulation_service.py                     97     12    88%   29, 31, 55, 74, 112, 163, 171, 212-214, 232, 237
app\domain\services\standings_service.py                     100      6    94%   31, 38, 47-49, 57
app\domain\services\tournament_service.py                     73      8    89%   18, 42, 54, 101, 114, 119, 130, 136
app\domain\strategies\__init__.py                              8      0   100%
app\domain\strategies\bracket_strategy.py                     32      0   100%
app\domain\strategies\double_elimination.py                   32      2    94%   20, 24
app\domain\strategies\goal_difference.py                       6      0   100%
app\domain\strategies\head_to_head.py                         39      8    79%   25, 35-40, 43
app\domain\strategies\round_robin.py                          38      0   100%
app\domain\strategies\single_elimination.py                   31      0   100%
app\domain\strategies\tie_breaker_strategy.py                  7      1    86%   13
app\infrastructure\__init__.py                                 0      0   100%
app\infrastructure\cache\__init__.py                           2      0   100%
app\infrastructure\cache\simulation_cache.py                  35      0   100%
app\infrastructure\database\__init__.py                        0      0   100%
app\infrastructure\database\base.py                            2      0   100%
app\infrastructure\database\models\__init__.py                 7      0   100%
app\infrastructure\database\models\match_model.py             23      0   100%
app\infrastructure\database\models\round_model.py             13      0   100%
app\infrastructure\database\models\standing_model.py          21      0   100%
app\infrastructure\database\models\team_model.py              14      0   100%
app\infrastructure\database\models\tournament_model.py        20      0   100%
app\infrastructure\database\models\user_model.py              14      0   100%
app\infrastructure\database\session.py                        18      8    56%   15-16, 22, 27-32
app\infrastructure\repositories\__init__.py                    6      0   100%
app\infrastructure\repositories\match_repository.py           48      6    88%   88-92, 123
app\infrastructure\repositories\standing_repository.py        34      1    97%   41
app\infrastructure\repositories\team_repository.py            21      2    90%   29-30
app\infrastructure\repositories\tournament_repository.py      43      3    93%   30-31, 68
app\infrastructure\repositories\user_repository.py            29      3    90%   28-29, 53
app\infrastructure\workers\__init__.py                         2      0   100%
app\infrastructure\workers\simulation_worker.py               10      0   100%
app\main.py                                                   37      0   100%
app\schemas\__init__.py                                        8      0   100%
app\schemas\auth.py                                            9      0   100%
app\schemas\match.py                                          25      0   100%
app\schemas\simulation.py                                     11      0   100%
app\schemas\standing.py                                        4      0   100%
app\schemas\team.py                                            8      0   100%
app\schemas\tournament.py                                     14      0   100%
app\schemas\user.py                                            9      0   100%
----------------------------------------------------------------------------------------
TOTAL                                                       1990    127    94%
============================= 94 passed in 29.58s =============================
```

## Key Uncovered Branches Analysis
- **`app/infrastructure/database/session.py` (56%):** Automated `pytest` suites override `get_db` with an isolated in-memory SQLite session, so the PostgreSQL `get_engine` / `get_session_factory` / `get_db` helpers execute during live Uvicorn and Docker Compose runs rather than unit/integration tests.
- **`app/application/use_cases/correct_match_result.py` (77%):** Uncovered lines correspond mainly to defensive guard branches (missing tournament/match lookups, invalid score/status edge cases, and non-applicable walkover/draw paths).
- **`app/application/use_cases/get_standings.py` (75%):** Uncovered lines cover defensive fallback branches when standings rows are computed dynamically or missing cached entries.
- **`app/domain/strategies/head_to_head.py` (79%):** Remaining uncovered branches cover multi-way tie sub-comparisons where goal difference already breaks the tie earlier in the pipeline.
