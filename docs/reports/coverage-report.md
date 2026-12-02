```markdown
# TourneyHub Test Coverage Report

## Execution Command
```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-fail-under=85 --cov-report=term-missing
```

## Latest Test & Coverage Summary
- **Tests Collected & Passed:** 143 passed across unit, property-based, integration, regression, architecture, and NFR suites.
- **Lint Status** *(ruff check app tests migrations scripts)*: Passed with 0 errors.
- **Total Statements in** *app/*: *2804* (*216* missed)
- **Overall Coverage:** *92.30%* (exceeds the *85%* required gate)

## Key Uncovered Branches Analysis
- *app/infrastructure/cache/simulation_cache.py* (50%): Redis client paths (REDIS_URL connection, pipeline writes, invalidation, and scan/delete) are exercised in the Docker Compose stack with redis:7-alpine, while SQLite pytest runs exercise the in-memory fallback path.

- *app/infrastructure/database/session.py* (56%): Automated pytest suites override get_db with an isolated in-memory SQLite session, so PostgreSQL engine/session helpers run primarily during live Uvicorn and Docker Compose execution.

- *app/application/use_cases/correct_match_result.py* (80%): Uncovered lines correspond mainly to defensive guard branches (missing tournament/match lookups, invalid score/status edge cases, and non-applicable walkover/draw paths).

- *app/domain/strategies/head_to_head.py* (79%): Remaining uncovered branches cover multi-way tie sub-comparisons where goal difference already breaks the tie earlier in the pipeline.

- *app/application/use_cases/run_simulation.py* (91%): Uncovered lines guard invalid hypothetical payloads (duplicate/bye/unassigned match_id edge cases and worker Left error paths).


==================================================================== test session starts =====================================================================
platform win32 -- Python 3.14.7, pytest-8.4.2, pluggy-1.7.0
rootdir: C:\Users\tural\Desktop\UFAZ\PY_files\Software Engineering\Project\Software-Engineering-Project
plugins: anyio-4.16.0, cov-6.3.0
collected 143 items                                                                                                                                           

tests\integration\test_auth_api.py ..                                                                                                                   [  1%]
tests\integration\test_results_api.py ...                                                                                                               [  3%]
tests\integration\test_tournaments_api.py ..                                                                                                            [  4%]
tests\regression\test_bracket_edge_cases.py .....                                                                                                       [  8%]
tests\regression\test_security_and_business_bugs.py .........                                                                                           [ 14%]
tests\test_advanced_features_api.py ....                                                                                                                [ 17%]
tests\test_core_api.py ....                                                                                                                             [ 20%]
tests\test_engineering_hardening.py ....                                                                                                                [ 23%]
tests\test_matches_api.py ...                                                                                                                           [ 25%]
tests\test_results_and_standings_api.py ...                                                                                                             [ 27%]
tests\test_simulation_and_metrics_api.py ...                                                                                                            [ 29%]
tests\unit\domain\test_bracket_factory.py .....                                                                                                         [ 32%]
tests\unit\domain\test_double_elimination.py ..................                                                                                         [ 45%]
tests\unit\domain\test_entities.py .....                                                                                                                [ 48%]
tests\unit\domain\test_monads_and_patterns.py ..........                                                                                                [ 55%]
tests\unit\domain\test_patterns_and_monads.py ......                                                                                                    [ 60%]
tests\unit\domain\test_properties.py .................................                                                                                  [ 83%]
tests\unit\domain\test_round_robin.py .....                                                                                                             [ 86%]
tests\unit\domain\test_simulation.py ..                                                                                                                 [ 88%]
tests\unit\domain\test_single_elimination.py .....                                                                                                      [ 91%]
tests\unit\domain\test_standings.py .....                                                                                                               [ 95%]
tests\unit\test_architecture.py ....                                                                                                                    [ 97%]
tests\unit\test_performance_nfr.py ...                                                                                                                  [100%]

======================================================================= tests coverage =======================================================================
______________________________________________________ coverage: platform win32, python 3.14.7-final-0 _______________________________________________________

Name                                                       Stmts   Miss  Cover   Missing
----------------------------------------------------------------------------------------
app\__init__.py                                                0      0   100%
app\api\__init__.py                                            0      0   100%
app\api\deps.py                                               60      2    97%   39-40
app\api\v1\__init__.py                                         0      0   100%
app\api\v1\endpoints\__init__.py                               0      0   100%
app\api\v1\endpoints\auth.py                                  29      4    86%   35-37, 48
app\api\v1\endpoints\features.py                               9      0   100%
app\api\v1\endpoints\matches.py                               64      2    97%   121, 129
app\api\v1\endpoints\simulations.py                           26      0   100%
app\api\v1\endpoints\standings.py                              8      0   100%
app\api\v1\endpoints\teams.py                                 76      7    91%   66-68, 104, 130, 176, 200
app\api\v1\endpoints\tournaments.py                           65      0   100%
app\api\v1\endpoints\users.py                                 27      4    85%   32, 39-41
app\api\v1\router.py                                          11      0   100%
app\application\__init__.py                                    0      0   100%
app\application\use_cases\__init__.py                          7      0   100%
app\application\use_cases\_match_sync.py                      80      2    98%   136, 196
app\application\use_cases\correct_match_result.py            165     33    80%   49, 58, 65, 70, 75, 118-119, 158-160, 185, 238, 241, 265-270, 305, 308, 313, 319, 333, 347-355, 367
app\application\use_cases\export_tournament.py                45      0   100%
app\application\use_cases\generate_bracket.py                 43      2    95%   69-70
app\application\use_cases\get_bracket.py                      14      0   100%
app\application\use_cases\get_standings.py                    28      1    96%   46
app\application\use_cases\report_match_result.py              76      9    88%   58, 65, 75, 82, 114-115, 153-155
app\application\use_cases\run_simulation.py                  124     11    91%   123, 136, 146, 170-173, 211-212, 259, 325-326
app\core\__init__.py                                           0      0   100%
app\core\config.py                                            27      0   100%
app\core\features.py                                           4      0   100%
app\core\logging.py                                           11      0   100%
app\core\metrics.py                                           68      0   100%
app\core\permissions.py                                       33      3    91%   73, 76, 87
app\core\security.py                                          30      3    90%   19, 60-61
app\core\version.py                                            1      0   100%
app\domain\__init__.py                                         0      0   100%
app\domain\commands\__init__.py                                2      0   100%
app\domain\commands\report_result.py                          78      3    96%   54, 100, 110
app\domain\entities.py                                        41      0   100%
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
app\domain\services\simulation_service.py                    170     18    89%   30, 32, 36, 60, 62, 81, 154, 241, 250, 303-305, 328, 337, 396-399
app\domain\services\standings_service.py                     100      6    94%   31, 38, 47-49, 57
app\domain\services\tournament_service.py                    109      8    93%   18, 57, 79, 165, 178, 183, 194, 200
app\domain\strategies\__init__.py                              8      0   100%
app\domain\strategies\bracket_strategy.py                     32      0   100%
app\domain\strategies\double_elimination.py                  125      6    95%   23, 28, 33, 51, 107, 111
app\domain\strategies\goal_difference.py                       6      0   100%
app\domain\strategies\head_to_head.py                         39      8    79%   25, 35-40, 43
app\domain\strategies\round_robin.py                          38      0   100%
app\domain\strategies\single_elimination.py                   31      0   100%
app\domain\strategies\tie_breaker_strategy.py                  7      1    86%   13
app\infrastructure\__init__.py                                 0      0   100%
app\infrastructure\cache\__init__.py                           2      0   100%
app\infrastructure\cache\simulation_cache.py                 109     54    50%   18, 39-49, 53, 57, 60-65, 71-81, 114-137, 149-155, 164-169
app\infrastructure\database\__init__.py                        0      0   100%
app\infrastructure\database\base.py                            2      0   100%
app\infrastructure\database\models\__init__.py                 8      0   100%
app\infrastructure\database\models\audit_log_model.py         14      0   100%
app\infrastructure\database\models\match_model.py             23      0   100%
app\infrastructure\database\models\round_model.py             13      0   100%
app\infrastructure\database\models\standing_model.py          21      0   100%
app\infrastructure\database\models\team_model.py              14      0   100%
app\infrastructure\database\models\tournament_model.py        21      0   100%
app\infrastructure\database\models\user_model.py              15      0   100%
app\infrastructure\database\session.py                        18      8    56%   15-16, 22, 27-32
app\infrastructure\repositories\__init__.py                    7      0   100%
app\infrastructure\repositories\audit_log_repository.py       22      3    86%   42-44
app\infrastructure\repositories\match_repository.py           48      6    88%   88-92, 123
app\infrastructure\repositories\standing_repository.py        34      1    97%   41
app\infrastructure\repositories\team_repository.py            26      2    92%   44-45
app\infrastructure\repositories\tournament_repository.py      61      4    93%   35-36, 73, 94
app\infrastructure\repositories\user_repository.py            30      0   100%
app\infrastructure\workers\__init__.py                         2      0   100%
app\infrastructure\workers\simulation_worker.py               10      0   100%
app\main.py                                                   67      0   100%
app\schemas\__init__.py                                       10      0   100%
app\schemas\audit.py                                           4      0   100%
app\schemas\auth.py                                           21      0   100%
app\schemas\features.py                                        2      0   100%
app\schemas\match.py                                          25      0   100%
app\schemas\simulation.py                                     27      0   100%
app\schemas\standing.py                                        4      0   100%
app\schemas\team.py                                           16      0   100%
app\schemas\tournament.py                                     22      0   100%
app\schemas\user.py                                           15      0   100%
----------------------------------------------------------------------------------------
TOTAL                                                       2804    216    92%
Required test coverage of 85% reached. Total coverage: 92.30%
==================================================================== 143 passed in 47.63s ====================================================================