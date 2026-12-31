## Tests written

## Tests, slices 2 to 5

sha: 6672087 (worktree `context/.runtime/sde/worktrees/E2-T11`, base c6484e5, clean; ruff check and format check pass)

| Slice | Commit |
|---|---|
| 2 | df093ed |
| 3 | 1993935 |
| 4 | 8ee1a65 |
| 5 | 6672087 |

Paths below are under `backend/tests/`. "Crit" = criterion number of plan.md.

### Slice 2
| Test | Crit | Failure seen |
|---|---|---|
| `test_settings.py::test_chat_settings` (new) | settings | `AttributeError` on `Settings.sse_ping_s` |
| `test_settings.py::test_non_positive_int_rejected[SSE_PING_S, TURN_DEADLINE_S]` | settings | DID NOT RAISE |
| `test_settings.py::test_rerank_defaults` | carried (`ge=6`) | DID NOT RAISE for `5` |
| `unit/test_gate.py::test_retrieval_only_branch` (new), `::test_degraded_and_empty` | 27 | pydantic error: `retrieval_only` is not a `reason` value / no `similarity` branch |
| `unit/test_rerank.py::test_gate_accepts_both_result_kinds` | 27 | got `(True, "DEGRADED")` |
| `unit/test_rerank.py::test_sends_first_15_once` | carried | passes now on purpose: 3 became 6 so it survives `ge=6` |
| `integration/test_retrieval_sql.py::test_as_of_hard_filter` | 7, 9 | no `RetrievalResult.embed_gen` |
| `integration/test_retrieval_sql.py::test_degrades_to_fts_only` | carried | log `error` is None, expected `down` |

Integration file run: 16 passed, 2 failed (the two above).

### Slice 3
| Test | Crit | Failure seen |
|---|---|---|
| `llm_gateway/test_budget.py::test_turn_amount_and_always_allow` | 20 | `ModuleNotFoundError: src.llm_gateway.budget` |
| `llm_gateway/test_retry_top_up.py::test_retry_needs_top_up` | 21 | same |
| `llm_gateway/test_retry.py::test_cancel_survives_a_failing_close[cancel, deadline]` | carried | same (the lost cancel itself: probe-data.md "6") |
| `llm_gateway/test_transport_ledger.py::test_aclosing_writes_the_row_before_exit` | carried | same |

Same import error for `test_cassettes.py` (constructor) and `integration/test_llm_gateway_stub_kong.py` (constructor; not run). `support.py` imports the budget inside `gateway_over`, so `unit/test_rerank.py` and `test_embed.py` still collect.

### Slice 4 (+ `helpers/fake_clock.py`, `chat_pipeline/__init__.py`)
| Test | Crit | Failure seen |
|---|---|---|
| `chat_pipeline/test_quote_offsets.py::test_offsets_map_back` | 12 | `ModuleNotFoundError: src.textmatch` |
| `chat_pipeline/test_sse_schema.py::test_export_is_current` | 11 | `ModuleNotFoundError: src.chat_pipeline` |
| `chat_pipeline/test_sse_frames.py::test_ping_only_on_silence` | 1 | same |

### Slice 5 (+ `chat_pipeline/fakes.py`)
| Test | Crit | Failure seen |
|---|---|---|
| `chat_pipeline/test_turn_stream.py::test_entries_gap_and_replay` | 18 | `ModuleNotFoundError: src.chat_pipeline` |
| `chat_pipeline/test_turn_stream.py::test_pack_rebuild_roundtrip` | 4 | same |
| `chat_pipeline/test_turn_stream.py::test_last_event_id` | 4 | same |

### Check of the tests themselves
Run against a throwaway implementation in the scratchpad (not in the repo): slice 3 `llm_gateway` 204 passed, 1 failed only because the copy had no `kong/`; `test_quote_offsets`, `test_sse_frames`, `test_turn_stream` 5 passed (fastapi 0.136.1). Slice 2 and `test_sse_schema` had no such check.

### Found in the plan
Nothing wrong. Notes for the code writer:
- `FakeValkey.blocks` also records `None` (a read without block); the test expects `running=False` to call `client.xread` with no block.
- `FakeValkey.xadd` refuses an id that does not grow, as the server does.
- An extra assert in `test_entries_gap_and_replay`: `replay` raising gives `error UNAVAILABLE` (plan item 23).

