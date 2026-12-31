verdict: FAIL 429-body-read-unbounded
sha: 3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/llm_gateway/transport.py:226 | The new `await response.aread()` on a streamed 429 has no size limit and no total time limit. Before this diff the body was not read. Breaks 8.1 LLM10 (per-stage timeouts, body limits). No test covers it. | The upstream (OpenAI through Kong, not a tenant) sends a 429 whose body drips 1 byte every 4 s: the 5 s read timeout never fires. The call hangs until the caller cancels (60 s turn deadline in chat), with no degrade, no breaker count and no shed level, so each later turn repeats it and holds a slot. A 500 MB body took peak RSS from 93 to 1701 MB. A 306 KB gzip body (300 MB decoded) took it to 1115 MB. 100 slots multiply this. | Read at most about 64 KiB under a short total `asyncio.timeout` (about 1 s) through `aiter_bytes`; over the limit or time means "code unknown". Send `accept-encoding: identity`, or keep the cap on decoded chunks. Add a drip test and a large-body test. |
| fix | backend/src/llm_gateway/shed.py:77-80 (also 98-110) | `retry-after` and `x-ratelimit-reset-tokens` have no upper bound. | One upstream reply with `retry-after: 1e308` (429) or `x-ratelimit-reset-tokens: 99999999999d` (low tokens) locks that model until the process restarts, for all tenants. A terra lock cannot lift, because terra is no longer called. A luna refusal lock also survives: later healthy or low rerank replies do not replace it (early return at 69-75; reproduced). Both locked means passages only. | Cap the wait, for example `min(wait, 3600)` (mark it ASSUMPTION), and test it. |
| note | backend/src/llm_gateway/gateway.py:105-114, breaker.py | Slot, breaker and shed level are shared by all tenants of a process. This is wanted by the ticket and arch. | One tenant at its 120/min limit with very long streams could in theory fill the 100 slots, and others get `BUSY`. Not reproduced; no crafted-input path to a 5xx was found. | None now. E2-T14 limits are the per-tenant control. |

## 429 body reproduction (local stub, real `KongTransport` + `build_http_client` + `LLMGateway`)

| body | time | peak RSS | raised | result | bound |
|---|---|---|---|---|---|
| stalled (headers, no body) | 5.0 s | 104 MB | no | degrades to luna | 5 s per attempt (httpx default read timeout) |
| stalled with `retry-after: 0` | 10.0 s | 104 MB | no | retry, then luna | 2 x 5 s per model, about 20 s if luna does the same (computed, not run) |
| slow drip, 1 byte per 4 s | 60 s (my outer limit) | 104 MB | only my `TimeoutError` | no degrade | none in the gateway; only the 60 s turn deadline |
| very large, 500 MB | 1.1 s | 1701 MB | no | degrades | none for size |
| gzip bomb, 306 KB to 300 MB | 0.5 s | 1115 MB | no | degrades | none for size |
| bad gzip | 0.0 s | 104 MB | no (`DecodingError` suppressed) | degrades | ok |
| not JSON | 0.0 s | 104 MB | no | degrades | ok |
| JSON nested 200,000 deep | 0.0 s | 105 MB | no (`RecursionError` caught) | degrades | ok |
| cut connection | 0.0 s | 104 MB | no | degrades | ok |

## Odd header values (`ShedLadder.observe` probed directly)

- Nothing raised out of `observe()`.
- `retry-after` of `-1`, `nan`, `inf`, `-inf`, `1e309`, 5000 digits, an HTTP date or empty: ignored. The level then has no end time: one test call every 10 s, and a healthy reply clears it. Not locked for good.
- `retry-after: 1e308` and `1000000000`: accepted as is (finding 2). `0` starts no level. `1_000` and ` 5 ` are accepted by `float()`.
- Reset of `-1s`, `nan`, `infs`, or 401, 5001 or 60000 digits: ignored (test mode), under 0.01 s each, so no regex backtracking problem. `99999999999d`: accepted (finding 2).
- Limit or remaining as `nan`, `inf`, `1e9`, 5000 digits, or limit 0 or negative: ignored. A negative remaining counts as low (harmless).
- `_retry_delay` (the retry sleep) stays capped at 1.5 s.

## Log lines, events and exceptions added or changed

| item | content | key, question, passage or answer possible |
|---|---|---|
| `llm_degraded` (gateway.py, two sites) | constant reason | no |
| `llm_call_failed` | role, status int or exception class name | no |
| `budget_top_up_failed` (moved) | exception class name | no |
| `turn_failed` (pipeline.py, now also `BUSY`) | class name and code | no |
| `DegradedEvent`, SSE `degraded` | constant reason | no |
| `DoneEvent(retrieval_only)` | constant | no |
| SSE `error` `BUSY` | code and retryable | no |
| `Busy` | no message, raised `from None` | no |
| `_TierError(sent)` | a bool; raised outside `except`, so no `__context__`; never leaves the gateway | no |
| `CancelledError` from `_raise_if_cancelled` | `from None` | no |
| suppressed `httpx.RequestError` in `aread` | discarded, never logged | no |
| exceptions in `_error_code` | caught, discarded | no |

No new span, metric or `str(exc)` in the diff.

## Checked and fine
- Secrets -> `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 2 commits, no leaks. New `.env.example`, compose keys and the cassette entry hold no secret.
- Secret in output -> table above.
- Identity spoofing -> no new request field; role and model come from Settings, and `stream` still checks the model against the role.
- Authorization -> not applicable: no new route.
- Text leak -> table above.
- Injection -> no new SQL, shell, path or URL from outside input. The provider error code is only compared with `slow_down`.
- Outbound requests -> same Kong base URL; `/degrade` comes from a fixed role. `trust_env=False` kept. The lifted connection limit is decided (E2-T12 research).
- Unbounded paid calls -> at most 2 terra + 2 luna per turn. Retry and fallback need `top_up`, and a refusal or a `top_up` error makes no call. An unsent terra pays luna only from its own reservation (gateway.py:134).
- Kong's own 429 -> starts no level (`x-kong-response-latency`, transport.py).
- Slot -> released in `finally`; the queue wait is bounded by `LLM_QUEUE_WAIT_MS`.
- Breaker probe -> `finish` runs in `finally`; a cancel gives `ok=None`, so the probe is not lost.
- Exposure and CI trust -> no port, path or workflow change.
- Tests -> `pytest tests/llm_gateway tests/chat_pipeline/test_busy.py`: 272 passed.
- State at end -> `git status --porcelain` empty, HEAD 3155e8a unchanged. No paid or live call.

## Not checked
- pip-audit -> not run: pip-audit (not installed). Lock file and pyproject are unchanged.
- trivy -> not run: trivy (not installed). No Dockerfile change.
- npm audit -> not applicable: no frontend.
- Integration test and compose check -> not run; the probes used a local stub.
- Real Kong and OpenAI header and 429 behaviour -> UNVERIFIED, no key.
- The stalled-body case on both models in one turn -> computed from the single-model runs.
- Non-streamed body limits in `post_json` -> existed before this diff.
