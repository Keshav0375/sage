verdict: FAIL late-reply-shortens-shed-level
sha: 3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72

No blocker. Four `fix` findings stand: two behaviour defects and two test gaps. All fit in one fix round (`shed.py`, `transport.py`, tests).

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix (F1) | backend/src/llm_gateway/shed.py:69-81 | A late "low tokens" 200 overwrites a level that a 429 `slow_down` started. The guard at :70-76 needs `level.refused`, which is False for every `slow_down` level. | Terra 429 `slow_down`, `retry-after: 60` stores `until=60`. A concurrent call then lands with 1000/500000 left and reset `120ms`: `until` becomes 0.12 and terra is called about 60 s early. With no reset header, `until` becomes None: a test call goes out at t=10. Same for luna. Breaks the ticket ("A level ends at the time in `x-ratelimit-reset-tokens` or `retry-after`") and plan Decision 9 ("a level with an end time never ends early"). Reproduced by the code part (4 cases); I traced the same result. Fix: a reply that is not a 429 never ends a 429's level before its time. Add the test. | code |
| fix (F2) | backend/src/llm_gateway/transport.py:224-226 | The new `aread()` of a streamed 429 has no total time limit. It runs before the ladder sees the reply and before the fallback. | Local stub: a body of 1 byte per 4 s never trips httpx's 5 s read timeout, so the turn hangs until its 60 s deadline, holds its slot and never reaches luna. A stalled body costs 5 s per attempt. Before this diff this body was not read. Fix: a short `asyncio.timeout` around the read; on expiry the code is "unknown", as for a cut body. Cap the decoded bytes in the same edit (see N1). Add a drip test. | security |
| fix (F3) | backend/src/llm_gateway/transport.py:224-226 | No test covers that read on a real connection. | With `aread()` removed all tests stay green, but over real HTTP terra `slow_down` starts no level and luna `slow_down` becomes "refused" (passages only). Cause: every 429 in the tests is a `MockTransport` response whose body is already read, and the integration stub sends only 500 and 200 (confirmed). Fix: one `stub_server` test, terra 429 `slow_down`, next turn only `/llm/degrade`. | code |
| fix (F4) | backend/src/llm_gateway/shed.py:66, backend/src/llm_gateway/breaker.py:47 | Two new branches have no test that can fail. | Dropping `and not slow_down` (the ticket's row "luna, low tokens or `slow_down`: the degrade call goes on") or `self._opened is None` ("a slow old call never extends an open time") turns no test red. No test sends a luna `slow_down` (confirmed by grep). Fix: one test each. | code |
| note (N1) | backend/src/llm_gateway/transport.py:226 | No size cap on the 429 body. | Stub: 500 MB took RSS to 1.7 GB; 306 KB of gzip took it to 1.1 GB. Only OpenAI or Kong can send it, and `post_json` already reads bodies with no cap (E2-T9 entry in decision.md), so this alone does not fail the ticket. | security |
| note (N2) | backend/src/llm_gateway/shed.py:77-80 | Header end times have no upper bound. | `retry-after: 1e308` keeps a model off until restart, for all tenants. Lowered, see Dropped. A `min(...)` in the F1 edit closes it. | security, ai |
| note (N3) | backend/src/llm_gateway/gateway.py:121,132 | `allows` spends the 10 s test slot before it is known that a call goes out (breaker open, or luna `top_up` refused). | Recovery comes up to 10 s later. Nothing leaks. | code |
| note (N4) | backend/src/llm_gateway/shed.py:48-51 | Test calls are spaced by time, not by "until it returns". | A test call that waits more than 10 s for headers gets a second one beside it. By reading, not run. | code |
| note (N5) | backend/src/llm_gateway/gateway.py:208-213 | The one retry does not ask the ladder. | Terra 429 `slow_down` with `retry-after: 1` is retried once, paid under `top_up`. The ticket's "retry rule applies first" allows it. | ai |
| note (N6) | backend/src/llm_gateway/gateway.py:138-152 | No cancel check after a refused fallback `top_up`. | If `top_up` turned a cancel into an error, the turn ends as `retrieval_only`. No paid call. Not shown with the real `TenantBudget`. | ai |

## Result per lens
| lens | part verdict | standing | report |
|---|---|---|---|
| code | FAIL late-reply-shortens-shed-level | F1, F3, F4 | research/review-code.md |
| security | FAIL 429-body-read-unbounded | F2 | research/review-security.md |
| ai | PASS, 4 notes | none | research/review-ai.md |

The code part mapped all 10 acceptance criteria to named tests that pass. Criterion 7 (recovery) passes its tests, but F1 is a case they do not cover.

## Questions of the brief
| Question | Answer | Evidence |
|---|---|---|
| Can the slot leak? | No. | `release` is in a `finally` that starts straight after the acquire. Probes: cancel at send, 429 body read, both `top_up`s, backoff sleep, close and mid-stream read; early close at each event; exception. The slot came back each time. `Busy` is raised before the `try`, so it releases nothing. |
| Is a cancel while acquiring at the timeout handled? | Yes, no lost permit. | 200 trials around the queue deadline and 40 with release, timeout and (in half) a caller cancel in one callback: the semaphore was 1 after each. |
| Can the breaker probe leak? | No. | No await between `start` and the `try`; `finish` is in the `finally` (gateway.py:164-207). A cancel gives `ok=None` and frees the probe. |
| Can the shed test call leak? | No. | It is a timestamp, not a held token. At worst recovery is 10 s later (N3). |
| Can a cancelled turn start a new paid call? | No. | `_raise_if_cancelled` runs at the top of each attempt (gateway.py:161), so also after a swallowed cancel. Every cancel point was run, also with a `ReadError` replacing the cancel: 1 call before, 1 after. |
| Can a call go out without a reservation that covers it? | No. | Run with a recording budget fake: terra uses the D20 `top_up`; each retry, and luna after a sent terra, has its own `top_up`; luna after an unsent terra uses the larger D20 amount. A refused `top_up` makes no call. Not run against Postgres; `budget.py` is unchanged. |
| Retry or fallback after the first token? | No. | `seen_token` stops the raise in `_events`; `emitted` stops a replay on a close error (gateway.py:199). Removing either turns tests red. |
| Can reading a 429 body hang or raise past its limits? | It can hang, up to the turn deadline (F2). It does not raise. | Stalled, bad gzip, cut, not JSON and deeply nested bodies all end in a fallback. |
| Can a log line or event hold the key, the question or passages? | No for every log line and new event of the diff. | Logs hold a constant, role, status or class name; `Busy` is raised `from None`. By design, passages-only mode still sends stored passages to the user as `delta` and `citation`. |
| Is the worktree unchanged? | Yes, as all three parts report. | `git status` empty and HEAD 3155e8a at the end of each; I have no shell to repeat it. |

## Dropped findings
- Header end times without a cap (security: `fix`), lowered to N2. It needs a nonsense value from OpenAI itself; no user can set it, and the ticket says to follow the header. The AI part also rated it a note.
- 429 body size (security: part of its `fix`), lowered to N1: same trusted sender, and the same open point already exists in `post_json`.
- One tenant could fill the 100 slots (security: note). Not reproduced; the per-process slot is ordered by the ticket, and E2-T14 limits each tenant.
- A 200 that closes before any token gives `error` with no fallback (code: note). Decided: plan Decision 4, and the E2-T6 rule for triggers.

## Follow-ups (real, but outside this ticket)
- `optional_aux_allowed()` can stay False for good in a process with no rerank or degrade traffic, when the level has no end time. No caller today; it belongs to the ticket that adds the online judge (already in plan Out of scope).
- A `Busy` turn is saved as `failed` with the terra model id although no call went out (pipeline.py:681).
- A size cap for replies read by `post_json` in the transport.

## Not checked
- Real OpenAI and Kong: header names, the `slow_down` field, `x-kong-response-latency` on a real Kong 429 (E9-T1).
- The full `make test-integration` and `check_compose.sh`: only the new stub test was run here.
- pip-audit and trivy are not installed; the lock file and Dockerfiles did not change.
