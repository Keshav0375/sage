verdict: PASS
sha: 47cabb823839bbb10336c06d9a874ccfeaadd6af

Range reviewed: 3155e8a..47cabb8 (attempt 2). F2 closed, N1 closed for plain and single-gzip bodies (nested gzip is left, note), N2 closed. No blocker, no fix.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (N1 rest) | backend/src/llm_gateway/transport.py:405-407 | The 64 KB cap is checked after httpx has decoded a whole network chunk. It limits what is kept, not what one decode step allocates or how long it takes. | OpenAI or Kong (not a user) sends 1.8 KB of `Content-Encoding: gzip, gzip`: RSS 79 -> 2460 MB, event loop stalled 0.86 s (the 1 s limit cannot interrupt a synchronous decode). Single gzip of 500 MB (510 KB on the wire): RSS 79 -> 280 MB. Plain 500 MB: 88 MB. 8.1 LLM10. | Optional: leave the body unread when `content-encoding` is set and is not one `gzip`, or send `accept-encoding: identity` and read `aiter_raw`. The 200 stream path decodes the same way (unchanged). |
| note (C1) | backend/src/llm_gateway/transport.py:403-409 (cleanup is in httpcore 1.0.9 http11.py:238-250) | A native `task.cancel()` that lands in the one loop tick after the 1 s limit, while httpcore closes the cut-off read, interrupts that close (its anyio shield does not stop a native cancel). | Forced in a probe (`call_soon` after the limit's callback, tick 0 of 0-7): the turn ends as CancelledError, slot 1, probe free, no new call, but that one connection stays ACTIVE in the pool and open on the server until the client closes. Later calls work (3/3, on another connection); `max_connections=None`, so nothing starves. Ticks 1-7 and a cancel in the same tick as the limit leave no connection. The window is one tick and is a property of httpx/httpcore cleanup in general. | None. |

## F2, N1, N2
| finding | state | evidence |
|---|---|---|
| F2 | closed | Real socket, real `KongTransport` and `build_http_client`. Time until `/llm/degrade` arrives: drip 1.03 s, stall after headers 1.01, stall half 1.01, endless chunk drip 1.01, endless empty gzip 1.01, cut (length and bad chunk) 0.00, bad gzip (also stalled) 0.00, >64 KB (whole, stalled, endless flood) 0.00. None raised out of `stream`; each ended `done/stop`; no ladder level for an unread body. 65536 bytes is read (level set), 65537 is not. With `retry-after: 1.5` the retry reads once more: 3.52 s to degrade (two 1 s reads + 1.5 s); the same on luna gives about 7 s worst case (computed), far under the 60 s turn deadline. |
| N1 | closed for plain and single gzip; rest in the note above | Each case in its own process, server in another. Plain 500 MB: peak 88 MB (before: 1.7 GB). Gzip 500 MB decoded: 280 MB, 0.06 s (before: 1.1 GB for 300 MB). Bound left: what one decode of one network read makes, about 200 MB for one gzip layer; not bounded for stacked encodings. brotli and zstd are not installed. |
| N2 | closed | `retry-after` 1e308, 999999999999, 3601 and `reset-tokens` 99999999999d, 999999h, 5000x`1h` (429 and low 200): `until=3600`, gone at 3600. inf, -inf, nan, negative, 1e400, `1e308s`, 400 or 5000 digits, empty, text: no end time, so a test call at 10 s and one healthy reply ends it. `0s`: no level. Extreme limit/remaining headers: no level, nothing raised. |

## Cancel (LLM_MAX_INFLIGHT=1, breaker half open so the call is the probe; answer and luna)
| how | ends as | calls after cancel | slot, probing, next `start()` | connection |
|---|---|---|---|---|
| (a) `task.cancel()` in drip, stall half, stall after headers | CancelledError, 0.2 s | none | 1, False, probe | closed |
| (b) outer `asyncio.timeout` | TimeoutError | none | 1, False, probe | closed |
| (c) cancel inside the limit's callback, before and after it | CancelledError | none | 1, False, probe | closed |
| (c) outer deadline inside the limit's callback, before and after | TimeoutError | none | 1, False, probe | closed |
| (c) cancel one `call_soon` after the limit | CancelledError | none | 1, False, probe | one left ACTIVE (note C1) |
| (d) `aclose()` while `__anext__` is in the read | RuntimeError "already running" (Python rule; cancel is the way); at the next event `aclose()` makes no further call | none | 1, False, probe | closed |

Answer probe: in the read slot 0 and probing True; after the cancel the next turn called `/llm/answer`, ended `done`, breaker closed, slot 1. Luna probe (terra 500 twice, then luna 429 drip): calls stay `answer, answer, degrade`, top_ups 2, luna `start()` gives `probe`; the next turn was served by terra, so the luna probe was not sent again.

## Checked and fine
- Connection after an early stop -> same client, 429 then 200 with a per-request body: 1820 serial pairs (big, big stalled, cap+1, cap exact, bad gzip, cut, flood, stall half, drip, stall headers) and 800 pairs at 20 in parallel; every reply was its own, 0 errors, 0 ACTIVE connections after, only idle keep-alive ones. `cap_exact` reused one connection; every cut-off case opened a new one. The read limit was set to 0.03 s for this run.
- No text in logs or errors -> the diff adds no log call and raises nothing; canaries in key, question and 429 body: 0 hits in the output of the F2 and cancel runs.
- Secrets -> `gitleaks git --log-opts=3155e8a..47cabb8 --config .gitleaks.toml --redact`: 1 commit, no leaks. New test values are fixtures.
- Shed guard change (shed.py:72-81) -> a non-429 cannot shorten or weaken a 429's level; a level now lasts at most 3600 s. No request input reaches it.
- Tests -> `tests/llm_gateway` in the scratch copy: 283 passed.
- Worktree -> HEAD 47cabb8, `git status --porcelain` empty.
- Carried over from 3155e8a (gateway.py and breaker.py unchanged): slot release in `finally`, lost-permit trials at acquire, no paid call without a reservation, no retry after the first token, no new call after a swallowed cancel.

## Not checked
- Real OpenAI and Kong bodies and headers -> no live or paid call (UNVERIFIED, stub only).
- Mutation runs of the new tests -> the code reviewer's part.
- pip-audit, npm audit, trivy -> not run; lock files and Dockerfiles did not change.
- `make test-integration` -> not run.
- Probes are left in /private/tmp/claude-501/s/498598513722/scratchpad/e2t12-security/probes.
