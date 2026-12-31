verdict: PASS
sha: 88d58d92d558c905397ebb3e2a2932748510e5d9

| command | exit | passed/failed/skipped |
|---|---|---|
| `sh -c 'cd backend && poetry check --lock && poetry install --with dev'` | 0 | n/a (lock consistent, "No dependencies to install or update") |
| `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'` | 0 | ruff: all checks passed, 171 files formatted; mypy: no issues in 51 source files |
| `make test-unit` | 0 | 978 passed, 0 failed, 0 skipped, 151 deselected |
| `make test-integration` (slot integration) | 0 | 151 passed, 0 failed, 0 skipped, 978 deselected |
| `sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='` | 0 | 978 passed, 0 failed, 0 skipped, 151 deselected |
| `make test-integration PYTEST='env COVERAGE_FILE=.coverage.integration poetry run pytest --cov --cov-fail-under=0 --cov-report='` (slot integration) | 0 | 151 passed, 0 failed, 0 skipped, 978 deselected |
| `sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'` | 0 | total 98.98% (limit 80); changed lines 99% (limit 90), 10 missing of 1077 |
| `sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` | 0 | no pytest; gate-committed: thresholds match RERANK_MODEL=gpt-6-luna (synthetic demo set) |
| `bash scripts/check_no_litellm.sh` | 0 | no output |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | 0 | 72 ran, 0 failed, OK |
| `python3 -m unittest discover -s tests/kong -p 'test_*.py'` | 0 | 16 ran, 0 failed, OK |
| `tests/compose/check_compose.sh` (slot compose) | 0 | all `ok:` lines; stack up and healthy, migrate exited 0, down -v clean, second project ran side by side |

Collection check: `pytest --collect-only -q` over `backend/` gives 1127 collected, 2 deselected by the default config. Unit run 978 + integration run 151 = 1129, so every collected test passed in one of the two runs.

Acceptance test names (all found in collection and passed):
- test_sse_order.py::test_order_and_ping (criterion 1)
- test_refusals.py::test_refusal_reasons, ::test_no_sentence_is_unverified, ::test_guard_fails_closed
- test_verify_gate.py::test_dropped_sentences, ::test_default_hook, ::test_truncated_is_partial
- integration/test_chat.py::test_failure_replay_resume, ::test_no_cache_write, ::test_cache_key_and_sources, ::test_db_down, ::test_citation_version_on_as_of, ::test_no_exception_text, ::test_citation_fields_from_store, ::test_new_conversation, ::test_foreign_conversation_404, ::test_meta_conversation_id, ::test_cache_hit_replay, ::test_valkey_stopped, ::test_foreign_resume_404, ::test_shutdown_waits_for_turns, ::test_seq0_expires_at, ::test_turn_completed_outbox, ::test_meta_message_id, ::test_history_rows, ::test_concurrent_same_key (19 of 19 in test_chat.py)
- chat_pipeline/test_cache_rules.py::test_no_cache_write, ::test_lookup_parallel_with_embed
- chat_pipeline/test_retrieval_only.py::test_passages_only, ::test_at_most_six_sources
- chat_pipeline/test_steps.py::test_each_stage_starts_and_ends, ::test_cache_hit_skips, ::test_refusal_and_passages_only (6 parametrized rows), ::test_facts_hold_no_text
- chat_pipeline/test_gate_branch.py::test_similarity_floor (5 parametrized rows)
- chat_pipeline/test_turn_stream.py::test_entries_gap_and_replay, ::test_pack_rebuild_roundtrip, ::test_last_event_id
- chat_pipeline/test_turn_limits.py::test_deadline_and_no_held_connection, ::test_cancel_while_save_hangs[first|retry], ::test_cancel_during_stream, ::test_hanging_save_and_put_end[save|put|settle]
- chat_pipeline/test_budget_calls.py::test_reserve_and_settle, ::test_gateway_request_fields, ::test_ids_on_rerank_request
- chat_pipeline/test_sse_schema.py::test_export_is_current
- chat_pipeline/test_sse_frames.py::test_ping_only_on_silence
- chat_pipeline/test_quote_offsets.py::test_offsets_map_back
- llm_gateway/test_retry_top_up.py::test_retry_needs_top_up
- llm_gateway/test_retry.py::test_cancel_survives_a_failing_close[cancel|deadline]
- llm_gateway/test_budget.py::test_turn_amount_and_always_allow
- llm_gateway/test_transport_ledger.py::test_aclosing_writes_the_row_before_exit
- unit/test_gate.py::test_retrieval_only_branch
- unit/test_chat_route.py::test_http_errors, ::test_stream_headers
- test_lifespan.py::test_lifespan_builds_and_closes_the_clients
- test_settings.py::test_chat_settings, ::test_rerank_defaults

Named in the ticket but not a pytest id: `test_chat.py::test_no_exception_text` is listed under criterion 11 and `C/test_sse_schema.py::test_export_is_current` is the schema check; both passed.

## Failures
None.

## Not run
- Frontend commands (`npm ci`, lint, typecheck, coverage, build): `git diff --name-only origin/master...HEAD -- frontend` printed nothing, so they are not required.
- `bash backend/tests/docker/check_image.sh` and `bash tests/kong/check_kong.sh`: not in the plan's "Commands to prove it"; not run.
- Live OpenAI calls and the E9-T1 live run: out of scope for this ticket (no paid calls).

## Worktree state at end
`git status --short` is empty; `git rev-parse HEAD` is 88d58d92d558c905397ebb3e2a2932748510e5d9.
