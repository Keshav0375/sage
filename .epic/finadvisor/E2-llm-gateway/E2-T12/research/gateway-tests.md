# E2-T12 What breaks on the gateway side, and five library/Kong facts

Paths are relative to `context/.runtime/sde/worktrees/E2-T12/`. `VENV` = `~/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/lib/python3.12/site-packages`.
`PY` = `~/.local/share/uv/python/cpython-3.12.16-macos-aarch64-none/lib/python3.12`. Nothing was run; red/green is read from the code and the chosen design.

## Answer
10 unit test ids go red: 7 `test_retry_rules` ids, `test_retry_needs_top_up`, `test_interrupted_stream_upper_bound` and the `openai_answer_500_twice` cassette id. No integration test goes red. The five facts are in 2-6.

## 1. Red tests
`D1` = degraded(answer_model_unavailable), `D2` = degraded(retrieval_only), `DONE_R` = done(retrieval_only), `OK` = `[*A, *B, USAGE_EVENT, done("stop")]`.
In `test_retry_rules` a call past the listed replies gets a good answer (`backend/tests/llm_gateway/test_retry.py:146-147`), so the luna call succeeds. Files below are in `backend/tests/llm_gateway/`.

| Test (file:line) | id | expects now: calls, events | after: calls, events |
|---|---|---|---|
| test_retry.py:106 | `500_500` | 2, [error UNAVAILABLE] | 3, [D1, *OK] |
| test_retry.py:109 | `429_negative` | 1, [error] | 2, [D1, *OK] |
| test_retry.py:110 | `429_after_5` | 1, [error] | 2, [D1, *OK] |
| test_retry.py:111 | `429_no_header` | 1, [error] | 2, [D1, *OK] |
| test_retry.py:112 | `429_not_a_number` | 1, [error] | 2, [D1, *OK] |
| test_retry.py:122 | `read_error_twice` | 2, [error] | 3, [D1, *OK] |
| test_retry.py:123 | `500_then_read_error` | 2, [error] | 3, [D1, *OK] |
| test_retry_top_up.py:47, `refused` part (:48-52) | - | 1 sent, 1 top_up, [error] | 1 sent, **2** top_ups, [D2, DONE_R] |
| same test, `broken` part (:63-66) | - | 1 sent, [error] | 1 sent, 2 top_ups, [D2, DONE_R] (if the fallback uses `_top_up`, which catches) |
| test_transport_ledger.py:197 `test_interrupted_stream_upper_bound` | - | 2 HTTP, [error]; 1 ledger row | 4 HTTP, [D1, D2, DONE_R]; still 1 row |
| test_cassettes.py:68 `test_all_replay_offline` | `openai_answer_500_twice` | 2 served, [error], 0 rows | `NoMatchingRecordingError` (see 2) |

- Ledger rows: the retry ids assert none. A non-2xx writes none (`backend/src/llm_gateway/transport.py:221` `if response.is_success:`); a successful luna call adds one `gpt-6-luna` row.
- top_up: the retry ids use `AlwaysAllowBudget`, which records nothing.

