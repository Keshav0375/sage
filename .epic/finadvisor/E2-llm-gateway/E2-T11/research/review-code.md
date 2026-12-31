verdict: FAIL deadline-not-held-on-hung-db
sha: 1622d86b08928ace29048b39b1056befc4c14bb1

Paths are under `backend/src/` unless they start with `tests/` (= `backend/tests/`). `pipeline.py`, `store.py`, `sse.py`, `turn_stream.py` are in `chat_pipeline/`.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| blocker | pipeline.py:353-354, 466-469 | `TURN_DEADLINE_S` is a cancel that must be honoured. A DB call being cancelled on a frozen database never returns. `_bounded` (800-815) guards save, put and settle only. | Real app, real Retriever, `TURN_DEADLINE_S=3`, Postgres paused at `reserve`: after 25 s (and 40 s in a first run) no `error`, `settle` = 0, turn task alive with `cancelling()=1` at `_searching` line 466, retrieval inside `session.execute` (retriever.py:168). It stayed so for about 18 minutes and ended only when I unpaused. The client gets pings for ever; the reservation is never settled. | Run `_stages` in its own task and use `asyncio.wait` with the deadline, as `_bounded` does: cancel, do not await, go on to fail/save/settle, and make `emit` ignore an ended turn. Test: a fake retriever that swallows the cancel and then waits for ever. |
| fix | pipeline.py:809-812, 373; main.py:55, 118 | An outer cancel during `settle` cancels the settle call (`finally: task.cancel()`). The shutdown grace (deadline + 5 s) is shorter than a turn's own tail (save 2 x 2 s, put 2 s, settle 2 s). | Probe: `settle` sleeping 0.2 s, `task.cancel()` while inside it: 0 completed settles. Reachable at shutdown for a turn that ends at its deadline with slow stores. Harmless with `AlwaysAllowBudget`; E2-T13 inherits it. Plan item 28 says settle also runs after a shutdown cancel. | For settle, do not cancel the call on an outer cancel (cancel only on the 2 s limit) and wait it out; or raise `SHUTDOWN_GRACE_S` to cover the tail and lengthen `stop_grace_period`. Add the test. |
| fix | pipeline.py:468 | No test that a cache hit cancels the retrieval (ticket stage 2). | Mutant `retrieval.cancel()` -> `pass`: 250 tests pass. A hit would then wait for the whole search. The code itself is right (probe with a real `pg_sleep`: cancelled, 0.03 s, 0 connections checked out). | A hit with a retriever that never returns; assert it was cancelled. |
| fix | store.py:61 | No test that refused or interrupted turns stay out of history. | Mutant dropping `status = 'complete'`: all 19 tests of `test_chat.py` pass. A half answer of a failed turn would go to the model as history. | In `test_history_rows` add a refused and an interrupted turn and assert the next `GatewayRequest.messages`. |
| fix | pipeline.py:372-375 | No test with a hanging `settle` (save and put have one). | Mutant removing `_bounded` around settle: 250 pass. With E2-T13's budget a hung store would keep the stream open. Current code is right (probe: ends after 2 s). | Add `settle` to `test_hanging_save_and_put_end`. |
| note | pipeline.py:356-357 | The `task.cancelling()` branch has no test (mutant survives). | Only the error code and log would change. | Optional test. |
| note | pipeline.py:771-778 | A cancel during `save` gives up the save with no retry. | Probe: 0 rows saved, seq 0 stays `running` until the E4-T7 worker. Only past the shutdown grace. | Same fix as the settle row. |
| note | pipeline.py:715, 370 | `done` is sent before the save (the order the ticket gives). | Probe: at `done`, 0 rows saved. A follow-up sent right then finds no history, so it is also treated as cacheable. | Tell E3 to send the next turn after the stream closes. |
| note | turn_stream.py:122-132 | `Last-Event-ID` above the last seq. | Finished turn: empty stream, no `done`/`error`. Failed: `error` with id 1000. Running with 999: 30 s wait, then `error` 1000 although the turn may be alive. No duplicate, no `done` after a gap. Only a bad client sends this. | None needed; E3 treats an empty stream as ended. |