## Build, slices 1 to 3

sha: bfe6f24 (worktree clean; base of this build 6672087). No file under `tests/` or `backend/tests/` was changed.

| Slice | Commit | Message |
|---|---|---|
| 1 | 2ab0151 | `[Fin-E2T11] Pin fastapi 0.168.1 for fastapi.sse and drop sse-starlette` |
| 2 | 67f375f | `[Fin-E2T11] Add chat settings, retrieval similarity and source metadata, and the no-score gate branch` |
| 3 | bfe6f24 | `[Fin-E2T11] Add the budget protocol, top up before a retry and keep a caller's cancel` |

### Edits
- 1: `backend/pyproject.toml`, both lock files (Poetry 2.1.2, no `--regenerate`). In both locks only fastapi 0.136.1 -> 0.168.1, sse-starlette removed and, in `backend/poetry.lock`, the content hash. No other package moved. `backend/.venv` is synced to the new lock.
- 2: `config.py` (`similarity_floor`, `sse_ping_s`, `turn_deadline_s`, `rerank_candidates ge=6`), `.env.example`, `docker-compose.yml` (three keys, `stop_grace_period: 75s`), `retrieval/interfaces.py`, `retriever.py` (`top_similarity`, `embed_gen`, `source_meta`, `SourceMeta`, `error=` on embed_unavailable), `gate.py`.
- 3: new `llm_gateway/budget.py`; `gateway.py` (required `budget`, `AsyncGenerator` return, cancel guard, `_top_up` before the retry).

### Commands (all through `worktree.py run E2-T11`)
| Slice | Command | Result |
|---|---|---|
| 1 | `poetry check --lock`, `ruff check .`, `mypy src/` | ok, "no issues found in 41 source files" |
| 1 | `pytest -m "not integration"` on a scratch export of c6484e5 (base tests) with the new venv | 911 passed, 1 failed: `test_check_no_litellm::test_real_repo_is_clean` (the export is no git repo; that file passes 5/5 in the worktree) |
| 1 | `make test-integration` with `--continue-on-collection-errors` | 129 passed; 2 failed (slice 2 tests), 10 collection errors (slices 3 to 5) |
| 2 | `pytest tests/test_settings.py tests/unit` | 350 passed; ruff, format, mypy pass |
| 2 | integration `test_retrieval_sql.py` | 18 passed |
| 3 | `pytest tests/llm_gateway` | 205 passed; ruff check, format check (150 files), `mypy src/` (42 files) pass |
| 3 | integration `test_llm_gateway_stub_kong.py` | 1 passed |
| all | `make test-unit` with `--continue-on-collection-errors` | 917 passed, 4 failed, 4 errors |
| all | `make test-integration` with `--continue-on-collection-errors` | 132 passed, 4 errors |
| all | `tests/ci` 72 OK, `tests/kong` 16 OK, `check_no_litellm.sh`, `docker compose config -q`, model_lifecycle, `fit_gate.py --check`, `check_gate_committed.py` | pass |

