verdict: PASS (every command exited 0 except backend/tests/docker/check_image.sh, exit 1, the known red the ticket excludes from the verdict; see Failures)
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

| command | exit | passed/failed/skipped |
|---|---|---|
| sh -c 'cd backend && poetry install --with dev' | 0 | n/a (lock unchanged) |
| sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/' | 0 (chain printed all three success lines) | ruff: all checks passed; format: 186 files already formatted; mypy: 57 source files, no issues |
| make test-unit | 0 (inferred from the completed pytest summary; wrapper exit not captured) | 1018 passed / 0 failed / 0 skipped (191 deselected) |
| python3 -m unittest discover -s tests/ci -p 'test_*.py' | 0 (prints OK) | 72 ran / 0 failed / 0 skipped |
| make test-integration (plain, services up) | 0 | 191 passed / 0 failed / 0 skipped (1018 deselected) |
| make test-integration PYTEST=... tests/integration/test_budget.py tests/integration/test_ledger_export.py | 0 | 26 passed / 0 failed / 0 skipped (test_budget.py 17, test_ledger_export.py 9, collected and passed) |
| make test-integration with COVERAGE_FILE=.coverage.integration --cov (CI form) | 0 | 191 passed / 0 failed / 0 skipped; `scripts/check_no_skips.sh` exit 0 |
| unit with COVERAGE_FILE=.coverage.unit pytest -m "not integration" --cov (CI form) | 0 | 1018 passed / 0 failed / 0 skipped |
| backend/scripts/coverage_gate.sh origin/master (CI form) | 0 | total 98.58% (limit 80); changed lines 99% of 490 (limit 90); missing changed lines: ledger_export.py 445, 461 |
| set -a && . ./.env.integration && ... python -m src.model_lifecycle | 0 | n/a (lifecycle ok) |
| ... python scripts/fit_gate.py --check | 0 | n/a (synthetic DEMO set, not a quality measurement) |
| ... python scripts/check_gate_committed.py | 0 | n/a (thresholds match RERANK_MODEL=gpt-6-luna) |
| bash scripts/check_no_litellm.sh | 0 | n/a |
| grep -r LLM_MONTHLY_HARD_STOP_USD backend/src .env.example docker-compose.yml | 1 (no match, prints nothing) | n/a |
| --slot compose -- bash tests/compose/check_compose.sh | 0 | all ok lines; "down -v left no containers or volumes" |
| --slot compose -- bash backend/tests/docker/check_image.sh | 1 (known red, excluded from verdict) | see Failures |
| git diff --name-only origin/master...HEAD -- frontend | n/a (empty) | frontend steps not run: no frontend change |

Not run listed in the header: frontend npm steps (no frontend diff). Non-plan checks not run: `tests/kong/check_kong.sh` (not in the plan's command list; no Kong file in this ticket's plan), `eval run --suite smoke` (no model behaviour or cassette change in the plan; not in the plan's command list). No cassette or live provider call was made.

Worktree `git status --short` after runs: clean. Docker: no containers, volumes or networks with the name sde-e2-t13 left (`docker ps -a`, `docker volume ls`, `docker network ls` empty).

## Failures

### backend/tests/docker/check_image.sh (exit 1, known red on origin/master, follow-up E2-T10-check-image-red-on-master; not part of the verdict)
Summary: `= 11 failed, 901 passed, 172 skipped, 2 deselected, 6 warnings, 33 errors in 47.70s =`, then `FAIL: pytest tests/ failed in dev image`. Log: /private/tmp/claude-501/s/498598513722/scratchpad/e2t13-image.log

The image lacks repo files and tools, so these fail inside the image only (not on the host runs above):
- FAILED tests/integration/test_generations.py::test_downgrade_of_0005: `new_database()` fixture fails in tests/test_migrations.py:90 (`CREATE DATABASE`) inside the image.
- FAILED tests/llm_gateway/test_retry.py::test_client_has_no_transport_retries: `/kong/Dockerfile` absent in image (test_retry.py:222).
- FAILED tests/test_service_gate.py (8 tests: test_make_deps_up_starts_postgres_kafka_and_migrate, test_make_wait_timeout_is_a_variable, test_make_deps_down_removes_containers_and_volumes, test_make_test_unit_deselects_integration, test_make_test_integration_requires_services_and_always_tears_down, test_make_test_integration_defaults_to_the_demo_env_file, test_make_test_integration_env_file_is_overridable_and_absolute, test_make_other_targets_default_to_dot_env): `make is required to check the Makefile` (shutil.which("make") is None in image).
- FAILED tests/test_service_gate.py::test_demo_env_file_boots_settings_without_real_secrets: `/.env.integration` not found (test_service_gate.py:407).
- ERROR (33, setup `assert None is not None`) in tests/integration/test_generations.py and tests/integration/test_retrieval_sql.py: the database setup fixture gets no database inside the image.
- 172 skipped in the image: services absent, so these are not the host skips (host integration run: 0 skipped).

## Not run
- tests/kong/check_kong.sh: not in the plan's command list; this ticket's plan touches no Kong file.
- eval run --suite smoke: not in the plan's command list; no cassette or prompt change in this ticket.
- Frontend npm ci, lint, typecheck, coverage, build: `git diff --name-only origin/master...HEAD -- frontend` printed nothing.
