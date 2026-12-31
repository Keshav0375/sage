verdict: FAIL late-reply-shortens-shed-level
sha: 3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/llm_gateway/shed.py:69-81 | A later "low tokens" reply overwrites a level set by a 429, with a shorter or no end time. The guard at :70-76 protects only `refused` (luna non-slow_down) levels, so terra `slow_down` and luna `slow_down` are unprotected. | Input: 429 `slow_down`, `retry-after: 60`, then a 200 from a concurrent call with remaining 1000/500000 and `x-ratelimit-reset-tokens: 120ms`. At t=11 `level()` is None for terra and for luna, so terra is called again 49 s early (it is already gone at t=0.12). With no reset header the level becomes `until=None` and one healthy reply removes it at t=10: also None. Ran `test_late_low_shortens` (4 cases, direct `observe`), all printed `None`. Ticket: "A level ends at the time in x-ratelimit-reset-tokens or retry-after". | When the new reply is not a 429 and the old level has a later `until`, keep it: `if level and level.until and not limited and (until is None or until < level.until): until = level.until`. Add the test. |
| fix | backend/src/llm_gateway/transport.py:224-226 | No test guards the `aread()` of a streamed 429. It is the only thing that lets the ladder see `slow_down` on a real connection. | Mutant with `aread()` removed: all tests pass. Real HTTP stub answering 429 `{"error":{"code":"slow_down"}}` on both routes: as written, terra level `refused=False` and luna `refused=False`; mutant, terra level None (terra not shed) and luna `refused=True` (passages only instead of low). The existing tests use `MockTransport` with an already-read body. | One `stub_server` test: terra 429 `slow_down` over HTTP, the next turn goes only to `/llm/degrade`. |
| fix | backend/src/llm_gateway/shed.py:66, backend/src/llm_gateway/breaker.py:47 | Two new branches have no failing test: "a luna 429 `slow_down` is low, not refused" (decision.md, E2-T12 research) and "a slow old call never extends an open time". | Mutants `role in ("degrade","aux")` without `and not slow_down`, and `elif ok is False:` without `self._opened is None`: 0 tests failed for each. The first would turn a luna slow_down into passages only when terra is short. | Add: luna `slow_down` still allows the degrade call; a late failure while open does not move the 30 s end. |
| note | backend/src/llm_gateway/gateway.py:121,132 | `shed.allows` stamps the 10 s test slot before it is known that a call will go out (breaker open, or luna `top_up` refused). | Terra level with no end, breaker open, t=10: routes `['/llm/degrade']`, `tested=10`. Recovery is delayed by up to 10 s more. Nothing leaks. | Optional: check `breaker.blocked` before `allows`. |
| note | backend/src/llm_gateway/shed.py:48-51 | Ticket says other calls keep the level until the test call returns. The code only spaces test calls 10 s apart. | A test call that runs longer than 10 s gets a second one beside it (by reading, not run). | Accept, or hold an in-flight flag. |
| note | backend/src/llm_gateway/gateway.py:267-279 (existing E2-T6 rule) | A 200 that closes before any token (empty body, or an in-stream `{"error":...}` event) gives `error UPSTREAM_INTERRUPTED`: no retry, no luna. | Ran `test_200_without_token`: one call to `/llm/answer`, then error. The ticket lists only 429, 5xx and transport error as triggers, so this follows it. | Follow-up only. |

## Acceptance criteria
Run: the six test files of the ticket, 47 passed. Whole non-integration suite: 1068 passed, 192 deselected. ruff check, ruff format, mypy src: clean. Test paths are under `backend/tests/`.

