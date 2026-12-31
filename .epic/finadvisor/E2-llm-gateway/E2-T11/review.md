verdict: PASS
sha: 88d58d92d558c905397ebb3e2a2932748510e5d9

Base: origin/master c6484e5. Paths are under `backend/`. Attempt 2.

| Lens | Result | Report |
|---|---|---|
| code | PASS, 4 notes | `research/review-code.md` |
| security | PASS, 1 note | `research/review-security.md` |
| ai | PASS, 2 notes | `research/review-ai.md` |
| database | PASS, 3 notes | `research/review-database.md` |

How I confirmed: I read pipeline.py, store.py, main.py, session.py, chat.py, turn_stream.py and the new tests, and checked each note at its line. I have no shell, so "measured" means that a part ran it. The launch prompt listed execution.md as an input; I did not read it and told the parts not to, because my role judges the code only.

Scope: all four parts report the same `git diff --stat 1622d86..HEAD`: 8 files, all part of the fix (3 source, 5 test). No migration, grant, SQL text, config, compose or lock file changed. The first review's results for the other files carry over.

## Standing findings

No blocker and no fix.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| (none) | | | | |

## The first review's findings

| Finding | Now | Evidence (measured by the code part) |
|---|---|---|
| F1 deadline on a frozen database | fixed | `_within_deadline` (pipeline.py:384-402) runs the stages in their own task and gives up 1 s after the cancel. With a paused Postgres and the real `Retriever`, the stream ends with `error UPSTREAM_INTERRUPTED` while the database is still frozen, and settle runs once. Mutant `asyncio.timeout`: `test_stage_that_never_unwinds` red, 8 of 8. |
| F1, second part: `open_turn`, `seq0_status`, `replay` | fixed | `_limited` (store.py:227) uses `DB_CONNECT_TIMEOUT_S`. The first two give 503, `replay` gives `error UNAVAILABLE`. Removing it from any one turns `test_frozen_database` red. |
| F2 a hit cancels the retrieval | fixed | `test_hit_cancels_the_retrieval`; mutant red |
| F3 turns kept out of the history | fixed | `test_history_rows` now has a refused, an interrupted and a passages-only turn; both mutants red on a real Postgres |
| F4 settle that hangs | fixed | `test_hanging_save_and_put_end[settle]`; mutant red |

## Done-when results

- **Abandoned stage task.** Once the turn has ended it sends no event, starts no paid call and changes nothing that is saved (measured at six stages, for deadline and cancel; `emit` raises after `done` or `error`). One exception exists with a stub only: note N11.
- **Settle once.** Measured for the deadline, a shutdown cancel, and a cancel inside the 1 s wait after the deadline.
- **Order.** The gateway stream closes before settle, also with a slow close; the mutant without the wait is red.
- **Shutdown bound.** The wait for turns holds at `TURN_DEADLINE_S` + 13 s: 9.0 s and 14.0 s against 16 s, with a stuck stage, save and settle. The whole lifespan exit is not bounded on a frozen database: note N8.
- **Pool.** An abandoned call holds 1 connection when it was already connected, 0 when it needed a new one. With all 15 held, each new request gets 503 after 10.0 s. After the unpause: 0 checked out, no lock, no open transaction, and a new turn ends `done`.
- **Late `open_turn` commit.** The same key gets `error UPSTREAM_INTERRUPTED` after 30 s, another body gets 409, a new key works at once. No second conversation. The ticket orders this for a dead producer.
- **Late `save` commit.** One user row, one assistant row, one outbox row, seq 0 `done`.
- **Money.** `reserve` comes before each paid call. The ledger rows that exist carry `turn_id`, `tenant_id` and `budget_month`.
- **Security.** No marker text in logs or bodies, also when an abandoned call raises late. The 404 rules did not change, and a timeout is the same 503 for each id. gitleaks is clean.
- **Tests at HEAD.** Unit 978 passed, integration 151 passed; ruff, format and mypy clean. All parts left the worktree clean.

## Notes (do not fail the ticket)

N1 to N7 are from the first review, with today's lines. N8 to N12 are new.

