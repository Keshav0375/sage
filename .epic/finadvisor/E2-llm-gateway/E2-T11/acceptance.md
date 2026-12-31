verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680

Paths are under `backend/` of the E2-T11 worktree. `git diff 88d58d9 ef72351` touches only `tests/conftest.py`, `tests/integration/conftest.py` and `tests/integration/test_chat.py` (14 added, 4 removed); nothing under `src/`. Run by this acceptance check at ef72351:
- unit: `pytest tests/chat_pipeline tests/llm_gateway tests/unit/{test_gate,test_chat_route,test_answer_cache_valkey}.py tests/{test_lifespan,test_settings}.py`: 369 passed
- integration (`--slot integration`): `make test-integration`: 151 passed; `-vv -k "test_chat or degrades_to_fts_only"`: 20 passed (19 in test_chat.py)

Changed lines re-read: they only raise the Valkey connect and socket limits to 1 s in the tests (`tests/conftest.py:56`, the `valkey` fixture, `set_env` in test_chat.py). No assertion was added, removed or loosened. XREAD keeps its 15 s because the call's keyword wins over the partial (`src/main.py:92`; `tests/test_lifespan.py` passed). `test_valkey_stopped` still uses a closed port and still asserts `valkey_error`. The 50 ms production default is unchanged (`src/cache/valkey.py:11,14`) and held by `tests/unit/test_answer_cache_valkey.py:115-116`.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. Event order, no citation before its delta; 31 s silence = 2 pings | met | `tests/chat_pipeline/test_sse_order.py:30` test_order_and_ping. exact CITED_ROW (one or more `status` before `done`, D18), citation-after-delta assert, `[PING, PING]` |
| 2. Refusal reasons; gateway/provider not called | met | `tests/chat_pipeline/test_refusals.py:40` test_refusal_reasons. INSUFFICIENT_CONTEXT, NO_FIRM_DOCUMENTATION x2 without `gateway`, POLICY without reserve/embed/rerank/gateway |
| 3. 3/4 dropped UNVERIFIED; 1/4 partial | met | `tests/chat_pipeline/test_verify_gate.py:41` test_dropped_sentences. refusal, `verification: partial`, no `Bad` text in any delta |
| 4. Mid-stream failure, replay, 409, Last-Event-ID, seq 0 | met | `tests/integration/test_chat.py:381` test_failure_replay_resume. interrupted row, no cache key, 1 model request on repeat, `rest == events[3:]`, one seq 0 row `failed`, then `done` |
| 5. No cache row; key inputs read once before retrieval | met | `tests/chat_pipeline/test_cache_rules.py:52` test_no_cache_write; `tests/integration/test_chat.py:430` test_no_cache_write. all named turn kinds leave the key set unchanged; `context` count 1 and before `retrieve` |
| 6. Passages only, three sources | met | `tests/chat_pipeline/test_retrieval_only.py:42` test_passages_only. exact event list, quote = passage text, no cache, gateway not called for no score |
| 7. Epoch/generation not re-read; other embed_gen; `refused`; source documents | met | `tests/integration/test_chat.py:493` test_cache_key_and_sources; `tests/chat_pipeline/test_cache_rules.py:52` test_no_cache_write. entry sits under the pre-bump key; other gen stores nothing; only the 2 cited documents. Only the epoch is changed mid-turn; the generation is covered by the single `context` read |
| 8. DB down before stream = 503 | met | `tests/integration/test_chat.py:552` test_db_down. 503 UNAVAILABLE, no model call, no new row |
| 9. `citation.doc_version` valid on `as_of` | met | `tests/integration/test_chat.py:571` test_citation_version_on_as_of. old `as_of` gets the first version, today the last |
| 10. Steps: six stages, skips, no text in facts | met | `tests/chat_pipeline/test_steps.py:38` test_each_stage_starts_and_ends; `tests/chat_pipeline/test_steps.py:93` test_cache_hit_skips; `tests/chat_pipeline/test_steps.py:219` test_refusal_and_passages_only; `tests/chat_pipeline/test_steps.py:234` test_facts_hold_no_text. fake-clock durations, skipped rows, no MARK word in any status, no `sources` on refusal |
| 11. No exception text; schema export current | met | `tests/integration/test_chat.py:600` test_no_exception_text; `tests/chat_pipeline/test_sse_schema.py:14` test_export_is_current. marker absent from logs and bodies; `test_export_is_current` compares the export with `docs/contracts/sse-events.json` |
| 12. Normalized quote gives stored cited_text and fields | met | `tests/integration/test_chat.py:657` test_citation_fields_from_store. `cited_text == content[start:end]`; title, section_path, licence_class equal the rows |
| 13. One new conversation, none on replay | met | `tests/integration/test_chat.py:690` test_new_conversation. owner = principal, +1 conversation, 1 served model call |
| 14. Unknown/foreign conversation 404 | met | `tests/integration/test_chat.py:720` test_foreign_conversation_404. unknown, colleague, other tenant: 404; no model call; counts unchanged (app runs as `fa_app`) |
| 15. Second turn stays in the conversation | met | `tests/integration/test_chat.py:743` test_meta_conversation_id. same id, 4 messages, no new conversation |
| 16. Cache hit replays, no gateway call | met | `tests/integration/test_chat.py:767` test_cache_hit_replay. 1 model request, same delta/citation list |
| 17. No rerank score: floor rules | met | `tests/chat_pipeline/test_gate_branch.py:27` test_similarity_floor. 5 cases; `meta.retrieval_degraded` true and no cache entry when answering |
| 18. Stream ids, TTL, heartbeats, gap, silence, replay | met | `tests/chat_pipeline/test_turn_stream.py:95` test_entries_gap_and_replay. ids `{seq}-0`, TTL 600, heartbeats not forwarded, gap/30 s replay or retryable error, no `done` after gap |
| 19. Valkey stopped; foreign resume 404 | met | `tests/integration/test_chat.py:793` test_valkey_stopped; `tests/integration/test_chat.py:821` test_foreign_resume_404. `done`, resume replays the saved message; colleague and other tenant 404 |
| 20. Reserve first, settle once, refused reserve | met | `tests/chat_pipeline/test_budget_calls.py:41` test_reserve_and_settle. order against `get` and `kong`; one settle for full, error, disconnect, deadline; no paid call when refused |
| 21. Retry needs top_up | met | `tests/llm_gateway/test_retry_top_up.py:47` test_retry_needs_top_up. False: 1 request; True: 2 requests, 1 top_up |
| 22. Deadline 60 s; no held connection | met | `tests/chat_pipeline/test_turn_limits.py:59` test_deadline_and_no_held_connection; `tests/integration/test_chat.py:855` test_shutdown_waits_for_turns. error and settle after 61 s; open sessions 0 (fake) and real `pool.checkedout() == 0` during the model call |
| 23. Shutdown waits for turns, bounded | met | `tests/integration/test_chat.py:855` test_shutdown_waits_for_turns. exit pending until the turn ends, rows saved, settle once; hanging turns end under 6 s |
| 24. seq 0 `expires_at` | met | `tests/integration/test_chat.py:922` test_seq0_expires_at. insert time + TTL bracketed by `clock_timestamp()` |
| 25. One `turn.completed` v1 outbox row, no text | met | `tests/integration/test_chat.py:939` test_turn_completed_outbox. one row, exact payload of ids and hashes, also after a repeat |
| 26. Cache get blocks, embed already started | met | `tests/chat_pipeline/test_cache_rules.py:80` test_lookup_parallel_with_embed. embed started while `get` is held |
| 27. Gate with no score | met | `tests/unit/test_gate.py:84` test_retrieval_only_branch. all four reasons, partly scored still refuses |
| 28. `meta.message_id` = saved id, same on replay | met | `tests/integration/test_chat.py:970` test_meta_message_id. equal from stream replay and from rows |
| 29. User + assistant rows; next request holds them | met | `tests/integration/test_chat.py:994` test_history_rows. `gateway.requests[1].messages` = the question and answer |