| # | code | test id (all PASSED) |
|---|---|---|
| 1 breaker | breaker.py:19-51, gateway.py:164,207 | llm_gateway/test_breaker.py::test_opens_after_5_in_30s, ::test_half_open_probe, ::test_window, ::test_429_does_not_open |
| 2 terra to luna | gateway.py:117-149 | llm_gateway/test_degrade.py::test_terra_to_luna, ::test_open_breaker_skips_terra |
| 3 retrieval only, no degrade mid stream | gateway.py:151-152,199 | test_degrade.py::test_retrieval_only, ::test_no_degrade_mid_stream |
| 4 slot | gateway.py:105-115 | llm_gateway/test_concurrency.py::test_queue_full_busy (default 100), ::test_slot_freed[5 cases], ::test_cancel_releases |
| 5 BUSY event | pipeline.py:360 | chat_pipeline/test_busy.py::test_error_busy |
| 6 shed ladder | shed.py:43-81, gateway.py:83,121,132 | llm_gateway/test_shed.py::test_terra_short_uses_luna[3], ::test_luna_short_stops_optional, ::test_both_refuse |
| 7 recovery | shed.py:36-52,77-90 | test_shed.py::test_recovery_from_header[2], ::test_recovery_after_10s (passes, but see finding 1) |
| 8 top_up refused | gateway.py:136-139 | test_degrade.py::test_fallback_needs_top_up[2] |
| 9 transport error degrades | gateway.py:195-204 | test_degrade.py::test_transport_error_degrades |
| 10 real HTTP stub | transport.py:224-227, gateway.py | integration/test_degrade_stub_kong.py::test_degrade_and_shed_headers |

## Leaks: slot, breaker probe, shed test call
Offline probes in a copy of the tree. 33 passed, 3 skipped (a failed probe reopens, so it has no retry to cancel).

- Cancel at send, 429 body read, retry top_up, fallback top_up, backoff sleep, close after a 200, close after a 500, mid-stream read; each with a normal call and with a half-open probe: task ends cancelled, slot back to 1 of 1, `_probing` False, no new request.
- Early `aclose` and `athrow` at `degraded`, `delta`, `citation`, `usage`, `done`: slot back, no probe held.
- Exception (`RuntimeError` from send): `test_slot_freed[exception]`.
- Slot wait, 200 trials: release then cancel, cancel then release (all cancelled); release just before and after the queue deadline (all Busy). 40 trials with release, timeout and, in half, a caller cancel inside one timeout callback: Busy or cancelled. The semaphore value was 1 after every trial: no lost and no extra slot.
- Busy: raised before the slot `try`, so nothing is released that was not taken.
- Shed test call: it is a timestamp, not a held token, so it cannot leak; `test_cancelled_test_call_does_not_block` passed. See the two notes.
- A generator dropped without `aclose` keeps its slot until GC. The only answer caller uses `aclosing` (pipeline.py).

## Retry or fallback after the first token
No. `seen_token` stops `_events` from raising after any content or refusal delta, also when no event came out yet; `emitted` stops a replay on a close error (gateway.py:199). Both are guarded: removing either fails tests. `DegradedEvent` is only yielded before the first call to luna.

## Level and breaker state with concurrent or late replies
- Breaker: a late "call" result is ignored while open; only one probe at a time; a cancelled or 429 probe leaves it half-open. No wrong state found. Failures that finished before the open are cleared by a good probe.
- Shed: `refused` is protected against late low replies; other 429 levels are not (finding 1).

## Tests with the feature removed
25 mutants in a temp copy, each against tests/llm_gateway, tests/chat_pipeline, the new integration test and test_settings.py. 22 were caught: breaker off, window, 429 counted, drop not counted, retry ignores breaker, cancel checks, both after-token guards, shed off, late-refused guard, healthy recovery, test stamp, 20% boundary, Kong reply filter, post_json observe, slot, Busy mapping, luna model saved, fallback top_up, unsent-terra discount, connection limit, probe reset. 3 survived: the findings above.

## Checked and fine
- Callers: `Busy` is mapped at pipeline.py:360 and is in `_RETRYABLE`; `on_response` is set only by the gateway; changed old tests match plan.md "Existing tests that change".
- Kong reply filter: Kong's `rate-limiting` 429 is told by `x-kong-response-latency`; test_shed.py::test_kong_429_starts_no_level passed (UNVERIFIED against a real Kong here).
- Odd headers (5000-digit numbers, 400-digit duration, `nan` retry-after, deeply nested 429 body): no exception.
- Config: four keys with `gt=0` in config.py, `.env.example`, compose; `test_gateway_limit_settings` passed.
- Scope: the EMBED_DIM cap, backfill timezone test and https JWKS test are E2-T13 follow-ups assigned to this ticket (decision.md).
- No new skip, noqa (except the named `Busy` class) or type ignore in src; no prompt or answer text in new logs.
- No paid or live call. Worktree `git status` clean, HEAD unchanged.

## Not checked
- Real Kong and real OpenAI (header names, `slow_down` field): no key; E9-T1.
- `make test-integration` and `check_compose.sh`: only the new stub test was run.
