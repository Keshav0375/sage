verdict: PASS
sha: 3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72

No blocker and no fix finding. Four notes. All runs used stubs: no paid or live call.

| severity | file:line | defect | how it fails (stub input -> output) | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/gateway.py:83 (shed.py:44, :99) | `optional_aux_allowed()` never lets a test call out. A level with no end time ends only on a healthy rerank or degrade reply. | aux reply low (or `slow_down`, or bare 429) with no reset header -> `False` at t=11, 100 and 1e7; `True` only after a later healthy aux reply. The api clears it by rerank traffic. A process with no rerank or degrade traffic keeps it on for good. No caller today (grep: only the definition). | When the first caller lands (summaries, online judge), let one optional call through every `TEST_AFTER_S`. |
| note | backend/src/llm_gateway/shed.py:94-99 | The end time from a header has no cap. A healthy reply never clears a level that has an end time. | low reply whose reset header says 999999h, or 429 with retry-after 1e12 -> still on at t=1e7, also after a healthy reply. With the 429 form, terra 500 gives passages only for the life of the process. Needs a bad header from the provider. | Cap `wait`, for example at one day. |
| note | backend/src/llm_gateway/gateway.py:214-218 | The one retry does not ask the shed ladder. The table says "terra short: do not call terra". | terra 429 `slow_down` with retry-after 1 -> calls `answer, answer`, level on. The retry is paid under `top_up`. The ticket's "retry rule applies first" allows it. | None needed; or skip the retry when the reply started a level. |
| note | backend/src/llm_gateway/gateway.py:141-143, 160-162 | After a refused fallback `top_up` there is no `_raise_if_cancelled()`. | terra 429, `top_up` turns the cancel into `RuntimeError` -> the cancelled task returns normally with `retrieval_only`. No new call. `TenantBudget.top_up` would need a driver that turns a cancel into an `Exception` (not shown). | Call `_raise_if_cancelled()` again before the `retrieval_only` yield. |

Also seen, too small for a row: a `Busy` turn is saved `failed` with the terra model id although no call went out (chat_pipeline/pipeline.py:685; run: no calls).

## Money: each call path
The budget fake records `reserve`, `top_up`, `settle` and calls in order. Amounts are USD for the stub bodies (gateway: terra 0.0073625, luna 0.000735875; pipeline: reserve 0.014725, D20 0.00946625, luna 0.00094625).

| Path | Order recorded | Reservation that covers it |
|---|---|---|
| terra | reserve 0.014725, top_up 0.00946625, CALL answer, settle | pipeline D20 `top_up` of the full terra worst case (pipeline.py:678) |
| terra retry | CALL answer, top_up 0.0073625, CALL answer | gateway `top_up` = terra worst case |
| luna after a sent terra | ..., top_up 0.000735875, CALL degrade | gateway `top_up` = luna worst case |
| luna after unsent terra, shed | CALL degrade, no top_up | the D20 terra amount, which is larger than the luna worst case |
| luna after unsent terra, breaker | CALL degrade, no top_up | the same |
| luna retry, after sent terra | top_up luna, CALL degrade, top_up 0.000735875, CALL degrade | its own `top_up` |
| luna retry, after unsent terra | CALL degrade, top_up 0.000735875, CALL degrade | its own `top_up` |
| breaker probe ok | CALL answer | the D20 amount |
| breaker probe 500 | CALL answer, no retry, top_up luna, CALL degrade | D20, then luna `top_up` |
| breaker probe 429 with retry-after | CALL answer, top_up 0.0073625, CALL answer | D20, then retry `top_up` |
| shed test call ok | CALL answer | the D20 amount |
| shed test call 500 | CALL answer, top_up terra, CALL answer, top_up luna, CALL degrade | D20 and two `top_up` |
| every `top_up` refused | CALL answer, top_up 0.0073625 False, top_up 0.000735875 False, no degrade | no second call |
| D20 refused | reserve, top_up False, no CALL, settle | passages only, saved model None |

No path makes a paid call without cover.

## Cancel: can a cancelled turn start a new paid call?
No. In every run the number of calls was the same before and after the cancel.