## Criteria (ticket order)

| # | criterion | code path:line | test id | result |
|---|---|---|---|---|
| 1 | order, no citation before delta, 2 pings | pipeline.py:677-697; sse.py:32-53 | tests/chat_pipeline/test_sse_order.py::test_order_and_ping | met |
| 2 | refusal reasons, gateway not called | pipeline.py:423-426, 586-588, 700-709 | test_refusals.py::test_refusal_reasons | met |
| 3 | UNVERIFIED, partial | pipeline.py:677-716 | test_verify_gate.py::test_dropped_sentences | met |
| 4 | interrupted, replay, 409, Last-Event-ID, seq 0 | pipeline.py:300-301, 654-655; store.py:231-239, 274-330 | tests/integration/test_chat.py::test_failure_replay_resume | met |
| 5 | no cache row, key read once | pipeline.py:446-473, 650, 710-711, 779 | test_cache_rules.py::test_no_cache_write; test_chat.py::test_no_cache_write | met |
| 6 | passages only, three sources | pipeline.py:400-404, 664-669, 742-751 | test_retrieval_only.py::test_passages_only | met |
| 7 | epoch/gen, refused, source documents | pipeline.py:472, 784 | test_chat.py::test_cache_key_and_sources | met |
| 8 | DB down = 503 | store.py:217-220; api/chat.py:45-49 | test_chat.py::test_db_down | met (refused port; a frozen DB not run) |
| 9 | doc_version on as_of | retrieval/retriever.py SOURCE_META | test_chat.py::test_citation_version_on_as_of | met |
| 10 | steps, four tests | pipeline.py:241-253 | test_steps.py::test_each_stage_starts_and_ends, ::test_cache_hit_skips, ::test_refusal_and_passages_only, ::test_facts_hold_no_text | met |
| 11 | no exception text, schema current | pipeline.py:362-363; sse_schema.py; api/chat.py:45-46 | test_chat.py::test_no_exception_text; test_sse_schema.py::test_export_is_current | met |
| 12 | citation fields from store | pipeline.py:628-631, 719-739 | test_chat.py::test_citation_fields_from_store | met |
| 13 | new conversation once | store.py:214, 241-242 | test_chat.py::test_new_conversation | met |
| 14 | foreign conversation 404 | store.py:243-244 | test_chat.py::test_foreign_conversation_404 | met |
| 15 | meta.conversation_id | pipeline.py:255-264 | test_chat.py::test_meta_conversation_id | met |
| 16 | cache hit replay | pipeline.py:489-541 | test_chat.py::test_cache_hit_replay | met |
| 17 | similarity floor | retrieval/gate.py (no-score branch); pipeline.py:573-577 | test_gate_branch.py::test_similarity_floor | met |
| 18 | entries, TTL, heartbeat, gap, silence | turn_stream.py:42-132 | test_turn_stream.py::test_entries_gap_and_replay | met |
| 19 | Valkey stopped; foreign resume 404 | turn_stream.py:57-63, 119-132; pipeline.py:321-323 | test_chat.py::test_valkey_stopped, ::test_foreign_resume_404 | met |
| 20 | reserve first, settle once, refused | pipeline.py:389, 431-438, 372-375 | test_budget_calls.py::test_reserve_and_settle | met (see settle rows) |
| 21 | retry needs top_up | llm_gateway/gateway.py (stream, _top_up) | tests/llm_gateway/test_retry_top_up.py::test_retry_needs_top_up | met |
| 22 | deadline, settle, no held connection | pipeline.py:353-364, 483 | test_turn_limits.py::test_deadline_and_no_held_connection | met for a hung model; UNMET for a hung database (blocker) |
| 23 | shutdown waits; bounded by deadline | main.py:113-126 | test_chat.py::test_shutdown_waits_for_turns | met for a hung model; a hung database not bounded by TURN_DEADLINE_S |
| 24 | seq 0 expires_at | store.py:38-43, 228 | test_chat.py::test_seq0_expires_at | met |
| 25 | one outbox row, no text | store.py:313-329 | test_chat.py::test_turn_completed_outbox | met |
| 26 | embed started while get blocks | pipeline.py:461-464 | test_cache_rules.py::test_lookup_parallel_with_embed | met |
| 27 | gate with no score | retrieval/gate.py | tests/unit/test_gate.py::test_retrieval_only_branch | met |
| 28 | meta.message_id | pipeline.py:292, 259 | test_chat.py::test_meta_message_id | met |
| 29 | history rows | store.py:58-65, 279-312 | test_chat.py::test_history_rows | met (test gap above) |