## Carried items

| criterion | met / not met / after merge | evidence |
|---|---|---|
| C1. `turn_id`, `model`, `max_completion_tokens` filled | met | `tests/chat_pipeline/test_budget_calls.py:119` test_gateway_request_fields. all three asserted |
| C2. One client, closed | met | `tests/test_lifespan.py:41` test_lifespan_builds_and_closes_the_clients. gateway, embedder, reranker share one transport; `http.is_closed` |
| C3. Stream closed before settle | met | `tests/llm_gateway/test_transport_ledger.py:383` test_aclosing_writes_the_row_before_exit; `tests/chat_pipeline/test_turn_limits.py:179` test_slow_stream_close_is_before_settle. row written before exit; `closed_late` before `settle` |
| C4. Caller cancel survives a failing close | met | `tests/llm_gateway/test_retry.py:185` test_cancel_survives_a_failing_close. CancelledError / TimeoutError, 1 call |
| C5. Own XREAD client | met | `tests/test_lifespan.py:27` test_lifespan_puts_one_valkey_client_on_state_and_closes_it; `tests/chat_pipeline/test_turn_stream.py:95` test_entries_gap_and_replay. socket timeout 15 s, every block <= 12,000 ms, both closed |
| C6. Retrieval transaction ends before the model stream | met | `tests/chat_pipeline/test_turn_limits.py:59` test_deadline_and_no_held_connection; `tests/integration/test_chat.py:855` test_shutdown_waits_for_turns. 0 open sessions; real pool 0 checked out |
| C7. Lone surrogate refused | met | `tests/unit/test_chat_route.py:55` test_http_errors. 422, no input echoed |
| C8. 16 KB cap | met | `tests/unit/test_chat_route.py:55` test_http_errors. 16,385 bytes 413 before `open_turn`; 16,384 bytes 200 |
| C9. `EmbedUnavailable` cause logged | met | `tests/integration/test_retrieval_sql.py:233` test_degrades_to_fts_only. `errors == ["down"]` |
| C10. `RERANK_CANDIDATES` >= 6 | met | `tests/test_settings.py:320` test_rerank_defaults. 5 is rejected |
| C11. Never log `repr(GatewayRequest)` | met | `tests/integration/test_chat.py:600` test_no_exception_text. exception carrying the request body: marker absent from logs |
| C12. Ids bound before the rerank call | met | `tests/chat_pipeline/test_budget_calls.py:133` test_ids_on_rerank_request. `X-FA-Request-Id` and `X-FA-Tenant-Hash` asserted on the rerank request; bind at `src/chat_pipeline/pipeline.py:349`, before any stage |