### What is still red
- 4 errors: `tests/chat_pipeline/test_{quote_offsets,sse_frames,sse_schema,turn_stream}.py` (modules of slices 4 and 5).
- 4 failures in `tests/test_service_gate.py`: they collect the whole suite, so they see those import errors. On a scratch export of HEAD without `tests/chat_pipeline/` they pass (920 passed, the one failure is the litellm test above).
- Not run: coverage limits and `check_compose.sh` (the plan's full run after slice 7).

### Decisions
- Commit messages follow the plan's `[Fin-E2T11]` form, as the task asked.
- The root lock step made an empty root `.venv` in the worktree; it was moved to the scratchpad.

## Build, slices 4 and 5

sha: 58a1208 (worktree clean; base of this build bfe6f24).

| Slice | Commit | Message |
|---|---|---|
| 4 | 2b05c9c | `[Fin-E2T11] Add the SSE event schemas, the framing with its own ping and quote offsets` (body: the SSE library choice) |
| 5 | 58a1208 | `[Fin-E2T11] Add the turn store and the Valkey turn stream with resume` |

### Edits
- 4: new `src/textmatch.py`, `src/chat_pipeline/{__init__,sse,sse_schema}.py`, `docs/contracts/sse-events.json` (generated).
- 5: new `src/chat_pipeline/{store,turn_stream}.py`; `ApiError` in `src/errors.py`; `dispose_engine` in `src/db/session.py`; one test added (`test_turn_stream.py::test_pack_drops_nul`), no existing test changed.
- Signatures are as the plan writes them.

### Commands (all through `worktree.py run E2-T11`)
| Slice | Command | Result |
|---|---|---|
| 4 | `pytest tests/chat_pipeline/test_{quote_offsets,sse_schema,sse_frames}.py` | 3 passed (`test_turn_stream.py` was red until slice 5) |
| 5 | `pytest tests/chat_pipeline tests/test_lifespan.py` | 8 passed |
| 4, 5 | `ruff check .`, `ruff format --check .`, `mypy src/` | pass; 156 files formatted; 48 source files |
| all | `make test-unit` | 928 passed, 132 deselected, 4 warnings (un-awaited mock in the lifespan tests, `db/rls.py:76`) |
| all | `python3 -m unittest discover -s tests/ci` | 72 OK |

`make test-integration`, coverage limits and `check_compose.sh` were not run here (the plan's full run after slice 7).

### TurnStore against real Postgres (throwaway script, not in the repo)
pgvector 0.8.5-pg17 container, migrate job to head, `seed_world`, then as `fa_app` (not superuser, no BYPASSRLS):

| Call | Result |
|---|---|
| `open_turn` new / repeat / other hash | `new=True` / `new=False`, same conversation / 409 `IDEMPOTENCY_KEY_REUSED` |
| `open_turn` another user's and an unknown conversation | 404 `NOT_FOUND`, no seq 0 row left; `expires_at` = now + 86400 s |
| `context` | `egress_ack` False, acl 7, epochs 3 and 5 (public), `embed_gen` 2, today, empty history |
| `save` complete / refused | both rows; seq 0 `done`; 4 entries (`error` left out); one outbox row, ids and hashes only |
| `save` interrupted / failed | both rows; seq 0 `failed`; no outbox row |
| `save` with `question=None` | no message row; seq 0 `failed` |
| `seq0_status` | `running`, `done`, `failed`; None for another user and an unknown turn |
| `replay` | complete and refused: seq 1-4; `after=2`: 3, 4; interrupted, failed, running, another user: None |
| `source_meta` | one row: title, licence, `doc_version` |
| `cited_chunks` | the chunk; None when one id is unknown |
| history after 5 more turns | the last 4 complete turns with a model, in order |

### Decisions
- `pack` removes NUL from delta text and citation strings, and `save` from the question: PostgreSQL text and jsonb refuse it and model text can hold it (`research/api-db.md` asks for it; the plan did not list it).
- No index covers `messages.conversation_id` or `turn_id` (no migration in this ticket): marked with a `shortcut:` comment in `store.py`.

## Tests, slice 6

sha: c31004b (worktree clean; base 58a1208; ruff check and format check pass). Only `backend/tests/chat_pipeline/` changed.

Failure seen (all 9 files): `ImportError: cannot import name 'pipeline' from 'src.chat_pipeline'` at collection. The 7 older tests in the folder pass. `tests/test_service_gate.py` is red until the module exists (it collects the whole suite).

Paths are under `backend/tests/chat_pipeline/`. New: `support.py` (FakeDb, FakeStore, FakeRetriever, FakeReranker, FakeEmbedder, FakeGateway, FakeBudget, `build_deps`, `run`, `shape`).

| Test | Crit |
|---|---|
| `test_sse_order.py::test_order_and_ping` | 1 |
| `test_refusals.py::test_refusal_reasons`, `::test_no_sentence_is_unverified`, `::test_guard_fails_closed` | 2 |
| `test_verify_gate.py::test_dropped_sentences`, `::test_default_hook`, `::test_truncated_is_partial` | 3 |
| `test_cache_rules.py::test_no_cache_write` | 5 |
| `test_retrieval_only.py::test_passages_only`, `::test_at_most_six_sources` | 6 |
| `test_steps.py::test_each_stage_starts_and_ends`, `::test_cache_hit_skips`, `::test_refusal_and_passages_only[6 rows]`, `::test_facts_hold_no_text` | 10 |
| `test_gate_branch.py::test_similarity_floor[5 cases]` | 17 |
| `test_budget_calls.py::test_reserve_and_settle`, `::test_gateway_request_fields`, `::test_ids_on_rerank_request` | 20, carried |
| `test_turn_limits.py::test_deadline_and_no_held_connection` | 22 |
| `test_turn_limits.py::test_cancel_while_save_hangs[first, retry]`, `::test_cancel_during_stream`, `::test_hanging_save_and_put_end[save, put]` | plan item 28 |
| `test_cache_rules.py::test_lookup_parallel_with_embed` | 26 |

### Check of the tests themselves
Against a throwaway `pipeline.py` in a scratch copy (not in the repo): `tests/chat_pipeline` 40 passed, 1 skipped (`test_export_is_current`, the copy is no checkout), 5 runs in a row. It found one wrong test of mine (the hanging `put` fake refused `ttl_s`), fixed before the commit.

### Notes for the code writer
- The tests patch `pipeline.write_stream`, `pipeline.load_static_policy`, `pipeline.log` and `src.cache.answer_cache.put`: use these as module-level names, and call the cache as `answer_cache.put(...)`.
- `FakeDb` yields a session with `sync_session`, `begin`, `commit`, `rollback` only; the fake retriever runs no SQL.
- There is no pytest timeout: a wrong pipeline can hang a test instead of failing it. Run with `-o faulthandler_timeout=20` to see which.
- Nothing wrong found in the plan.

## Build, slice 6

## Attempt 1
sha: 6cb524b (worktree clean; base of this build c31004b). One file added, `backend/src/chat_pipeline/pipeline.py`. No test was changed.

| Slice | Commit | Message |
|---|---|---|
| 6 | 6cb524b | `feat: E2-T11 add the answer workflow with the eight events` |

### Edits
- `ChatRequest`, `GuardResult`, `VerifyResult`, `VerifySentence`, `check_input`, `verify_sentence`, `ChatDeps`, `answer`, `resume`, signatures as plan item 25.
- One function per stage: `_checking`, `_reserve`, `_searching` (`_retrieve`, `_lookup`), `_cached`, `_reranking`, `_deciding`, `_answering`, `_release`, `_finish`, `_passages_only`, `_save_and_cache`. `_run` has the nesting of plan item 28. `_Turn` holds the state, `emit`, the status events, `refuse` and `fail`.

### Commands (all through `worktree.py run E2-T11`)
| Command | Result |
|---|---|
| `pytest tests/chat_pipeline -q -o faulthandler_timeout=20`, 5 runs | 41 passed each time |
| the same with `-s`, output searched for "never retrieved", "never awaited", "Traceback" | 0 matches |
| `ruff check .`, `ruff format --check .`, `mypy src/` | pass; 167 files formatted; no issues in 49 source files |
| `make test-unit` | 962 passed, 132 deselected, 4 warnings (the older un-awaited mock in the lifespan tests, `db/rls.py:76`) |

Not run: `make test-integration`, coverage limits, `check_compose.sh`, `tests/ci` (the plan's full run after slice 7). The pipeline has not run against real Postgres or Valkey: `test_chat.py` comes with slice 7.

### Findings fixed
None: a first build. ruff (one long line) and mypy (one `Literal` index type) were fixed before the commit.

### Decisions
- Commit message in the `feat: <KEY> <what>` form of the editor's instructions, not the plan's `[Fin-E2T11]` form of the earlier slices. `ship.py` writes the PR title.
- `turn_failed` logs the class of the exception's cause, so a `GUARD_ERROR` names the class the redactor or the guard raised, not the private wrapper.
- tenant and turn ids are bound before the stream writer task starts, so its `valkey_error` lines carry them.
- The writer task and the retrieval task read their exception in a done callback, like the store calls.
- "No session across a model call": `_retrieve` keeps its session object open while the retriever embeds, as plan item 30 says. No transaction or pooled connection exists then: the embed comes before the first statement (`retriever.py`).

### For slice 7 and later
- `ChatDeps.turns` holds the turn tasks and the running store calls; the shutdown wait covers both.
- On a cache hit the stored payload is looked up by the `CitationEvent` the verifier returns. An E6-T1 verifier that returns a changed event, not the one it got, ends the hit with `error UNAVAILABLE`.

## Tests, slice 7

sha: a54aa1c (worktree clean; base 6cb524b; ruff check and format check pass). Only `backend/tests/` changed.

| Test (`backend/tests/`) | Crit | Failure seen in the worktree |
|---|---|---|
| `integration/test_chat.py::test_failure_replay_resume` | 4 | `AttributeError`: `app.state` has no `chat` (no wiring) |
| `::test_no_cache_write` | 5 | same |
| `::test_cache_key_and_sources` | 7 | same |
| `::test_db_down` | 8 | same |
| `::test_citation_version_on_as_of` | 9 | same |
| `::test_no_exception_text` | 11 | same |
| `::test_citation_fields_from_store` | 12 | same |
| `::test_new_conversation` | 13 | same |
| `::test_foreign_conversation_404` | 14 | same |
| `::test_meta_conversation_id` | 15 | same |
| `::test_cache_hit_replay` | 16 | same |
| `::test_valkey_stopped`, `::test_foreign_resume_404` | 19 | same |
| `::test_shutdown_waits_for_turns` (finishes; own deadline; cancelled by shutdown) | 23 | same |
| `::test_seq0_expires_at` | 24 | same |
| `::test_turn_completed_outbox` | 25 | same |
| `::test_meta_message_id` (stream replay and row replay) | 28 | same |
| `::test_history_rows` | 29 | same |
| `::test_concurrent_same_key` | 4 | same |
| `unit/test_chat_route.py::test_http_errors` | carried | route missing (404 body, not the envelope) |
| `unit/test_chat_route.py::test_stream_headers` | route | 404 |
| `test_lifespan.py` (old test updated) | carried | `app.state` has no `valkey_stream` |
| `test_lifespan.py::test_lifespan_builds_and_closes_the_clients` | carried | `src.main` has no `build_http_client` |

`test_service_gate.py`: `integration/test_chat.py: 19`; its tests pass.

### Check of the tests themselves
Throwaway `api/chat.py`, `api/envelope.py` and `main.py` in a scratch copy (not in the repo), pgvector 0.8.5-pg17 and Valkey 8.1.13: `test_chat.py` 19 passed, 4 runs in a row, about 15 s; the route and lifespan tests and `test_service_gate.py` pass. No defect found in `src/` of slices 1 to 6.

### Found in the plan and in src
Nothing wrong. Notes for the code writer:
- Names the tests use: `app.state.chat`, `app.state.valkey_stream`, and in `src.main` the module names `build_http_client`, `build_valkey`, `log`, `SHUTDOWN_GRACE_S` (patched to 0 to force the shutdown cancel). The unit route test sets both `app.state.chat` and `app.state.settings`, so the route may read `sse_ping_s` from either.
- `build_valkey(settings)` then `build_valkey(settings, socket_timeout_s=15.0)`, in that order.
- The gate refuses a single passage with a rerank score (the gap is 0 < `GATE_GAP_MIN`); this is `decide` as it was before this ticket, so two tests retrieve a second passage.
- Not run: the full `make test-integration`, coverage limits, `check_compose.sh`.
- Two stopped throwaway containers are left, `t11-tests-pg` and `t11-tests-vk` (`docker rm t11-tests-pg t11-tests-vk`).

## Build, slice 7 and full proof

## Attempt 1
sha: 1622d86 (worktree clean; base of this build a54aa1c). origin/master c6484e5 is an ancestor of HEAD: `git fetch` showed no new commit, so nothing was merged. No test was changed (`git diff a54aa1c HEAD -- backend/tests tests` is empty).

| Slice | Commit | Message |
|---|---|---|
| 7 | 1622d86 | `feat: E2-T11 add POST /v1/chat and the resume route, and wire the model clients in lifespan` |

### Edits
- New `backend/src/api/envelope.py` (`error_response`) and `backend/src/api/chat.py` (`ChatRoute`, `POST /v1/chat`, `GET /v1/chat/{turn_id}/events`).
- `backend/src/main.py`: lifespan builds the second Valkey client, one HTTP client, transport, gateway, embedder, reranker and `app.state.chat`; logs `verification_off`; the shutdown wait is item 41 as written; then tracer, `dispose_engine`, both Valkey clients. FastAPI telemetry is off; the chat router is included; `auth_exception_handler` uses `error_response`.
- `docs/repo-layout.md`: the rows of item 42.

### Commands (all through `worktree.py run E2-T11`, on 1622d86)
| Command | Result |
|---|---|
| `poetry check --lock && poetry install --with dev` | exit 0, "No dependencies to install or update" |
| `ruff check .`, `ruff format --check .`, `mypy src/` | "All checks passed!", "171 files already formatted", "no issues found in 51 source files" |
| `make test-unit` | 965 passed, 151 deselected, 5 warnings (all the un-awaited mock of a `MagicMock` engine, `db/rls.py:76`) |
| `make test-integration` (slot integration) | 151 passed, 965 deselected |
| unit and integration with `--cov`, then `coverage_gate.sh origin/master` | 965 and 151 passed; TOTAL 98.57%, diff coverage 97% (23 of 1058 lines missing); exit 0 |
| `src.model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | exit 0; "thresholds match RERANK_MODEL=gpt-6-luna" |
| `check_no_litellm.sh` | exit 0 |
| `unittest discover -s tests/ci`, `-s tests/kong` | 72 OK, 16 OK |
| `tests/compose/check_compose.sh` (slot compose) | exit 0; the api image built on the new lock; "api healthy", "/healthz and /readyz 200", "down -v left no containers or volumes" |

The slice proof (`test_chat_route.py`, `test_lifespan.py`, `test_service_gate.py`, `test_import_rules.py`): 39 passed. `tests/integration/test_chat.py`: 19 passed.

### Real uvicorn check (throwaway scripts in the scratchpad, not in the repo)
`uvicorn.run(app, workers=1)` as `entrypoint api` runs it, as `fa_app`, real Postgres and Valkey, real retrieval, gateway, transport and ledger. Stubbed: a local server for `/llm/{embeddings,aux,answer}` that waits 2 s before each sentence, and `get_principal`. `SSE_PING_S=1`.

1. `curl -N`, events one by one (headers `text/event-stream`, `cache-control: no-cache`, `x-accel-buffering: no`):
```
one + 0.05s data: {"stage": "deciding", "state": "done", ... "facts": {"answer": true, ...
one + 1.05s : ping
one + 2.06s : ping
one + 2.06s event: delta
one + 3.06s : ping
one + 4.06s event: delta
one + 5.07s : ping
one + 6.07s event: delta
one + 8.08s event: done
```
2. Dropped client (`--max-time 3`), the turn goes on:
```
curl exit 28 (dropped): curl: (28) Operation timed out after 3008 milliseconds with 1631 bytes received
events the client got: 13, last: event: citation
row right after the drop: []
row 6 s later: [complete|Alpha. Beta. Gamma.|done]
resume from Last-Event-ID 0:
event: meta event: delta event: citation event: delta event: citation event: delta event: citation event: done
```
3. SIGTERM, client connected (uvicorn: "Waiting for connections to close", then the lifespan shutdown):
```
SIGTERM 19:09:05
curl ended 19:09:10, last: event: done data: {"finish_reason": "stop"}
api exit status 143 after 5 s
```
4. SIGTERM after the client dropped, so only the lifespan wait holds the process:
```
row at SIGTERM: []
SIGTERM 19:09:13
api exit status 143 after 6.0 s
row after exit: [complete|Alpha. Beta. Gamma.|done]
```
The question text is in no line of the api log. UNVERIFIED (stub only): real OpenAI replies and latency.

### Findings fixed
None in `src/` of slices 1 to 6. The first runs of the check script failed on its own setup only (`127.0.0.1` is not an allowed http host for `KONG_LLM_BASE_URL`; seeded chunks had another embedding generation and no vector).

### Decisions
- Commit message in the `feat: <KEY> <what>` form, as in slice 6.
- The route reads `sse_ping_s` from `app.state.chat.settings`.
- `verification_off` is a warning, like `auth_not_configured`.
- uvicorn waits for open connections before it starts the lifespan shutdown (no `timeout_graceful_shutdown`); both waits watch the same turns.
- Left as found: the test writer's stopped containers `t11-tests-pg` and `t11-tests-vk` (`docker rm t11-tests-pg t11-tests-vk`).