Stay green, and why:
- test_retry.py `400`, `400_close_fails`, `404`, `kong_413`, `307`, `aux_*`, `offline_500`: other 4xx/3xx and non-answer roles are unchanged. `503_then_200` is role `degrade`.
- `test_early_413_from_real_server_is_not_retried` (:243), `test_over_cap_body_is_not_sent` (:266): 413. `test_real_dropped_connection_retries_once` (:280): second call works. `test_cancel_survives_a_failing_close` (:185): 1 call.
- `test_retry_needs_top_up` `allowed` and `aux` parts (:54-72).
- test_transport_ledger.py `test_retry_gives_one_row_per_2xx` (:283): retry succeeds. `test_no_row_for_error_status[stream_400]` (:540): 400.
- test_parser.py `transport_error`, `error_after_finish` (:310, :326): content arrives before the drop, so no retry and no fallback.
- `chat_pipeline/test_budget_calls.py`: the Kong handlers answer 200; the refused-top_up case is stopped by the pipeline before the gateway (`backend/src/chat_pipeline/pipeline.py:676`). Other chat_pipeline tests use `FakeGateway` or 200 cassettes. `unit/test_edge.py:58`, `test_trace_headers.py:73`, `test_payload.py`: 200 replies.
- Integration: `test_llm_gateway_stub_kong.py` (one 200); `test_chat.py` (`Model` = 200; `gateway_boom` :627 raises `RuntimeError`, not `httpx.RequestError`); `test_budget.py` app `Kong` (:807) answers 200, its 429/500 cases use the transport only; `test_ledger_export.py` transport only; `test_conversations.py` posts chat only with a `model`; `test_rate_limit.py` uses `Model()`; `test_leak_matrix.py` grep `Response\(|LLMGateway|gateway|FakeGateway|UNAVAILABLE|/answer|"answer"` = no match.
- Shared fakes: `HEADERS` has 499000 of 500000 tokens (`support.py:128-132`), far above 20%. Cassettes and `status()` replies have no rate-limit headers, so the shed reader must accept missing headers.
- Breaker: `gateway_over` builds a new gateway per case (`support.py:271-279`); the worst single gateway sees 2 failures per model. This holds only if breaker and shed state live on the gateway/transport instance. Module-level state would carry failures across cases and redden many.

## 2. Cassette `openai_answer_500_twice`
- Format: `{"note", "version": 1, "interactions": [{"request": {method, url}, "response": {status, headers: [[k,v]], body, body_encoding}}]}`; two POSTs to `http://localhost:8000/llm/answer`, both 500 (file lines 5-38).
- Matching is method + URL; `backend/tests/helpers/http_replay.py:270`: `# The recorded sequence in order; the last recording answers any repeat.`
- A request to `/llm/degrade` has no recording: `http_replay.py:275` `raise NoMatchingRecordingError(`. It subclasses `ReplayError(Exception)` (:51, :63), and respx re-raises the original (`VENV/respx/router.py:269` `raise error.origin from error`). It is not an `httpx.RequestError`, so it escapes `stream()`; `session.close()` (:319-320) raises it again.
- Smallest change: add ONE interaction, POST `.../llm/degrade` status 500 (it answers both luna tries). The CASES row becomes `("answer", [D1, D2, DONE_R], 4, None)`. This keeps "no ledger row on all-500" and proves the whole ladder.
- Pins: `test_cassettes.py:58-77` (CASES), `:84-85` (set of `openai_*.json` names; matters only if a file is added or renamed), docstring `:1` "seven"; `docs/testing.md:47-57` (list, names only). `tests/compose/check_compose.sh` matches `openai_` only in an unrelated function.

## 3. httpx
- `backend/poetry.lock:1266-1267` httpx 0.28.1; `:1191-1192` httpcore 1.0.9; both venvs have the same `dist-info`.
- `VENV/httpx/_config.py:246-247`: `DEFAULT_TIMEOUT_CONFIG = Timeout(timeout=5.0)` / `DEFAULT_LIMITS = Limits(max_connections=100, max_keepalive_connections=20)`.
- `PoolTimeout` is a `RequestError`: `httpx/_exceptions.py:107,123,132,158` RequestError > TransportError > TimeoutException > PoolTimeout.
- `VENV/httpcore/_async/connection_pool.py:94-96`: `sys.maxsize if max_connections is None else max_connections`.
- Effect: `transport.py:36-38` sets no limits, so answer, aux and embeddings share 100 connections with a 5 s pool wait. A semaphore of 100 on answer alone can still reach `PoolTimeout`, which the design counts as a transport error (breaker and fallback). If limits are added, pass them to `AsyncClient` so `test_retry.py:217-220` (`_retries == 0`) holds.

