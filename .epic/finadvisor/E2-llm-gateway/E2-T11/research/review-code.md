verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680
Third code review: only commit ef72351 (the step after the reviewed 88d58d9). No blocker, no fix, no new finding. The longer test limit does not hide a change of the src limits.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| none new | | | the notes M1 to M4 carry over, below | |

## Scope of the new part
`git diff 88d58d9 --stat`:
```
 backend/tests/conftest.py              | 3 +++
 backend/tests/integration/conftest.py  | 7 ++++---
 backend/tests/integration/test_chat.py | 8 +++++++-
 3 files changed, 14 insertions(+), 4 deletions(-)
```
Nothing under `backend/src` changed (`git diff 88d58d9 --stat -- backend/src` is empty).

## Checked and fine
All runs used a copy of the worktree in the scratchpad (PYTHONPATH on the copy; `src.__file__` checked).

| check | evidence |
|---|---|
| Unit limits, unmutated | `tests/unit/test_answer_cache_valkey.py tests/test_lifespan.py`: 5 passed |
| Mutant: connect default 50 ms -> 1 s (`src/cache/valkey.py:11`) | red: test_build_valkey_options |
| Mutant: socket default 50 ms -> 1 s (`src/cache/valkey.py:14`) | red: test_silent_server_is_a_miss, test_build_valkey_options |
| Mutant: XREAD client 15 s -> 1 s (`src/chat_pipeline/turn_stream.py:29`) | red: test_lifespan_puts_one_valkey_client_on_state_and_closes_it |
| Extra mutant: XREAD client loses the keyword (`src/main.py:92`), which under the patch would silently get 1 s | red: the same lifespan test |
| Patch values while the app runs (probe test, `set_env` called twice) | `app.state.valkey` connect 1.0, socket 1.0; `app.state.valkey_stream` connect 1.0, socket 15.0 |
| Patch is undone (next test, after one that used both the `valkey` fixture and `set_env`) | `_CONNECT_TIMEOUT_S` 0.05; `src.main.build_valkey is build_valkey` True (False during the first test) |
| test_valkey_stopped | still `closed_port()` (test_chat.py:800) and still asserts `valkey_error`; passed |
| tests/integration/test_chat.py on real Postgres and Valkey | 19 passed, plus the 2 probes (21 passed) |
| Other user of the `valkey` fixture, tests/integration/test_answer_cache.py | 13 passed |
| ruff check; ruff format --check; mypy src | `All checks passed!`; 171 files already formatted; no issues in 51 source files |
| Containers | own compose project e2t11rv3, ports 25499 39099 26399; no container, volume or network left |
| Worktree | HEAD ef72351, `git status --short` empty |

## Not checked
- The whole integration and unit suites: only tests changed, and the two integration files that use Valkey plus the two named unit files ran.
- The CI runner itself: that 1 s is enough there was not reproduced.

## Carried over from 88d58d9
The report of the second review, unchanged apart from its verdict and sha lines. Its test counts are for 88d58d9.

Verdict then: PASS at 88d58d92d558c905397ebb3e2a2932748510e5d9.
Second code review (attempt 2). Paths are under `backend/`. F1 to F4 are fixed. No blocker, no fix; 4 new notes.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (M1) | src/main.py:119, src/db/session.py:32 | `dispose_engine` has no time limit (line unchanged since 1622d86; the call is new in this ticket). | Measured, Postgres paused: 0 idle connections 0.0 s; 1 idle connection not finished after 45 s; a lifespan exit with 5 idle was still in `asyncpg close` when my 120 s limit cut it. So on a frozen database the lifespan is not bounded by deadline + 13 s: docker kills the api at 75 s. Tracer is already flushed and turns have ended; lost are the two Valkey `aclose` and the `app_shutdown` log. | `asyncio.wait({asyncio.create_task(dispose_engine(db))}, timeout=...)`. |
| note (M2) | src/chat_pipeline/pipeline.py:395-402 | A stage call that swallows the cancel AND returns inside the 1 s wait goes on as if nothing happened. | Measured with fakes (release 0.2 s after deadline or cancel; context, reserve, retrieve, cited_chunks, source_meta, gateway): paid calls start, `done` is sent, saved `complete`, cache written (not for cited_chunks). Not reachable with real Postgres as measured: unpause 0.3 s after the cancel gave `error`, no paid call, in all 8 real-DB cases (four stages x deadline, cancel). | None needed now. |
| note (M3) | src/chat_pipeline/pipeline.py:457 | An abandoned `reserve` can finish after `settle`. | Measured with a fake: `reserve` completes after the turn's `settle`; nothing settles it. No effect with `AlwaysAllowBudget`. | Follow-up for E2-T13 (its 5 min clean-up covers it). |
| note (M4) | src/chat_pipeline/pipeline.py:397-398 | No test holds the strong reference to the abandoned task. | Mutant without `turns.add`: 263 pass; `finish(deps)` then returns at once, so the after-release asserts of `test_stage_that_never_unwinds` run before the stage comes back. The code is right. | Optional: `assert deps.turns` before `stuck.release.set()`. |

