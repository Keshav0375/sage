verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680

Third review, short: only commit ef72351 is new since the second review passed the ticket at 88d58d9. Paths are under `backend/`.

| Lens | Result | Report |
|---|---|---|
| code | PASS, nothing new, 4 notes carried over | `research/review-code.md` |
| security | PASS, nothing new, 1 note carried over | `research/review-security.md` |
| ai | PASS, 1 small new note (N13), 2 carried over | `research/review-ai.md` |
| database | PASS, nothing new, 3 notes carried over | `research/review-database.md` |

Scope: all four parts report the same `git diff 88d58d9 --stat`: `tests/conftest.py`, `tests/integration/conftest.py`, `tests/integration/test_chat.py`, 14 lines added and 4 removed. Nothing under `backend/src` changed, so the second review's results for the source carry over (`history/attempt-5/review.md`).

How I confirmed: I read the changed test files, `src/cache/valkey.py`, the two unit test files and `turn_stream.py`. I have no shell, so "measured" means that a part ran it. The launch prompt listed execution.md as an input; I did not read it and told the parts not to, because my role judges the code only.

## Standing findings

No blocker and no fix.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| (none) | | | | |

## Done-when: the longer limit hides no defect

| Check | Result | Evidence |
|---|---|---|
| A unit test proves the 50 ms default | yes | `tests/unit/test_answer_cache_valkey.py:115-116` asserts 0.05 for connect and socket. Measured: raising either default to 1 s turns `test_build_valkey_options` red. |
| A unit test proves the 15 s XREAD client | yes | `tests/test_lifespan.py:35`. Measured: red when the value is 1 s, and red when `main.py:92` drops the keyword. |
| The app's XREAD client keeps 15 s under the patch | yes | Measured: `valkey_stream` has socket limit 15.0, `valkey` has 1.0 |
| `test_valkey_stopped` still tests a stopped Valkey | yes | Closed port at `test_chat.py:800`, `valkey_error` still asserted at line 818; passed. A refused connection does not wait for the limit. |
| The patch is undone after each test | yes | Measured in the next test: `_CONNECT_TIMEOUT_S` is 0.05 and `src.main.build_valkey` is the original |
| A silent Valkey is still a miss at 50 ms | yes | `test_silent_server_is_a_miss` passed; a probe gave a miss for `get` and `put` in 52 ms each |
| No integration test relied on 50 ms | yes | By reading, all Valkey tests in `test_chat.py` and `test_answer_cache.py` |
| No database setting changed | yes | By reading: `test_chat.py:257-260` patches only the Valkey limits |
| No secret, no way into production | yes | gitleaks clean on the commit; `VALKEY_TEST_TIMEOUT_S` is only under `tests/` |
| Worktree clean, no shared compose project | yes | All parts report an empty `git status --short`. Only the code part started containers (project `e2t11rv3`, own ports, removed). |

Tests run at ef72351: `test_chat.py` 19 passed and `test_answer_cache.py` 13 passed on real Postgres and Valkey; the two unit files 5 passed; ruff, format and mypy clean.

## Follow-ups of the last review: are they filed?

All eight are found in the three files.

| # | Follow-up | File in `follow-ups/` |
|---|---|---|
| 1 | E6-T1: parent text and `doc_version` on a cache hit, a failed stored sentence is a miss, same citation objects | `E2-T11-e6-verifier-and-guard.md` |
| 2 | E2-T13: `settle` closes the `turn_id`, no ledger row before headers, 6,100 tokens | `E2-T11-notes-for-later-tickets.md` |
| 3 | E2-T12: `turn.model` on the fallback | `E2-T11-notes-for-later-tickets.md` |
| 4 | E2-T17: two indexes on `messages` | `E2-T11-notes-for-later-tickets.md` |
| 5 | E3: next turn after the stream closes, empty resume stream, new key on retry | `E2-T11-notes-for-later-tickets.md` |
| 6 | E7-T18 or E2-T16: raw path in the access log | `E2-T11-notes-for-later-tickets.md` (E2-T16 item) |
| 7 | Database client: N8, N9, `pool_pre_ping` | `E2-T11-frozen-database-limits.md` (no owner yet) |
| 8 | Factory: exported ports win over `ENV_FILE` | `E2-T11-notes-for-later-tickets.md` |