## 4. `aread()` that raises or is cancelled
Yes, the connection is released, by httpcore and not by httpx.
- `VENV/httpx/_models.py:979` `aread` -> `aiter_bytes` -> `aiter_raw`; `:1063` `await self.aclose()` runs only after a normal end.
- `VENV/httpcore/_async/connection_pool.py:405-407`: `except BaseException as exc:` / `await self.aclose()` / `raise exc from None`. `http11.py:336-341` does the same under `AsyncShieldCancellation`.
- `CancelledError` is a `BaseException`. `response.is_closed` stays False, and a failure outside the stream iteration (content decode) is not covered, so keep the `aclose()` in `KongTransport.stream` (`transport.py:224`).

## 5. Semaphore permit and FakeClock
No permit is lost. `PY/asyncio/locks.py:389-391`:
`except exceptions.CancelledError:` / `if not fut.cancelled():` / `self._value += 1` (then `_wake_up_next()`).
- `asyncio.timeout` cancels the task (`timeouts.py:123` `self._task.cancel()`), so the same path runs, then `TimeoutError`.
- Once `acquire` returns there is no await before the caller's next statement; put `try/finally: release()` right after it.
- `FakeClock` does drive `asyncio.timeout`: `backend/tests/helpers/fake_clock.py:16` `monkeypatch.setattr(loop, "time", lambda: self.now)`; `timeouts.py:146` `Timeout(loop.time() + delay ...)`; `base_events.py:1967` `end_time = self.time() + self._clock_resolution`. Already used at `chat_pipeline/test_budget_calls.py:108-118`. Create the clock before entering the timeout.

## 6. Kong's own 429
Measured in E2-T13 (`.epic/finadvisor/E2-llm-gateway/E2-T13/research/probe/gaps/run.out`, Kong 3.9.5):
- Kong's own 429 (:77): `retry-after: 28`, `ratelimit-limit: 30`, `ratelimit-remaining: 0`, `ratelimit-reset: 28`, `x-ratelimit-limit-minute: 30`, `x-ratelimit-remaining-minute: 0`, `x-kong-response-latency: 0`, `server: kong/3.9.5`, `x-kong-request-id`, `date`, `connection`, `content-length: 92`, `content-type: application/json; charset=utf-8`; no `via`.
- Body: `{\n  "message":"API rate limit exceeded",\n  "request_id":"<32 hex>"\n}`.
- Proxied provider 429 (:23): `x-kong-upstream-latency`, `x-kong-proxy-latency`, `via: 1.1 kong/3.9.5`, no `x-kong-response-latency`. It also carries Kong's `ratelimit-*` headers, so those do not tell the two apart.
- `KONG_HEADERS`: not set. Grep `KONG_HEADERS` over the worktree = no match. `kong/kong.yml.tmpl:17,26` use `rate-limiting` with `minute`, `policy`, `limit_by` only.

## For the plan
- Change: `test_retry.py` CASES (7 ids; `DegradedEvent` dumps as `{"type": "degraded", "reason": ...}`), `test_retry_top_up.py`, `test_transport_ledger.py:197`, the cassette, `test_cassettes.py:68`.
- `support.py` `AlwaysAllowBudget` and `gateway_over` need no change.
- Kong's 429 (`retry-after` 28 > 1.5 s) is never retried: it goes straight to luna, whose route has its own `rate-limiting` plugin entry. It has no `x-ratelimit-*-tokens` headers; decide whether it should set terra's shed level or count on the breaker (`x-kong-response-latency` identifies it).
- Outside the gateway, for whoever owns the pipeline: `pipeline.py:681` sets `turn.model = settings.answer_model`, so a luna answer is stored as terra. `pipeline.py:695-699,710-715` already handles both degraded events and `done(retrieval_only)`.

## Decisions
- Cassette: one extra 500 interaction for `/llm/degrade` rather than a new cassette.

## Unverified
- No test was run.
- The Kong facts come from the E2-T13 probe config, not a fresh run of this worktree's image and template.
- CI's Python patch version may differ from 3.12.16.
- Hand-made cassettes; no real OpenAI reply.