### Scope of the new part
`git diff --stat 1622d86..HEAD` (commits 2e63e7f, 88d58d9):
```
 backend/src/chat_pipeline/pipeline.py           |  92 ++++++++--------
 backend/src/chat_pipeline/store.py              | 113 ++++++++++++-------
 backend/src/main.py                             |   4 +-
 backend/tests/chat_pipeline/support.py          |  21 +++-
 backend/tests/chat_pipeline/test_cache_rules.py |  29 +++++
 backend/tests/chat_pipeline/test_turn_limits.py | 139 +++++++++++++++++++++++-
 backend/tests/integration/test_chat.py          |  18 +++
 backend/tests/unit/test_chat_route.py           |  66 ++++++++++-
 8 files changed, 390 insertions(+), 92 deletions(-)
```
No file outside the fix changed. Read: the whole source diff. It is the deadline task, `bounded` moved to store.py (only change: it returns the result), `_limited` on open_turn / seq0_status / replay (same SQL, same transaction, same errors), the emit guard, and the two shutdown constants (4 + 9 = the same 13). No `noqa`, skip or `type: ignore` added in src. The first results on unchanged lines (29 criteria, lock diff, callers) can be carried over.

### Mutants (own copy; chat_pipeline, llm_gateway, test_chat_route, test_lifespan = 263 pass unmutated; F3 on test_chat.py with real Postgres). All measured.
| mutant | result |
|---|---|
| F1 stages awaited under `asyncio.timeout` | red: test_stage_that_never_unwinds (8 of 8), test_deadline_and_no_held_connection |
| F1 no abandon on a shutdown cancel | red: test_stage_that_never_unwinds[*-cancel], test_cancel_during_stream |
| F2 `retrieval.cancel()` -> `pass` | red: test_hit_cancels_the_retrieval |
| F3 no `status = 'complete'` | red: test_history_rows |
| F3 no `model IS NOT NULL` | red: test_history_rows |
| F4 no `bounded` around settle | red: test_hanging_save_and_put_end[settle] |
| no guard at the top of `emit` | red: test_stage_that_never_unwinds[gateway-deadline], [gateway-cancel] |
| no wait of STAGE_CANCEL_S | red: test_slow_stream_close_is_before_settle |
| no `stages.cancel()` | red: the run hangs (240 s limit) |
| no strong reference to the abandoned task | stays green (M4) |
| no `_limited` on open_turn; on seq0_status; on replay (one each) | red: test_frozen_database |
| shutdown constants back to 5 / 8 | red: test_shutdown_bound_fits_the_grace_period |

### Checked and fine
| check | evidence |
|---|---|
| Abandoned stage, released after the 1 s (fakes; six stages x deadline, cancel) | measured: 0 events after the end, saved events = sent events, status `failed`, settle 1, no cache entry, no new paid call. Calls seen after release are the stuck call itself (reserve, gateway) or, in the retrieve fake only, the embed that the fake runs after its stuck part (the real retriever embeds before its SQL) |
| Frozen real Postgres at context, retrieve, source_meta, cited_chunks x deadline, cancel | measured with the real Retriever and store, unpause at +6 s: stream ends with `error UPSTREAM_INTERRUPTED` while still frozen, settle 1; after unpause no rows appear, seq 0 stays `running`, no call after. Unpause at +0.3 s: `error`, rows `failed`, settle 1. reserve and gateway have no SQL here (fakes only) |
| Frozen DB at open_turn, seq0_status, replay | measured, `DB_CONNECT_TIMEOUT_S=3`: 503 after 3.1 s, 503 after 3.0 s, stream `error UNAVAILABLE` after 3.1 s |
| settle once: deadline; shutdown cancel; cancel inside the 1 s wait | measured: 1 each; the third gives one `error`, task cancelled, saved `failed` |
| Gateway stream closes before settle | test_reserve_and_settle and test_slow_stream_close_is_before_settle pass; the no-wait mutant is red |
| `budget_month` still reaches the model calls | measured: contextvars at the gateway call are budget_month, tenant_id, turn_id (the later log lines of `_run` no longer carry budget_month) |
| Shutdown bound deadline + 13 s | measured with real lifespan, 3 turns, stuck source_meta, save and settle, deadline 3: exit 9.0 s on own deadline, 14.0 s with the cancel path (bound 16); settle 3 of 3. Frozen DB with no idle connection, deadline 5: 8.6 s (bound 18). With idle connections see M1 |
| Callers of the moved helpers | `git grep` for `_bounded`, `_read_exception`: none left |
| Unit, ruff, format, mypy at HEAD | 978 passed, 151 deselected; `All checks passed!`; 171 files formatted; mypy clean (51 files) |
| Integration at HEAD (own stack, copy of HEAD) | 151 passed |
| Worktree | `git status --short` empty; compose project e2t11r2-code removed |

### Not checked
- N1 to N7 of the first review were not re-raised. N1's window is about the same: the stage wait adds 1 s and the grace is 1 s shorter.
- uvicorn's own connection drain before the lifespan shutdown (by reading only that it comes first).
- A frozen Valkey; the built api image; live OpenAI, Kong, Cognito.
- Security, AI behaviour and database parts: other reviewers.