| Cancel point | Result |
|---|---|
| during send; same with a `ReadError` replacing the cancel | CancelledError, 1 call |
| 429 body read; same replaced | CancelledError, 1 call |
| retry `top_up` and fallback `top_up`: cancel passes, or is swallowed (returns True) | CancelledError, 1 call |
| retry `top_up` turns the cancel into `RuntimeError` | CancelledError, 1 call |
| fallback `top_up` turns the cancel into `RuntimeError` | returns normally, 1 call (note 4) |
| backoff sleep | CancelledError, 1 call |
| close after 500, after 429, and after a 200 with a read error before the first content; each also with close raising `ReadError` | CancelledError, 1 call |

A real httpx read timeout (stub server, terra silent, client timeout 0.2 s) leaves no false cancel: it retries, then answers from luna.

## Verifier, cache, saved model
Full pipeline runs over the real gateway.

| Case | Released | Saved model / status | Cache entries |
|---|---|---|---|
| terra ok | verified answer | terra / complete | 1 |
| terra 500 twice, luna ok | `degraded`, verified answer | luna / complete | 0 |
| luna: invented source S6 plus uncited sentence | `degraded`, refusal UNVERIFIED, no delta | luna / refused | 0 |
| luna: cut JSON | `degraded`, error MALFORMED_OUTPUT | luna / failed | 0 |
| luna 400 | `degraded`, error | luna / failed | 0 |
| luna drop after delta | `degraded`, delta, UPSTREAM_INTERRUPTED, no further call | luna / interrupted | 0 |
| terra drop after delta | delta, UPSTREAM_INTERRUPTED, no luna | terra / interrupted | 0 |
| both 500 | two `degraded`, stored passage text only | None / complete | 0 |

All luna deltas go through `_release` (the verifier). `cache_key` is set to None on each `DegradedEvent` and in `_passages_only`. No luna or passages-only answer was cached, saved as terra, or sent unchecked.

## Shed table (ticket) and arch 12.12
| Row | Stub run | Result |
|---|---|---|
| luna low or `slow_down` | aux low, or aux 429 `slow_down`, then terra 500 | optional `False`, degrade still called: match |
| terra short | terra reply low; terra 429 `slow_down` | next turn `degrade` only: match (retry inside the same turn: note 3) |
| terra short and luna refused | terra low, aux 429 | no model call, `retrieval_only`: match |
| luna refused, terra healthy | aux 429 | terra answers. Matches the ticket row ("terra short and luna refused"). The arch line "real 429 from luna, or both refuse" can be read more strictly |
| 12.12 terra 429/5xx before first content | 500 twice; 429 without retry-after | retry rule, then luna: match |
| 12.12 429 does not open the breaker | ticket test in the 329-test run | match |
| 12.12 fails mid-stream | drop after delta | UPSTREAM_INTERRUPTED, persisted, no cache: match |
| 12.12 budget used up | D20 refused | passages only: match |

## Recovery
| Trigger | Result |
|---|---|
| reset header, or retry-after | ends at that time, not 0.1 s before (test_shed.py::test_recovery_from_header, passed) |
| retry-after 0 | ends at once |
| retry-after as an HTTP date, reset 2s | the date is ignored, the reset value ends it |
| no header, terra | t=10 test call 500 -> luna; t=15 luna only; t=20 test call ok -> level off |
| no header, luna refused | degrade may test after 10 s; a healthy aux reply after 10 s clears it |
| stays on for good | only as in notes 1 and 2 |

## Checked and fine
- Tests -> `tests/llm_gateway` and `tests/chat_pipeline` 329 passed; `tests/integration/test_degrade_stub_kong.py` 1 passed.
- One way out, model ids -> grep of `llm_gateway` for provider hosts and keys, and of added src lines for model ids: no hit.
- Changed cassette -> one more `/llm/degrade` 500 in a file marked `UNVERIFIED (hand-made)`; matches the 4 expected calls.
- Prompt file, prompt version and cache key fields unchanged.
- Worktree `git status` clean, HEAD unchanged at the end.

## Not checked
- Real OpenAI headers, the `slow_down` code field and latency -> no key; UNVERIFIED (E9-T1).
- That a real Kong 429 carries `x-kong-response-latency` -> no live Kong run; the code relies on Kong's default headers.
- Real `TenantBudget` against Postgres under these paths -> budget fake only; budget.py is not changed.
- Altered-quote and extra-number checks -> that verifier is E6-T1, not this ticket.
- Cancel while waiting for a slot -> read only (`asyncio.timeout` around `acquire`, before any call).
