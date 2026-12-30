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
