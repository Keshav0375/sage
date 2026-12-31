verdict: FAIL plan-missing-criterion

Checked by reading the plan, ticket, research, arch and the worktree code. No test was run.
W = `context/.runtime/sde/worktrees/E2-T12/backend/`.

## Acceptance criteria

| # | Criterion | Result | Would the named test fail on wrong code? (evidence) |
|---|---|---|---|
| 1 | breaker opens, probes, success closes, window, 429 | fail | `test_opens_after_5_in_30s`, `test_window`, `test_429_does_not_open`: yes. `test_half_open_probe` (plan.md:12) does not prove "success closes": see Defect |
| 2 | terra 500,500 then luna; open breaker skips terra | ok | yes: events, paths and model asserted (plan.md:22-23) |
| 3 | both fail; drop after delta | ok | yes: exact event lists and request count (plan.md:25-26) |
| 4 | 101st raises Busy; freed or cancelled slot | ok | yes: `test_queue_full_busy` at 1.9 s and 2 s, `test_slot_freed` ids, `test_cancel_releases` |
| 5 | Busy to SSE error | ok | yes: without the edit at `W/src/chat_pipeline/pipeline.py:360` the code is UNAVAILABLE; `FakeGateway(on_start=)` exists (`W/tests/chat_pipeline/support.py:325`) |
| 6 | shed ladder | ok | yes: `test_both_refuse` goes red if the 20% row wins over "refused"; `at_20_percent` pins the boundary |
| 7 | recovery | ok | yes: a 10 s rule in place of the header end time, or a level that never ends, is red |
| 8 | top_up False | ok | yes: `allow_then_refuse` reaches the fallback's own guard |
| 9 | transport error twice | ok | yes: events and third request path |
| 10 | real transport, stub Kong | ok | yes: hook wiring, degrade, saved model. The stub must send the limit header as well as the remaining one |

## gateway.stream traced by hand (plan.md:103-121)

| Path | Result | Trace |
|---|---|---|
| terra 500,500, luna 200 | ok | 2 failures, one top_up, `_TierError(sent=True)`, full luna amount, D1, luna events |
| probe success | ok in the design, not tested | `finish(probe, True)` closes and clears |
| probe failure | ok | `finish(probe, False)` reopens, `blocked` stops the retry |
| probe 429 | ok | `None` gives the probe back; a retry may probe again (Decision 6) |
| probe cancelled or closed early | ok | `finally` runs `finish(probe, None)`; no await between `start()` and `try` |
| Kong's own 429 | ok | `_kong_made` skips `observe`, no breaker count, terra goes to luna |
| terra short, luna refused | ok | no terra, no top_up, D2, DR, no request |
| top_up refused | ok | retry refused: `_TierError`; fallback refused: D2, DR with no D1 |
| cancel at acquire | ok | Python 3.12 semaphore returns the permit; no await before the `try` |
| cancel at send, stream read, `aread`, `aclose` | ok | breaker `finally`, slot `finally`; a cancel replaced by `RequestError` is caught by `_raise_if_cancelled` |
| cancel at top_up or retry sleep | ok | `CancelledError` passes `except Exception`; a swallowed one is caught at the loop top |
| Busy | ok | raised on the first `anext`, before HTTP; `turn.fail` sends `BUSY`, retryable (`pipeline.py:83,276-282`) |

## Other checks

| check | result | evidence |
|---|---|---|
| no slot or probe leak | ok | plan.md:110-111, 121; caller reads under `aclosing` (`pipeline.py:686`) |
| no paid call without a reservation (D20) | ok | retry and sent-terra fallback top up; skipped terra uses the pipeline's terra top-up (plan.md:119); other roles send once |
| change together: config, `.env.example`, compose, pins, fakes | ok | plan.md:80, 123-130; no key is required, so no `.env.integration` or `TEST_ENV`; `EMBED_DIM` above 1024 is set by no file (grep) |
| callers listed | ok | grep of `LLMGateway(`, `gateway_over(`, `build_http_client`: `main.py:95-104` shares one transport with embed and rerank; signatures stay valid |
| existing tests that change | ok | `test_retry.py` CASES, `test_retry_top_up.py:46`, `test_transport_ledger.py:196-199`, cassette (repeat rule `W/tests/helpers/http_replay.py:270`). Integration not run; `Kong` of `test_budget.py:794` answers 200 |
| paths and symbols | ok | existing ones opened; new ones marked new |
| arch match (12.3, 12.10, 12.12, 12.15) | ok | keys, defaults, 30 s open, 20%, 10 s test, table rows |
| stale providers, map rules, scope | ok | no new provider; no text in logs; connection-limit change is named for the PR |
| T13 items | ok | plan.md:59-61 |
| commands | ok | Makefile targets, `check_compose.sh`, `check_no_litellm.sh`, both gate scripts, `worktree.py --slot` exist |

## Defect

A probe that succeeds through `DoneEvent` but does not close the breaker passes every listed test.
`_opened` stays set and past 30 s, so each later sequential turn gets a new probe and sends terra, which
is all `test_half_open_probe` asserts (plan.md:12). In production only one terra call at a time would
ever go out again. `test_malformed_probe_closes` covers the `MALFORMED_OUTPUT` branch only, not `done`.

## Notes, not blocking

- plan.md:92: `now + wait or None` raises TypeError when `wait` is None; write `now + wait if wait is not None else None`.

## Fix
`test_breaker.py::test_half_open_probe` cannot tell "closed" from "probe given back": after the successful probe it must assert closure, for example one turn with terra 500 makes TWO `/llm/answer` requests and the next turn still sends `/llm/answer` (or two concurrent turns both send `/llm/answer`).
