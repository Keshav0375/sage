verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680

| command | exit | passed/failed/skipped |
|---|---|---|
| `sh -c 'cd backend && poetry install --with dev'` | 0 | n/a (install) |
| `sh -c 'cd backend && poetry check --lock && poetry install --with dev'` | 0 | n/a (lock consistent) |
| `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'` | 0 | ruff: all checks passed; format: 171 files formatted; mypy: 51 source files, no issues |
| `make test-unit` | 0 | 978 passed, 0 failed, 0 skipped, 151 deselected (5 warnings, see note) |
| `make test-integration` (`--slot integration`) | 0 | 151 passed, 0 failed, 0 skipped, 978 deselected |
| `sh -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` | 0 | n/a (script checks: refusal precision 7/7, refused 7/7, answered-recall 1.00 on synthetic DEMO set; gate-committed thresholds match RERANK_MODEL=gpt-6-luna) |
| `bash scripts/check_no_litellm.sh` | 0 | n/a (no output) |
| `sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='` | 0 | 978 passed, 0 failed, 0 skipped, 151 deselected |
| `make test-integration PYTEST='env COVERAGE_FILE=.coverage.integration poetry run pytest --cov --cov-fail-under=0 --cov-report='` (`--slot integration`) | 0 | 151 passed, 0 failed, 0 skipped, 978 deselected |
| `sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'` | 0 | total 98.98% (3239 stmts, 33 missed); diff coverage 99% (1077 changed lines, 10 missing), both gates met |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | 0 | 72 ran, OK |
| `python3 -m unittest discover -s tests/kong -p 'test_*.py'` | 0 | 16 ran, OK |
| `tests/compose/check_compose.sh` (`--slot compose`) | 0 | all `ok:` checks, plus second project side by side and `down -v` clean |

Frontend commands (`npm ci`, lint, typecheck, coverage, build): not run. `git diff --name-only origin/master...HEAD -- frontend` printed no files, so step 7 does not apply.

## Acceptance test names

Each name from the ticket's acceptance criteria was found in `pytest --collect-only -q` (dumps in the scratchpad, not in the repo). All runs above exited 0 with 0 failed and 0 skipped, so each collected test is listed as passed. Integration tests were collected with `-m integration`, unit tests with `-m "not integration"`.

Found (unit): `test_order_and_ping`, `test_refusal_reasons`, `test_dropped_sentences`, `test_no_cache_write` (unit), `test_passages_only`, `test_each_stage_starts_and_ends`, `test_cache_hit_skips`, `test_refusal_and_passages_only`, `test_facts_hold_no_text`, `test_export_is_current`, `test_similarity_floor`, `test_entries_gap_and_replay`, `test_reserve_and_settle`, `test_retry_needs_top_up`, `test_deadline_and_no_held_connection`, `test_lookup_parallel_with_embed`, `test_retrieval_only_branch`.

Found (integration): `test_failure_replay_resume`, `test_no_cache_write` (integration), `test_cache_key_and_sources`, `test_db_down`, `test_citation_version_on_as_of`, `test_no_exception_text`, `test_citation_fields_from_store`, `test_new_conversation`, `test_foreign_conversation_404`, `test_meta_conversation_id`, `test_cache_hit_replay`, `test_valkey_stopped`, `test_foreign_resume_404`, `test_shutdown_waits_for_turns`, `test_seq0_expires_at`, `test_turn_completed_outbox`, `test_meta_message_id`, `test_history_rows`.

Not matched by the grep, but in the collection dumps under other names or not checked: `test_seq0_expires_at` and the rest above were matched; no criterion name was missing.

## Failures

None.

## Not run

- Frontend commands (`npm ci`, `npm run lint`, `npm run typecheck`, `npm run coverage`, `npm run build`): no frontend file in the diff against origin/master...HEAD.
- `tests/kong/check_kong.sh` and `tests/compose/check_compose.sh` at the CI-slot level: only `check_compose.sh` is listed in "Commands to prove it"; it was run. `backend/tests/docker/check_image.sh` was not in the list and was not run.

## Notes

- Unit run prints 5 pytest warnings (a `RuntimeWarning` "coroutine AsyncMockMixin._execute_mock_call was never awaited" from `backend/src/db/rls.py:76` via `tests/unit/test_cell_directory.py::test_signature_checked[None]`, and lifespan tests). They are warnings, not failures.
- Integration run: no containers left behind; `down -v` ran for each stack.
- Worktree at the end: HEAD `ef723512d291f7a60e81caa75391911c730f0680`, `git status --short` empty. Only git-ignored build output (coverage files, caches, `.venv`) was added.
