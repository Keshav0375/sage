verdict: FAIL level-guard-halves-untested
sha: 47cabb823839bbb10336c06d9a874ccfeaadd6af

F1 to F4 and N2 are closed, N1 is closed except for stacked gzip. No behaviour defect fails the ticket. One `fix` stands: two halves of the level guard can be removed with every test green. It needs two small tests in `test_shed.py`, no source change.

Scope: only 3155e8a..47cabb8 (shed.py, transport.py, test_breaker.py, test_shed.py) was reviewed in this round. The rest is carried over from the review of 3155e8a (`history/attempt-3/review.md`).

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix (F6) | backend/tests/llm_gateway/test_shed.py:235-250, for backend/src/llm_gateway/shed.py:75-76 | Two halves of the guard have no test that can fail (same class as F4). | (a) Change the new clause `level.limited and not limited` to `level.limited`: a newer 429 with a longer `retry-after` is then ignored. All green. (b) Drop `level.until is not None or`: a late 200 at t=30 then cuts a 60 s level, which is F1 again. All green. Run by the code part; I confirmed by reading: every late reply in the tests lands at t=5, and no test sends a second 429 to a `slow_down` level. Fix: add a late reply at t=30 for the 60 s level, and one test where a second `slow_down` with a longer `retry-after` moves the end later. | code |
| note (F5, lowered) | backend/src/llm_gateway/shed.py:79-83 | A second 429, or a second low 200 on a low-token level, takes the newer end time also when it is earlier or missing. | 429 `retry-after: 60` at t=0, then an older call's 429 with `retry-after: 2` at t=5: terra is called at t=7. Plan Decision 9 says a level with an end time never ends early, and the comment at :78 says more than the guard does. See Dropped for why it does not fail. | code, ai |
| note (N1 rest) | backend/src/llm_gateway/transport.py:405-407 | The 64 KB cap is checked after httpx has decoded a whole network chunk. | 1.8 KB of `gzip, gzip` reached 2.4 GB and stalled the loop for 0.86 s. Only OpenAI or Kong can send it. | security |
| note (C1) | backend/src/llm_gateway/transport.py:403-409 | A cancel exactly one loop tick after the 1 s limit interrupts httpcore's close. | One pool connection stays ACTIVE. The turn still ends as a cancel, with slot and probe free. No connection limit is set, so nothing starves. | security |
| note (N7) | backend/src/llm_gateway/shed.py:73-78 | A low 200 that is newer than the 429 is ignored too, also the turn's own retry. | Terra 429 `retry-after: 1`, retry gives 200 with low tokens and reset 6 min: the next turn after 1 s calls terra once more, and that reply starts the level again. | code, ai |
| note (N8) | backend/src/llm_gateway/transport.py:403 | No test covers a cut 429 body. | Without `suppress(httpx.RequestError)` all tests stay green, and a cut 429 would then count as a breaker failure. Same gap at 3155e8a. | code |
| note (N9) | backend/src/llm_gateway/shed.py:18,82 | The one-hour cap is not in decision.md; the ticket says a level ends at the header time. | A real limit over 1 h gives one extra call per hour. One line in decision.md is enough. | ai |

For the fix round: F6 is the only required work. F5, N7 and N8 are optional. If F5 is taken, keep the later end time when a live level is replaced and test that; if not, record it as a decision. Neither choice fails the next review.

## Earlier findings
| id | state | evidence |
|---|---|---|
| F1 | closed | No 200 changes a 429 level that has an end time (state table of 10 old states by 4 reply kinds). Through the gateway: luna at 5.2, 15 and 59.9 s, terra at 60 s; 3155e8a called terra at 5.2 s. Removing the clause turns `test_late_reply_keeps_a_429_level` red in all 4 cases. The gap in its test is F6. |
| F2 | closed | Over real sockets the turn goes to luna after at most 1.03 s for a drip, a stall after the headers and a stall half way, and at once for a cut, bad gzip or too big body. Nothing is raised. With `retry-after: 1.5` it is 3.5 s per model. |
| F3 | closed | `test_slow_down_over_http` uses a real socket; it goes red without the read and without setting `_content`. |
| F4 | closed | `test_luna_slow_down_keeps_degrade` and `test_late_failure_does_not_extend_open_time` go red when their branch is removed. |
| N1 | closed for plain and single gzip | 500 MB: peak 88 MB plain (was 1.7 GB), 280 MB gzip. Stacked gzip is open as a note. |
| N2 | closed | `1e308`, `3601` and huge reset values end at 3600 s; nan, inf and negative values give no end time and recover after a healthy reply. Mutant goes red. |
| N3 to N6 | carried over | gateway.py and breaker.py are unchanged. |

## New tests seen to fail (scratch copy)
| branch removed | test that goes red |
|---|---|
| `level.limited and not limited` | `test_late_reply_keeps_a_429_level` (4 cases) |
| one-hour `min` | `test_huge_retry_after_is_capped` |
| `and not slow_down` | `test_luna_slow_down_keeps_degrade` |
| breaker `self._opened is None` | `test_late_failure_does_not_extend_open_time` |
| the body read | `test_slow_down_over_http`, `test_cancel_during_429_body` |
| total time limit | `test_dripped_429_body_is_cut_off` |
| size cap | `test_too_big_429_body_is_unknown` |

Every new test fails for at least one removed branch. The two guard halves of F6 have no such test.

## Cancel and deadline during the 429 body read
Run with one slot and a half-open breaker, so the call is the probe, for terra and luna.

| how | ends as | after |
|---|---|---|
| `task.cancel()` in a drip or a stall | CancelledError | no new call, slot 1, probe free |
| outer `asyncio.timeout` (turn deadline) | TimeoutError | same |
| cancel or deadline in the same tick as the 1 s limit | CancelledError or TimeoutError | same |
| cancel one tick later | CancelledError | same, one connection left open (C1) |

A next call on the same client got its own reply in 2620 pairs.

## Result per lens
| lens | part verdict | standing | report |
|---|---|---|---|
| code | FAIL newer-reply-cuts-level-short | F6 (F5 lowered) | research/review-code.md |
| security | PASS, 2 notes | none | research/review-security.md |
| ai | PASS, 3 notes | none | research/review-ai.md |

Clean copy: 341 tests of `llm_gateway` and `chat_pipeline` passed, `test_degrade_stub_kong.py` 1 passed, ruff, format and mypy clean, the 4 socket tests passed 5 times. gitleaks on the range is clean.

## Dropped findings
- F5 as a `fix` (code), lowered to a note. The end time comes from the provider's newest 429, which the ticket names as the source; the behaviour is the same at 3155e8a, and a repeat review does not fail unchanged behaviour. The harm is an early terra call, which falls back to luna if it gets another 429. The AI part rated it a note too.
- Private `response._content` (code: note). Guarded by `test_slow_down_over_http`.

## Follow-ups (real, but outside this ticket)
- The three of the 3155e8a review stay: `optional_aux_allowed()` without rerank traffic, the model id of a `Busy` turn, and a size cap for `post_json`.

## Not checked
- Real OpenAI and Kong: header names, the `slow_down` field, real 429 bodies (E9-T1).
- The full `make test-integration` and `check_compose.sh` in this round.
- Worktree state: each part reports HEAD 47cabb8 and an empty `git status` at its end; I have no shell to repeat it.