| # | file:line | note | lens |
|---|---|---|---|
| N1 | src/chat_pipeline/store.py:195-198, src/main.py:55 | A cancel that lands inside `settle` stops that call. It needs a shutdown, a turn at its deadline and stores that hang, all together. The window is about the same as before. | code |
| N2 | src/chat_pipeline/pipeline.py:523-548 | On a cache hit the verify hook gets the child text and the `as_of` version; live it gets the parent text and the passage's version. No effect with the hook of this ticket. | ai |
| N3 | src/chat_pipeline/pipeline.py:790-798 | If a save commits but its reply is lost, the retry hits the primary key: the rows are right, but the log says `turn_save_failed` and the cache put is skipped. | database |
| N4 | src/chat_pipeline/sse.py:53 | No test holds `pending.cancel()` at a disconnect. (The other line of this note, the `cancelling()` branch, is gone.) | code |
| N5 | src/chat_pipeline/pipeline.py:735, 368 | `done` goes out before the save, as the ticket orders. A next turn sent at once finds no history. | code |
| N6 | src/chat_pipeline/turn_stream.py:122-132 | A `Last-Event-ID` above the last seq gives an empty stream for a finished turn. | code |
| N7 | src/api/chat.py:65-71 | Broken JSON with no token gives 422, not 401. No data and no echo. | security |
| N8 | src/main.py:130, src/db/session.py:32 | `dispose_engine` has no time limit. With Postgres paused and an idle pooled connection (the normal state) it does not return (measured: over 60 s), so docker kills the api at 75 s. The turns have ended by then. Lost: the two Valkey closes and the `app_shutdown` log line. | code, database |
| N9 | src/db/session.py:21 | No client-side `command_timeout`: an abandoned call keeps its connection until the server answers. On a silent network loss that is until TCP gives up (by reading). | database |
| N10 | src/chat_pipeline/pipeline.py:397, src/chat_pipeline/store.py:204 | Two right lines that no test holds: the strong reference to the abandoned task, and `read_exception` (without it asyncio logs the exception text of a late raise). | code, security |
| N11 | src/chat_pipeline/pipeline.py:395-402, src/llm_gateway/gateway.py:99-111 | Stub only. A stage that swallows the cancel and returns within 1 s goes on with paid calls and ends `done`, with events, status and cache in agreement. A `top_up` that swallows it and returns after the end sends one more paid call. Today's code does not do this: real `httpx` swallowed 0 of about 3,900 cancels, and `AlwaysAllowBudget` has no await. | ai, code |
| N12 | src/chat_pipeline/pipeline.py:454 | An abandoned `reserve` can finish after `settle`. No effect with `AlwaysAllowBudget`. | ai, code |

## Dropped findings

No finding was dropped as false. The parts raised notes only, and I raised none of them. The closest call was N8: the `dispose_engine` call is new in this ticket. It stays a note because the ticket and the plan bound the wait for turns, which holds, and no message, settle or row is lost.

## Follow-ups (real, but outside this ticket)

The executor files these. I found no file for them in `follow-ups/` yet.

1. **E6-T1 (must be filed before the merge; its ticket does not name it).** On a cache hit, re-read the parent text and keep the passage's `doc_version` in the cache entry, before a stricter hook runs. Treat a stored sentence that fails as a miss; today it gives `refusal UNVERIFIED` until the TTL ends. Kept citations must be the same objects the hook got, because pipeline.py:560 looks them up by value.
2. **E2-T13.** N1, N11 and N12: `settle` should close the `turn_id`, so that a later `reserve` or `top_up` is refused; else a hold stays until the 5 min clean-up. A provider call cancelled before its response headers leaves no ledger row (measured), by a cache hit or by the deadline. The reservation assumes 6,100 input tokens, but a body of about 36,000 was measured in the first review.
3. **E2-T12.** Set `turn.model` on `degraded answer_model_unavailable`; else the fallback answer is saved under the name of the answer model.
4. **E2-T17.** Add indexes on `messages` for `(tenant_id, conversation_id, id)` and `(tenant_id, turn_id)`: with 500,000 messages in one tenant the history read took 484 ms and the replay 145 ms (measured in the first review).
5. **E3.** N5 and N6: send the next turn after the stream closes; treat an empty resume stream as ended. After a 503 or an `UPSTREAM_INTERRUPTED`, retry with a new `Idempotency-Key`.
6. **E7-T18 or E2-T16.** The access log writes the raw path, so text in place of `turn_id` is logged (src/main.py:244, unchanged code). The free-text `X-Request-Id` is already in `follow-ups/E2-T15-client-request-id.md`.
7. **No owner yet.** The database client: N8 (give `dispose_engine` a limit of about 2 s, for example with `bounded`), N9 (`command_timeout`), and no `pool_pre_ping` (src/db/session.py:14).
8. **Factory.** In `worktree.py run`, exported ports win over `ENV_FILE`; a second stack needs `env POSTGRES_HOST_PORT=... make ...`.

## Not checked

- Live OpenAI, Kong or Cognito; the built api image; trivy and pip-audit were not run again (lock files and Dockerfiles did not change).
- A frozen Valkey, a network that drops packets, and uvicorn's own connection drain before the lifespan ends.
