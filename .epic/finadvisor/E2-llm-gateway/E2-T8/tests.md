verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

| command | exit | passed/failed/skipped |
|---|---|---|
| 1. `sh -c 'cd backend && poetry install --with dev'` | 0 | n/a (install, lock up to date) |
| 2. `sh -c 'cd backend && poetry run pytest tests/unit/test_embed.py tests/unit/test_rerank.py tests/unit/test_generations_sql.py tests/unit/test_import_rules.py tests/unit/test_retrieval_static.py tests/llm_gateway tests/helpers tests/test_settings.py tests/test_service_gate.py tests/test_import_boundary.py tests/test_no_hardcoded_models.py -q'` | 0 | 482 / 0 / 1 (the skip is `tests/helpers/test_race_harness.py:297`, see Not run) |
| 3. `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'` | 0 | ruff: all checks passed, 138 files formatted; mypy: 41 files, no issues |
| 4. `make test-unit` | 0 | 871 / 0 / 0 (131 deselected, integration) |
| 8. `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | 0 | 71 / 0 / 0 (run before commands 5 to 7, see Failures) |
| 5. `make test-integration PYTEST='poetry run pytest tests/integration/test_retrieval_sql.py tests/integration/test_generations.py tests/integration/test_v3_schema.py tests/integration/test_embedding_cache_s3.py tests/integration/test_leak_matrix.py'` (slot integration) | 0 | 72 / 0 / 0 |
| 6. `make test-integration` (slot integration) | 0 | 131 / 0 / 0 (871 deselected, unit) |
| 7. `sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` | 0 | n/a (scripts); gate line: synthetic DEMO set, refusal precision 7/7; gate-committed: thresholds match RERANK_MODEL=rerank-3-lite |
| 9. `python3 -m unittest discover -s tests/kong -p 'test_*.py'` | 0 | 10 / 0 / 0 |
| 10. `bash scripts/check_no_litellm.sh` | 0 | n/a (script) |
| 11. `bash tests/compose/check_compose.sh` (slot compose) | 0 | n/a (script); printed `ok: api and kong share EMBED_MODEL` and `ok: alembic 0008, /healthz and /readyz 200`; down -v left no containers or volumes |
| 12. `bash tests/kong/check_kong.sh` (slot compose) | 0 | n/a (script); config offline false and true ok; all case_* ok incl. case_gzip; `ok: check_kong.sh all` |
| 13. `git grep --untracked -nE 'VOYAGE_(MAX_ATTEMPTS|BACKOFF_MS)|s_v1_voyage\.py' -- backend/src backend/tests docker-compose.yml .env.example` | 1 | prints nothing (exit 1 is the pass) |
| 14a. `sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='` | 0 | 871 / 0 / 0 |
| 14b. `env COVERAGE_FILE=.coverage.integration make test-integration PYTEST='poetry run pytest --cov --cov-fail-under=0 --cov-report='` (slot integration) | 0 | 131 / 0 / 0 |
| 14c. `sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'` | 0 | total 99.21% (gate 80); diff coverage 90 lines, 0 missing, 100% (gate 90) |

Per file (named in the ticket):
- `backend/tests/unit/test_embed.py`: 42 collected, all in run 2 (0 failed, 0 skipped in that run). Passed count taken from the collection, not a separate run.
- `backend/tests/integration/test_retrieval_sql.py`: 18 collected, passed in run 5 (0 failed, 0 skipped). Passed count from the collection.
- `backend/tests/integration/test_generations.py`: 16 collected, passed in run 5 (0 failed, 0 skipped). Passed count from the collection.
- `backend/tests/integration/test_v3_schema.py`: 6 collected, passed in run 5 (0 failed, 0 skipped). Passed count from the collection.
- `backend/tests/integration/test_embedding_cache_s3.py`: 3 collected, passed in run 5 (0 failed, 0 skipped). Passed count from the collection.

## Failures
None. Run order note: command 8 (`tests/ci`) was run as the 5th call, before commands 5, 6 and 7. Its result does not depend on the stack, so the order change does not change the result; it is recorded here, not hidden.

## Not run
- Command 2 skip, `backend/tests/helpers/test_race_harness.py::test_detects_and_reproduces_race` (line 297): marked `integration`, needs PostgreSQL, skipped because command 2 ran without the stack. It is not a new test (added in E0-T15). It passed in command 6 (131 passed with the stack up, 0 skipped).
- `backend/tests/docker/check_image.sh`: not a gate in plan.md (red on master, `follow-ups/E2-T10-check-image-red-on-master.md`).
- Frontend steps (`npm ci`, lint, typecheck, coverage, build): not in the plan's command list. The `git diff --name-only origin/master...HEAD -- frontend` check was not run.
- Latency, real quote accuracy and provider pass-through are not proven by these tests. They need a live run (E2-T2, E5-T10, E9-T1).

## Worktree
`git status --short` in `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T8` is empty at the end. HEAD is eab32b2. No file in the worktree was edited. `docker compose ls -a` shows no project and no `sde-e2-t8` container is left.
