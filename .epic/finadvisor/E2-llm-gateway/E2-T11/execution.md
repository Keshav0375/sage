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
