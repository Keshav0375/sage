verdict: PASS
sha: f364af575964e6480a1cd5a08f2f843267bd0208

All runs below are this checker's own (`worktree.py run E2-T7`), 2026-12-30. origin/master 79f2f17 (fetched) is the merge base.
`T/` = `backend/tests/llm_gateway/`. "3 files" = `REPLAY_STRICT=1 pytest` of test_prices, test_transport_ledger, test_cassettes: 48 passed, 0 skipped.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. terra 0.00839 / 0.01055 USD; every price row | met | 3 files: `test_answered_request_cost`, `test_cache_write_price`, `test_every_model` x4 passed; T/test_prices.py:19-41 assert those literals and the ticket's table |
| 2. stream, embeddings, aux each append one row with provider, model, tokens, cost, request_id | met | `test_stream_and_post_json_append` passed; asserts the exact list of three rows |
| 3. interrupted: one row, out 1200, in ceil(bytes/3), estimated, warning; 500 appends none | met | `test_interrupted_stream_upper_bound` passed; bytes taken from the request really sent; row count stays 1 after the 500 |
| 4. fa_app reads back ids and month; default month; NULL ids; contextvar ids reach the row | met | `test_llm_ledger.py::test_append_new_columns` PASSED on the live integration Postgres (connects as `fa_app`); `test_ids_from_contextvars` passed |
| 5. raising ledger: all events arrive, log has request id and no answer text | met | `test_append_failure_does_not_fail_call` passed. Own probe with the real log config and a real `Ledger` on a dead port: 6 of 6 events equal; only log line `ledger_append_failed` with `request_id: req-1`, `ConnectionRefusedError`; no "Alpha", "Beta", "q one", "q two" in stdout |
| 6. seven cassettes replay strict; no credential words | met | `test_all_replay_offline` x7 passed with `REPLAY_STRICT=1`; `grep -ril 'authorization\|api-key' backend/tests/fixtures/cassettes` printed nothing (exit 1) |
| 7. unpriced model billed as sol, logs an error | met | `test_unpriced_model_billed_as_sol` passed (0.01678 / 0.0211, level error) |

## Extra checks
| check | result | evidence |
|---|---|---|
| migration number, backfill, up/down/up | met | head on origin/master is `0006_drop_answer_cache.py`; new is 0007, down_revision 0006. Own probe on a new database: 3 rows inserted at 0006, `upgrade head` gave months 2026-03-01, 2026-06-01, 2026-12-01 (UTC edges); `downgrade base` left no alembic row and no `llm_ledger`; `upgrade head` gave 0007 again. `month` NOT NULL, `estimated` false default, ids nullable, RLS still enabled and forced. `test_backfill_as_owner` PASSED |
| one row per response with usage, also on retries; interrupted 2xx gives one estimated row | met | `test_retry_gives_one_row_per_2xx` (429, 500: one row; drop before first token: estimated row + real row, two 2xx responses), `test_cancel_*`, `test_consumer_closes_*`, `test_close_failure_still_appends`; criterion 3 |
| raising ledger | met | criterion 5 |
| cassettes replay; docs say hand-made | met | criterion 6; docs/testing.md "The OpenAI cassettes are UNVERIFIED (hand-made, not recorded)" |
| no credential words, scope, clean tree | met | criterion 6; 29 files, all in the ticket or decision D6 (head pins, test_v3_schema, leak matrix month); no budget, grant, policy or Langfuse code; `git status --porcelain` empty at the end |

## Gates
- `make test-unit` 863 passed; `make test-integration` 129 passed; ruff, format, mypy clean; `tests/ci` 71 OK.
- Coverage gate: changed lines 145, missing 0 (100%).
- `check_compose.sh`: alembic 0007, `down -v` left nothing. `check_no_litellm.sh` ran.
- Diff: no secret pattern, `.env`, TODO/FIXME, skip/xfail or removed file; no Claude attribution in the two commits. HEAD equals the sha in tests.md and review.md.
- New `type: ignore[method-assign]` in transport.py (wraps `response.aiter_bytes`) and a few `noqa`/`type: ignore` in the new tests: needed for the patch and fixtures, no gate weakened.
- Not re-run here: `check_kong.sh` (no Kong file in the diff; tests.md has it), `check_image.sh` (red on master, only its head string changed), model lifecycle / fit gate scripts.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- UNVERIFIED until E9-T1: cassettes against real OpenAI; cache writes counted inside `prompt_tokens`; `usage` chunk has `choices: []` through Kong; bytes/3 as an upper bound.
- CI green: ship.py waits for it.
- E2-T13 and others: review.md notes 1 to 10 (drain and cap pending writes, frozen database, unparsable id drops the row).