## Other checks
- `git status --porcelain` empty at the end; HEAD ef72351, the sha in review.md.
- `gitleaks git --log-opts=origin/master..HEAD`: 16 commits, no leaks. No Claude attribution in commit messages. The new diff adds no skip, xfail, noqa, type: ignore, TODO or FIXME, and no source limit is lowered or raised.
- `git diff --stat origin/master...HEAD`: 59 files, all ticket work (two test files newer than the earlier check: the conftests).
- Also run at ef72351: `make test-unit` 978 passed; `python3 -m unittest discover -s tests/ci` 72 OK; ruff check, ruff format --check, `mypy src` clean.
- Not re-run at this sha: compose and Kong checks, coverage, `poetry check --lock` (their inputs did not change since 88d58d9).

## Follow-ups (after merge, needs a human, or unverified with demo values)
- Live OpenAI, Kong and Cognito behaviour: UNVERIFIED (stubs and hand-made cassettes); live run is E9-T1.
- CI green on the PR: after merge gate (ship.py). That 1 s is enough on the CI runner is UNVERIFIED until that run.
- E6-T1 (cache hit re-reads parent text and doc_version before a stricter hook): filed in `../follow-ups/E2-T11-e6-verifier-and-guard.md`.
- Database limits (review.md N8, N9): filed in `../follow-ups/E2-T11-frozen-database-limits.md`; other notes in `../follow-ups/E2-T11-notes-for-later-tickets.md` and `review.md`.
