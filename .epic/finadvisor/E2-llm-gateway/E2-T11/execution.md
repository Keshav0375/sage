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
