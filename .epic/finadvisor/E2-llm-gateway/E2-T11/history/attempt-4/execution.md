## Attempt 1 (fix round: review `deadline-not-held-on-hung-db`, F1 to F4)

sha: 88d58d9 (worktree clean; base of this round 1622d86).

| Commit | Message |
|---|---|
| 2e63e7f | `fix: E2-T11 hold the turn deadline when a database call never unwinds, and add the missing tests` |
| 88d58d9 | `test: E2-T11 the model stream is closed before settle when its close awaits` |

### Root cause (F1)
`asyncio.timeout` waits until the cancelled code has unwound; a call on a frozen connection does not unwind. The same pattern was on `open_turn`; `seq0_status` and `replay` had no limit.

### Edits (paths under `backend/`)
- `src/chat_pipeline/pipeline.py`: `_within_deadline` runs `_stages` in its own task and waits with `asyncio.wait`. At the deadline, and on a cancel of the turn task, it cancels the task, waits at most `STAGE_CANCEL_S = 1.0`, then goes on. An abandoned task is kept in `deps.turns` and its exception is read.
- Same file, `emit`: after `done` or `error` it raises, so an abandoned stage task adds no event and stops before its next paid call.
- Same file: the `cancelling()` branch is gone; the turn task's cancel can no longer be replaced by a cleanup exception (first half of review note N4).
- `src/chat_pipeline/store.py`: `_bounded` moved here as `bounded(call, tasks, limit_s)` with `read_exception`. `open_turn`, `seq0_status` and `replay` are limited by `DB_CONNECT_TIMEOUT_S` with it.
- `src/main.py`: `SHUTDOWN_GRACE_S` 5 to 4, `SHUTDOWN_CANCEL_S` 8 to 9. A cancelled turn may need 1 + 2 x 2 (save) + 2 (settle) + 2 (writer) = 9 s. The bound stays `TURN_DEADLINE_S + 13` = 73 s, under `stop_grace_period: 75s`.
- F2 to F4: tests only.

### Tests
| Finding | Test | Red with |
|---|---|---|
| F1 | `chat_pipeline/test_turn_limits.py::test_stage_that_never_unwinds` (context, retrieve, source_meta, gateway; deadline and cancel; fake clock) | old code: 8 of 8 red. Mutant unwind wait without a limit: 8 red. Mutant no `emit` guard: 2 red (gateway) |
| F1 | `::test_slow_stream_close_is_before_settle` | mutant no unwind wait: red (the older order test stayed green, its fake closes without an await) |
| F1 | `::test_shutdown_bound_fits_the_grace_period` | old code: red |
| F1 store calls | `unit/test_chat_route.py::test_frozen_database` (POST 503, resume 503, replay `error UNAVAILABLE`) | old code: red. Mutant `_limited` without the limit: red |
| F2 | `chat_pipeline/test_cache_rules.py::test_hit_cancels_the_retrieval` | mutant `retrieval.cancel()` -> `pass`: red |
| F3 | `integration/test_chat.py::test_history_rows` (adds a refused, an interrupted and a passages-only turn) | mutant without `status = 'complete'`: red. Mutant without `model IS NOT NULL`: red |
| F4 | `chat_pipeline/test_turn_limits.py::test_hanging_save_and_put_end[settle]` | mutant `settle` without `bounded`: red |

Ledger rows: `test_budget_calls.py::test_ids_on_rerank_request` (turn_id and month, the call now runs in the stage task) stays green. No test was weakened; the only changed old assertion is that `test_hanging_save_and_put_end` expects 0 recorded settles when `settle` itself is the hung fake (`hung.calls == 1`).

### Real Postgres paused (`docker pause`, then unpause)
Throwaway test, not committed: real app lifespan as `fa_app`, real `TurnStore` and `Retriever`; fake embedder, reranker, budget and model. `TURN_DEADLINE_S=3`, `DB_CONNECT_TIMEOUT_S=3`.

| Frozen at | Result | Time |
|---|---|---|
| retrieval (paused at `reserve`) | `error UPSTREAM_INTERRUPTED`, settle 1 | **error event after 4.01 s**, stream end 8.01 s |
| `context` | same | 4.03 s, end 8.03 s |
| `source_meta` | same | 4.02 s, end 8.03 s |
| `open_turn` (POST) | 503 `UNAVAILABLE` | 3.01 s |
| `seq0_status` (resume) | 503 `UNAVAILABLE` | 3.01 s |
| `replay` (resume, Valkey stream gone) | 200, `error UNAVAILABLE` retryable | 3.15 s |

After each unpause the abandoned tasks ended at once and the turn had no new event. The 4 s is the 3 s deadline plus the 1 s unwind wait. 8 s adds two saves of 2 s each. seq 0 of the three frozen turns stays `running` (the save was dropped; E4-T7 marks it, as the plan says).

### Commands (all through `worktree.py run E2-T11`, on 88d58d9)
| Command | Result |
|---|---|
| `poetry check --lock && poetry install --with dev` | exit 0, no dependency change |
| `ruff check .`, `ruff format --check .`, `mypy src/` | "All checks passed!", "171 files already formatted", "no issues found in 51 source files" |
| `make test-unit` | 978 passed, 151 deselected, 5 warnings (the same number as before this round) |
| `make test-integration` (slot integration) | 151 passed, 978 deselected |
| unit and integration with `--cov`, then `coverage_gate.sh origin/master` | 978 and 151 passed; gate exit 0, 99% (10 of 1077 lines missing) |
| `src.model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | exit 0, "thresholds match RERANK_MODEL=gpt-6-luna" |
| `check_no_litellm.sh` | exit 0 |
| `unittest discover -s tests/ci`, `-s tests/kong` | 72 OK, 16 OK |
| `tests/compose/check_compose.sh` (slot compose) | exit 0, "down -v left no containers or volumes" |

### Decisions
- `STAGE_CANCEL_S = 1.0` is a constant (ASSUMPTION). On a frozen database the `error` comes 1 s after the deadline (61 s by default).
- `emit` raises instead of dropping the event: dropping would let an abandoned stage go on to a paid call after `settle`.
- The store calls outside the turn use `DB_CONNECT_TIMEOUT_S`, the limit `open_turn` had. `context`, `source_meta` and `cited_chunks` are inside the turn, so the turn deadline covers them: on a frozen database they end with the retryable error after 61 s, not with a 503.

### Not fixed, not measured
- **Follow-up to file:** `src/auth/principal.py` `_load` (E1 code, called by `get_principal`) has no time limit. By reading, a frozen database holds a POST or a resume of a user who is not in the principal cache, before `open_turn`, with no 503. The probe overrode `get_principal`.
- By reading: if `open_turn` times out while its COMMIT is in flight, seq 0 can appear later as `running`; a retry with the same key then ends with a retryable error after 30 s of silence.
- A shutdown while the database is still frozen (`dispose_engine`, abandoned tasks at loop close) was not run. The turns have saved or given up and settled before it.
