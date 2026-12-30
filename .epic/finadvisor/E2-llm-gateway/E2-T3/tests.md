verdict: PASS
sha: 21e2ffbaae4a4d30b5d691beb22f292bedbd8d21

| command | exit | passed/failed/skipped |
|---|---|---|
| `sh -c 'cd backend && poetry install --with dev'` | 0 | n/a (install) |
| `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'` | 0 | n/a (lint, format, mypy: all passed, 0 issues in 32 files) |
| `make test-unit` | 0 | 591 / 0 / 0 (127 deselected as integration) |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | 0 | 66 / 0 / 0 |
| `make test-integration` (slot integration) | 0 | 127 / 0 / 0 (591 deselected) |
| `sh -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` | 0 | n/a (script checks, no pytest counts; fit gate and gate-committed printed ok) |
| `bash scripts/check_no_litellm.sh` | 0 | n/a (no output) |
| `sh -c 'cd backend && poetry run pytest tests/unit/test_import_rules.py tests/test_check_no_litellm.py -q'` (plan cmd 2) | 0 | 7 / 0 / 0 |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py' -v` (plan cmd 1) | 0 | 66 / 0 / 0 |
| `make test-unit` (plan cmd 4) | 0 | 591 / 0 / 0 |
| `make test-integration` (plan cmd 5, slot integration) | 0 | 127 / 0 / 0 |
| `make deps-up && . "$ENV_FILE" && bash scripts/check_pg_major.sh; make deps-down` (slot integration) | 0 | n/a (output: `check_pg_major: ok, PostgreSQL 17 (server_version_num=170010), image pgvector/pgvector:0.8.5-pg17`) |
| `actionlint` | 0 | n/a (no findings) |
| `git grep -n 'ci\.yml'` | 0 | n/a (matches as expected, see below) |
| `git status --porcelain --ignored .github` | 0 | n/a (empty: no `__pycache__` under `.github`) |
| `python3 <scratchpad>/compare_jobs.py` | 0 | n/a (`unchanged: 7 jobs, 8 env values`) |

Notes:
- Lint/format/mypy/CI-script/workflow checks have no pytest counts; the exit code is the result.
- The ci unittest run lists every acceptance-criteria name as `ok`: `test_gate_needs_all_jobs`, `test_no_workflow_path_filter`, `test_gate_results`, `test_changed_paths`, `test_changes_job_name`, `test_job_names_unique`, `test_workflow_basics`, `test_deploy_files_call_no_ingest_or_eval`, `test_move_has_no_path_skip`, `test_every_job_is_present`, `test_top_level_permissions_are_read_only`, plus the three `test_branch_rules` tests and `test_unexpected_get_stops_before_any_put`, `test_check_pg_major.RepoFilesTest.test_expected_major_file_holds_17`.
- `backend/tests/unit/test_import_rules.py` passed (2 tests, `test_import_rules` and `test_bad_import_fails`); `test_check_no_litellm.py` passed within the 7-test run.
- `git grep -n 'ci\.yml'` output matched the plan's Expected: `tests/ci/test_check_pg_major.py:41` and the `ci.yml`-is-gone assertion `tests/ci/test_ci_workflow.py:79`.
- Worktree was clean at the start and end of the run; `git add -A` was a no-op.
- The frontend diff against `origin/master` is empty, so the frontend steps did not run.
- `.github/scripts/branch_rules.py` was not run; only the stubbed-`gh` tests ran.
- Integration stack was torn down by the make target each time; no leftover containers from the runs.
- No PENDING (exit 3) occurred; no test call was run in the background.

## Failures
None.

## Not run
- `sh -c 'cd frontend && npm ci'` and the frontend lint, typecheck, coverage and build: not run, because `git diff --name-only origin/master...HEAD -- frontend` printed no file.
- `bash tests/compose/check_compose.sh`, `bash backend/tests/docker/check_image.sh`, `bash tests/kong/check_kong.sh`: not run, because the ticket does not change compose, Dockerfile or Kong files (plan's "Proven only by the PR's own CI run" note). Not in the plan's command list.
- `.github/scripts/branch_rules.py` against the real `gh`: not run, by design (plan criterion 9; only the stubbed-`gh` tests ran).