The missing tests of N4 and N10 are in `E2-T11-frozen-database-limits.md` too, and N7 is in the E2-T16 item.

## Notes (do not fail the ticket)

N1 to N12 are repeated from the second review; the source lines did not change. N13 is new.

| # | file:line | note | lens |
|---|---|---|---|
| N1 | src/chat_pipeline/store.py:195-198, src/main.py:55 | A cancel that lands inside `settle` stops that call. It needs a shutdown, a turn at its deadline and stores that hang, all together. | code |
| N2 | src/chat_pipeline/pipeline.py:523-548 | On a cache hit the verify hook gets the child text and the `as_of` version; live it gets the parent text and the passage's version. No effect with the hook of this ticket. | ai |
| N3 | src/chat_pipeline/pipeline.py:790-798 | If a save commits but its reply is lost, the retry hits the primary key: the rows are right, but the log says `turn_save_failed` and the cache put is skipped. | database |
| N4 | src/chat_pipeline/sse.py:53 | No test holds `pending.cancel()` at a disconnect. | code |
| N5 | src/chat_pipeline/pipeline.py:735, 368 | `done` goes out before the save, as the ticket orders. A next turn sent at once finds no history. | code |
| N6 | src/chat_pipeline/turn_stream.py:122-132 | A `Last-Event-ID` above the last seq gives an empty stream for a finished turn. | code |
| N7 | src/api/chat.py:65-71 | Broken JSON with no token gives 422, not 401. No data and no echo. | security |
| N8 | src/main.py:130, src/db/session.py:32 | `dispose_engine` has no time limit. With Postgres paused and an idle pooled connection (the normal state) it does not return (measured: over 60 s), so docker kills the api at 75 s. The turns have ended by then. Lost: the two Valkey closes and the `app_shutdown` log line. | code, database |
| N9 | src/db/session.py:21 | No client-side `command_timeout`: an abandoned call keeps its connection until the server answers. On a silent network loss that is until TCP gives up (by reading). | database |
| N10 | src/chat_pipeline/pipeline.py:397, src/chat_pipeline/store.py:204 | Two right lines that no test holds: the strong reference to the abandoned task, and the use of `read_exception` (without it asyncio logs the exception text of a late raise). | code, security |
| N11 | src/chat_pipeline/pipeline.py:395-402, src/llm_gateway/gateway.py:99-111 | Stub only. A stage that swallows the cancel and returns within 1 s goes on with paid calls and ends `done`, with events, status and cache in agreement. A `top_up` that swallows it and returns after the end sends one more paid call. Today's code does not do this: real `httpx` swallowed 0 of about 3,900 cancels, and `AlwaysAllowBudget` has no await. | ai, code |
| N12 | src/chat_pipeline/pipeline.py:454 | An abandoned `reserve` can finish after `settle`. No effect with `AlwaysAllowBudget`. | ai, code |
| N13 | tests/unit/test_answer_cache_valkey.py:95-109 | Older than this commit: the silent-server test covers `get` only, not `put` or the stream writer. Both were measured fine today. | ai |

## Dropped findings

None. The parts raised no blocker and no fix. N13 stays a note: the code is right, and `test_build_valkey_options` pins the limits that all these calls use.

## Follow-ups (real, but outside this ticket)

The eight above, all filed. N13 is not filed; it fits the list of missing tests in `E2-T11-frozen-database-limits.md`.

## Not checked

- The CI runner: nobody reproduced its slowness, so that 1 s is enough there is UNVERIFIED until the next CI run.
- The whole unit and integration suites at ef72351. The last full run was at 88d58d9 (978 and 151 passed).
- As before: live OpenAI, Kong or Cognito; the built api image; trivy and pip-audit; a frozen Valkey behind the whole app; a network that drops packets; uvicorn's own connection drain.