## Mutations (copy from `git archive`; unit: chat_pipeline, llm_gateway, test_chat_route, test_lifespan)

| mutant | red test |
|---|---|
| no settle | test_reserve_and_settle, test_deadline_and_no_held_connection |
| no aclosing | test_reserve_and_settle |
| no gap check | test_entries_gap_and_replay |
| citation before delta | test_order_and_ping, test_cache_hit_skips |
| cache put on partial | test_no_cache_write, test_dropped_sentences |
| no heartbeat; silence never ends; raw Last-Event-ID | test_entries_gap_and_replay, test_last_event_id |
| no cancel branch; no save retry; no writer drain | test_cancel_during_stream, test_cancel_while_save_hangs, test_hanging_save_and_put_end |
| no egress check; no embed_gen check; degraded rerank cached; unknown source ok; all retryable | test_refusal_reasons, test_no_cache_write, test_similarity_floor, test_default_hook, test_guard_fails_closed |
| shutdown does not wait / does not cancel | test_shutdown_waits_for_turns |
| running=False (unit: no test fails) | test_concurrent_same_key |
| replay ignores after; body hash ignored | test_valkey_stopped, test_failure_replay_resume |
| settle unbounded; no retrieval cancel; no cancelling() check; no pending.cancel in sse.py | no test fails |
| history allows any status | no test fails |

## Checked and fine
- Unit suite 965 passed, 10 skipped; ruff, ruff format --check, mypy clean; `poetry check --lock` 0 for both locks; tests/ci 72 OK; check_compose exit 0; integration 151 passed on my own stack.
- Lock diff: fastapi 0.136.1 -> 0.168.1 and sse-starlette removed, nothing else, in both files.
- Repeated key and resume: before the first entry the reader blocks and accepts heartbeats `0-n`; after the save and before the last entry it reads the stream, then replays only seq > last from the row; no duplicate or out-of-order id; concurrent same key gives one gateway call.
- Save hung on a paused Postgres: stream ends with `done` after 4 s, settle = 1. Hanging settle: ends after 2 s. Cancel during save or stream: settle = 1, both queues get None. Writer drain cut at 2 s. Client disconnect: turn completes and settles. Abandoned store calls stay in `deps.turns` and their exception is read.
- gateway.py: retry conditions unchanged apart from the top-up; the cancel guard only acts with a pending cancel. retriever.py: added columns do not reach `Passage`. gate.py: the fit script path (`decide`) is unchanged; the only callers of `gate` are in the pipeline. config.py: `RERANK_CANDIDATES` now ge=6, intended. main.py: auth error envelope is the same body and headers. docker-compose.yml and .env.example carry the three keys.
- Worktree `git status --porcelain` empty; no `e2t11` container left.

## Not checked
- Frozen database at `open_turn`, `context`, `source_meta`, resume `seq0_status`/`replay`, and at `dispose_engine`: same session pattern as the blocker, only retrieval and save were run. A frozen Valkey (only stopped/fake).
- Security, AI behaviour and database parts: other reviewers.
- Real model, real Kong (`tests/integration` Kong tests use the stub), the built api image.
- Probes: `/private/tmp/claude-501/s/498598513722/scratchpad/rev.S3ym2S/copy/backend/tests/chat_pipeline/test_zz_probe.py`, `/private/tmp/claude-501/s/498598513722/scratchpad/rev.S3ym2S/copy/backend/tests/integration/test_zz_probe2.py` (scratch; probe_a ends in an AttributeError of its own stack printer after printing the result, and its teardown waits until Postgres is unpaused).
