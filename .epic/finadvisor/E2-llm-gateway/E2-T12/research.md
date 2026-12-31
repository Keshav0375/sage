# E2-T12 research: circuit breaker, terra to luna to retrieval-only, slot, shed ladder

Paths are relative to `context/.runtime/sde/worktrees/E2-T12/` unless they start with `arch/` (`context/finadvisor/arch/`) or `.epic/`. Short names: `gateway.py`, `transport.py`, `budget.py`, `types.py` = `backend/src/llm_gateway/`; `pipeline.py` = `backend/src/chat_pipeline/`. Terra = `ANSWER_MODEL`, luna = `DEGRADE_MODEL` and `AUX_MODEL`. D1 = `degraded(answer_model_unavailable)`, D2 = `degraded(retrieval_only)`, DR = `done(retrieval_only)`. Parts: `research/gateway-tests.md`, `research/pipeline-config.md`. The researcher ran nothing; the checker confirmed the red-test list by a run on a scratch copy (`research-check.md`).

## Criteria

| # | Criterion (short) | Code today | Design | Test |
|---|---|---|---|---|
| 1 | 5 failures in 30 s: no request; one probe after 30 s; spread failures and 429s do not open it | no breaker; attempts loop `gateway.py:66-99` | 1, 2 | `test_breaker.py::test_opens_after_5_in_30s`, `::test_half_open_probe`, `::test_window`, `::test_429_does_not_open`, and the early-close case in Tests |
| 2 | terra 500, 500, luna 200; open breaker skips terra | ends in `ErrorEvent("UNAVAILABLE")`, `gateway.py:98` | 3 | `test_degrade.py::test_terra_to_luna`, `::test_open_breaker_skips_terra` |
| 3 | both fail: D1, D2, DR, no delta; a drop after the first delta: `error UPSTREAM_INTERRUPTED`, no luna | mid-stream rule exists `gateway.py:155-165` | 3 | `::test_retrieval_only`, `::test_no_degrade_mid_stream` |
| 4 | the 101st stream raises `Busy` after 2 s; a freed slot serves it; a cancel frees | no slot | 5 | `test_concurrency.py::test_queue_full_busy`, `::test_slot_freed`, `::test_cancel_releases` |
| 5 | `Busy` gives SSE `error BUSY`, `retryable: true` | `pipeline.py:360` maps unknown exceptions to `UNAVAILABLE`; `BUSY` is already in `_RETRYABLE` (`:83`) | 6 | `backend/tests/chat_pipeline/test_busy.py::test_error_busy` |
| 6 | terra short: luna only; luna short: no optional calls, degrade works; terra short and luna 429: no request | headers only parsed into `usage` (`openai_adapter.py:122-124`), nobody acts on them | 4 | `test_shed.py::test_terra_short_uses_luna`, `::test_luna_short_stops_optional`, `::test_both_refuse` (its luna 429 carries low token headers) |
| 7 | a level ends at the header time; with none, one test call after 10 s | nothing | 4 | `test_shed.py::test_recovery_from_header`, `::test_recovery_after_10s` |
| 8 | `top_up` False, terra 500, 500: D2, DR, no `/llm/degrade` | `_top_up` guards the retry only `gateway.py:93,101-109` | 3 | `test_degrade.py::test_fallback_needs_top_up` (two fakes, see Tests) |
| 9 | transport error twice on terra: D1 and a `/llm/degrade` call | error today `gateway.py:84-98` | 3 | `::test_transport_error_degrades` |
| 10 | real transport over HTTP to a stub Kong: degrade, and shed from headers | `test_llm_gateway_stub_kong.py` is the model to copy | all | `backend/tests/integration/test_degrade_stub_kong.py::test_degrade_and_shed_headers` |

Unit files without a folder are in `backend/tests/llm_gateway/`.

## Code today

- `gateway.py:55-99`: one loop; retry only for roles `answer` and `degrade` (`:64`), after `_top_up` (`:93`). `cancelling()` is checked only in the `RequestError` branch (`:85-87`), not after a status and not after `_top_up` returns.
- `gateway.py:78-81`: events are yielded inside the response context, and the function returns after the loop. `pipeline.py:700-701` raises `_TurnError` at the `error` event inside `aclosing`, so the generator is closed **at that `yield`** and no line after the loop runs.
- `gateway.py:101-109`: `_top_up` returns False on any error. `TenantBudget.top_up` also catches every `Exception` (`budget.py:195-197`), so a cancel that a failing database close replaces can come back as a plain False.
- `transport.py:343-380` `_send`: the one place every HTTP reply passes, answer, degrade, aux and embeddings alike. An oversize body gets a local 413 (`:364`). `stream` yields the open response (`:217-218`); `post_json` raises on non-2xx (`:246`).
- `transport.py:383-390` `_unbilled`: already reads `x-kong-response-latency` as "Kong answered without proxying".
- `transport.py:280`: the ledger model comes from `body["model"]`, so a luna call is metered as luna with no change.
- `transport.py:36-38`: the client has httpx's default limits: 100 connections, 5 s pool wait (httpx 0.28.1 `_config.py:246-247`).
- `pipeline.py:675-679`: the D20 `top_up` of the answer body, before the gateway is called. `:681` sets `turn.model` to terra. `:695-699`: any `DegradedEvent` clears the cache key, only D1 is sent on. `:710-715`: `retrieval_only` sets `turn.model = None` and shows the passages. `:686` already wraps the stream in `aclosing`.
- `types.py:112-114,137`: both reasons and `retrieval_only` are already in the frozen types; no type changes.
- Nobody calls an optional luna step yet, so `optional_aux_allowed()` has no caller in this ticket.

## Arch rules

- Breaker: "opens after 5 failures in 30 s for 30 s ... A 429 does not open it" (`arch/deep-dive/12-ai-system.md` 12.3).
- "retry once, then luna degrade" and mid-stream `error UPSTREAM_INTERRUPTED` (same file, 12.12).
- Shed table and recovery: `arch/deep-dive/12-1-token-limits-and-cost.md` 12.15. "Slots and the breaker stay per process, on purpose."
- "No paid call without a reservation"; a fallback needs a top-up, and "If the top-up is refused, that extra call is skipped" (`arch/deep-dive/09-observability.md` 9.5).
- Keys and defaults: 12.10. 100 slots are "a memory guard" (12.10, ADR-060).
- Settled, not researched again: D5 (no live number), D11 (the gateway sends the model, Kong does not pin it), D14 (executor checks the gates), D20 (top-up before the answer call); S-K1 passes the `x-ratelimit-*` row (`docs/spikes/S-K1.md:23,44`), so headers drive the ladder and the ticket's 429-only branch is not used.

## Library facts

Installed versions, read in the packages (`research/gateway-tests.md` 3 to 6).
- httpx 0.28.1: `PoolTimeout` is a `RequestError`; `Limits(max_connections=None)` means no limit (httpcore 1.0.9 `connection_pool.py:94-96`).
- `Response.aread()` that fails or is cancelled: httpcore frees the connection (`connection_pool.py:405-407`). Afterwards `.content` and `.json()` raise `httpx.ResponseNotRead`, a `StreamError`, not a `RequestError`.
- Python 3.12 `Semaphore.acquire` gives a permit back when the waiter is cancelled, also by `asyncio.timeout` (`asyncio/locks.py:389-391`).
- `FakeClock` drives `asyncio.timeout` and `asyncio.sleep` (it patches `loop.time`). It does not drive an injected clock.
- Kong 3.9.5, measured in E2-T13 (`.epic/finadvisor/E2-llm-gateway/E2-T13/research/probe/gaps/run.out:23,77`): Kong's own 429 has `x-kong-response-latency`, `retry-after` and the body message `API rate limit exceeded`; a proxied provider 429 has no `x-kong-response-latency`. Both carry Kong's `ratelimit-*` headers, so those cannot tell them apart. `KONG_HEADERS` is not set in `kong/`.

## Design

### 1. What counts for the breaker
Role `answer` only: its terra attempts and its luna fallback attempts. A direct `degrade`, `aux` or `offline` stream, `post_json` and embeddings never touch it (ticket ASSUMPTION).

| Outcome of one attempt | Breaker | Goes to the next tier |
|---|---|---|
| status 500 and above, Kong-made too | failure | yes, after the retry rule |
| `httpx.RequestError` before a token | failure | yes, after the retry rule |
| terminal event `error UPSTREAM_INTERRUPTED` (drop after a token, in-band error, no finish reason) | failure | no, `error` as today |
| terminal event `done` or `error MALFORMED_OUTPUT` | success (it answered) | no |
| 429, provider or Kong | nothing | yes, after the retry rule |
| other 3xx or 4xx, the local 413 | nothing | no, `error UNAVAILABLE` as today, on both tiers |
| cancelled, or closed by the caller, **before** a terminal event | nothing | no |

**The outcome is fixed when the terminal event is seen, before it is yielded.** The real caller stops exactly there: `pipeline.py:701` raises at `error`, and the generator then gets `GeneratorExit` at the `yield`. In the event loop: when the event is a `DoneEvent` or `ErrorEvent`, set `ok` first, then yield. A status or `RequestError` sets `ok` in its branch. After that nothing changes it: not a close by the caller, not a cancel, not an error while closing (`gateway.py:88-92`).

### 2. `breaker.py`
One object per model, held in the gateway instance (module state would leak between tests), with `clock: Callable[[], float] = time.monotonic` passed through `LLMGateway(..., clock=...)`.
- `start()` is called right before every HTTP attempt, the retry too. It returns `"call"`, `"probe"` or None (refused).
- `finish(kind, ok)` runs once per attempt in a `finally` around the response context, with the `ok` of Design 1: True, False, or its start value None ("says nothing"). A `finally` also runs on `GeneratorExit`, so an outcome fixed before the `yield` is always recorded.
- Closed: a failure appends the time to `deque(maxlen=BREAKER_FAILS)`; when it is full and `now - oldest <= BREAKER_WINDOW_S` the breaker opens. A success while closed changes nothing.
- Open for `OPEN_S = 30.0` (a constant: arch 12.10 has no key for it). Then the first `start()` gets the probe; every other call is refused until that probe finishes.
- Probe success, `MALFORMED_OUTPUT` included, closes it and clears the failures. Probe failure, a mid-stream drop included, opens it for another 30 s, and so also stops its retry.
- **A probe that is cancelled or closed before a terminal event, or ends in 429 or another 4xx,** gives the probe back and leaves the breaker open with its time passed, so the next call probes at once. There is no `await` between `start()` and the `try`, so no cancel can lose the probe.
- `finish("call", ...)` while open is ignored: a slow old stream can neither close nor extend it.

### 3. The tiers in `gateway.py`
`stream` checks the model as today. For role `answer` it takes the slot (5) and runs two tiers; other roles run one tier with no breaker, shed or slot, and still end in `error UNAVAILABLE`. A tier is an inner async generator that raises a private exception when its model gave no token and the next tier may answer. Every inner generator is iterated under `contextlib.aclosing`; without it an early close would free the response and the slot only at garbage collection, and four existing test ids go red (`research-check.md`).

1. **Terra.** Skipped when its shed level is on or its breaker is open. Else the E2-T6 loop, unchanged: one retry, `_retry_delay`, `top_up` before the retry. Do not ask for the retry's `top_up` when the breaker has just opened: that money could make the fallback's own top-up fail.
2. **Between the tiers**, in this order:
   a. luna is "refused" (4): D2, DR. No model request, no D1.
   b. `top_up` for luna: False gives D2, DR and no D1 (criterion 8 lists only these).
   c. D1, then luna: `request.model_copy(update={"role": "degrade", "model": degrade_model})` with its own `build_body`, the same retry rule and its own breaker.
3. **Luna fails or its breaker is open:** D2, DR.

So D1 means "a luna answer is being tried". Both breakers open gives D1, D2, DR, as steps 1 and 2 of the ticket say.

**The first top-up of D20.** The pipeline has already reserved the worst case of the terra body. If terra was never sent, that money is unused and pays the luna call. So the amount to add is `worst_case_usd(luna body)`, minus `worst_case_usd(terra body)` when no terra attempt was sent; call `top_up` only when the result is above 0. With the default prices it is negative, so a skipped terra needs no second top-up. The subtraction keeps the rule true if `DEGRADE_MODEL` is ever dearer. After a sent terra call the full luna amount is always added. Unused money comes back in `settle`.

**A cancelled turn starts no new call.** A helper raises `CancelledError` when `asyncio.current_task().cancelling()` is above 0 (the check of `gateway.py:85-87`). Call it before the retry's `top_up`, before the fallback's `top_up`, and at the top of the loop right before each send. The last one also covers a cancel swallowed inside `top_up`.

### 4. `shed.py` and the read in `transport.py`
State is in the gateway instance, keyed by model. The transport gets one optional hook, `on_response: Callable[[Role, str, httpx.Response], None] | None = None`, which `LLMGateway.__init__` sets to the ladder's `observe`. About 40 tests build a `KongTransport` alone and stay as they are. `stream` calls the hook before it yields; `post_json` calls it before `raise_for_status`. This covers answer, degrade and rerank.
- The three numbers come from `usage_event({}, response.headers)` (`openai_adapter.py:115`), so no second header parser is written and a reply without `usage` works too.
- For a streamed 429, `stream` first runs `await response.aread()` with `httpx.RequestError` suppressed, inside its existing `try`. The code is `error.code` in the JSON body (ASSUMPTION). An unreadable body means "code unknown"; catch `httpx.StreamError`, `ValueError` and `RecursionError`.
- **Kong's own 429 starts no level:** a reply with `x-kong-response-latency` is ignored as a whole. Share one helper with `_unbilled`. The header is better than the body text: it was measured, billing already relies on it, and it needs no body read. For the turn, a Kong 429 is still a 429: no breaker failure, and terra goes on to luna, whose route has its own limiter (`kong/kong.yml.tmpl:17,26`).

What a provider reply does. **The first row that matches wins:**

| Order | Reply | Level |
|---|---|---|
| 1 | 429 from role `degrade` or `aux`, code not `slow_down`, whatever its token headers say | "refused" for luna |
| 2 | 429 with code `slow_down`, any role | "low" |
| 3 | any status, also a terra 429, with `limit > 0` and `remaining / limit < 0.2` | "low" for that model |
| 4 | anything else, so also a terra 429 with another code and enough tokens | none |

Row 1 comes first because a real token-exhaustion 429 from luna also shows few remaining tokens. "low" would let the next degrade call go out, against criterion 6.

- Low terra is not called. Low luna: `optional_aux_allowed()` is False, rerank and degrade go on. Refused luna: also no degrade call. The rerank never asks the ladder.
- `optional_aux_allowed()` is a pure read: no level is on for `AUX_MODEL`.
- **End time:** on a 429 `retry-after`, else `x-ratelimit-reset-tokens`; on other replies the reset header. `retry-after` wins on a 429 because it speaks about that refusal, and the one retry already obeys it. Durations: sum of `<number><d|h|m|s|ms>` parts (`120ms`, `1s`, `6m0s`). A value that is negative, not finite or not readable counts as missing.
- **A level with an end time** ends when the clock reaches it, not earlier. A newer short reply replaces the level, but a later "low" reply does not weaken a "refused" level that is still on: a rerank sent before the 429 can land after it.
- **A level with no end time:** after `TEST_AFTER_S = 10.0` one terra or degrade call goes through as the test; the ladder stamps the time of that test, so others keep the level for 10 s more. The level ends when a 2xx reply that is not low arrives at least 10 s after its start. A rerank reply counts, because it proves luna accepts again. A 2xx reply that is low turns it into a new "low" level.
- **A cancelled or failed test call:** the level stays and the next test is due 10 s after the cancelled one. Nothing has to be released, so nothing can get stuck. The wait for headers is bounded by the 5 s read timeout, so two tests do not overlap.
- The shed check is done once, when a tier starts, not before its retry: "the E2-T6 retry rule applies first".

### 5. The slot
`asyncio.Semaphore(settings.llm_max_inflight)` in the gateway instance. Only role `answer` takes it, after the model check and before the first tier; `asyncio.timeout(llm_queue_wait_ms / 1000)` is around `acquire()` only, and `TimeoutError` becomes `Busy`. One `try/finally` around both tiers releases it once: after `done` or `error`, on an exception or cancel, and on `aclose()`. A client disconnect does not cancel the turn (12.2), so its slot is freed when the turn ends.

`Busy(FinAdvisorError)` with `code = "BUSY"` goes into `backend/src/errors.py`. It is raised by the first `anext`, before any HTTP, so nothing is filed as billed.

**Connection pool.** 100 answer streams would use all 100 connections of the shared client. Rerank and embeddings would then wait, and a `PoolTimeout` on terra would count as a provider failure and open the breaker. `build_http_client` gets `limits=httpx.Limits(max_connections=None, max_keepalive_connections=20)`; the slot is the guard. The ticket does not name this, but criterion 4 is not true in production without it.

### 6. Pipeline
- `pipeline.py:360`: `isinstance(exc, (_TurnError, Busy))`. Then `turn.fail` closes `answering` as failed and sends `error {code: BUSY, retryable: true}`; status `failed`, no cache write, one `settle`. `api/chat.py` needs no change. The saved model stays terra on a `failed` row, as for `UNAVAILABLE` today; history reads only `complete` rows (`store.py:62`).
- `pipeline.py:698`: on D1 also set `turn.model = settings.degrade_model`. The luna answer is then saved under luna, and the ledger says luna from the body. It is not cached: `:696` clears the key, and the key names terra (`:480`), so a stored luna answer would later be served as terra's.
- D2 and DR from the gateway need no change. After D1 the client sees: `answering start`, D1, `answering skipped`, `verifying skipped`, D2, passages, `done(retrieval_only)`; `:713` resets the model to None.

## Files to change

| File | Change |
|---|---|
| `backend/src/llm_gateway/breaker.py`, `shed.py` | new |
| `backend/src/llm_gateway/gateway.py` | tiers, slot, `clock`, `optional_aux_allowed()`, cancel helper, one log line per degrade (reason only) |
| `backend/src/llm_gateway/transport.py` | hook, `aread` on a streamed 429, shared Kong helper, client limits |
| `backend/src/errors.py` | `Busy` |
| `backend/src/chat_pipeline/pipeline.py` | the two edits of 6 |
| `backend/src/config.py` | 4 keys, `gt=0`; `EMBED_DIM` gets `le=1024` |
| `.env.example`, `docker-compose.yml` (`x-backend-env`) | the 4 keys (bare names in compose) |
| `docs/repo-layout.md:21` | name the two new modules |
| `backend/tests/test_service_gate.py:39` | `"integration/test_degrade_stub_kong.py": 1` |

No change: `main.py` (the constructor calls stay valid), `budget.py`, `meter.py`, `types.py`, `sse_schema.py`, `.env.integration`, `TEST_ENV`, migrations, `kong/`. `breaker.py` and `shed.py` must not hold the text `kong_llm_base_url`, not even in a comment (`backend/tests/test_import_boundary.py:17`), and must not import `src.chat_pipeline` or `src.retrieval`.

## Tests

New: the files in Criteria. These cases are part of the proof:
- **`test_breaker.py`, read the stream as the pipeline does:** iterate under `contextlib.aclosing` and stop at the `error` event. (a) 5 mid-stream drops read this way open the breaker, so the 6th call sends no terra request. (b) A probe that drops mid-stream reopens it: no terra request until 30 s later. (c) A probe that ends in `MALFORMED_OUTPUT` closes it. `collect` reads to the end and would stay green with the outcome lost, so it does not prove this.
- `test_breaker.py`: a cancelled probe lets the next call probe; two calls at once after 30 s send one probe.
- `test_shed.py::test_both_refuse`: the luna 429 has no `slow_down` code and has `x-ratelimit-remaining-tokens` under 20% of the limit, so a wrong order of the table rows goes red.
- `test_shed.py`: Kong's own 429 (`x-kong-response-latency` set) starts no level.
- `test_degrade.py::test_fallback_needs_top_up`: two fakes. One allows the first `top_up` and refuses the second: terra gets 500, 500 as the criterion says, and this proves the fallback's own guard. One always refuses: terra gets one call only, because its retry is refused too. Both end in D2, DR.
- `test_degrade.py`: a cancel swallowed inside `top_up` starts no call; a skipped terra needs no top-up; terra 400 gives `error` and no luna call.
- `test_retry.py`: the client has no connection limit (beside `test_client_has_no_transport_retries`).
- `test_cache_rules.py`, case `answer_model_unavailable`: the saved model is luna.

Helpers: `gateway_over` (`support.py:271`) gets an optional `clock`. `send_stream` (`support.py:315`) writes fixed headers; the integration test needs `x-ratelimit-*`, so give it an optional headers argument. `test_error_busy` posts through `build_app` of `backend/tests/unit/test_chat_route.py:35` with a `FakeGateway` whose `stream` raises `Busy`. The integration test needs no service; run its first turn through `pipeline` with `build_deps(gateway=<real>)` and check the saved model too.

Existing tests that go red (10 ids, all unit; confirmed by the checker's run with a simple fallback patched in; no integration test by reading):

| Test | New expectation |
|---|---|
| `test_retry.py:106,109-112,122,123` (`500_500`, `429_negative`, `429_after_5`, `429_no_header`, `429_not_a_number`, `read_error_twice`, `500_then_read_error`) | one more call; `[D1, *OK]` |
| `test_retry_top_up.py:47`, parts `refused` and `broken` | 1 request, 2 top-up calls, `[D2, DR]` |
| `test_transport_ledger.py:196-199` | `[D1, D2, DR]`, still 1 ledger row |
| `test_cassettes.py:68` `openai_answer_500_twice` | add one `/llm/degrade` 500 entry to the cassette; row becomes 4 served, `[D1, D2, DR]`, no ledger row |

**The three E2-T13 items:**
- `AT TIME ZONE 'UTC'` in 0007: `test_llm_ledger.py:90` stays green without it because the test database runs in UTC. After `new_database()` add `ALTER DATABASE "<name>" SET timezone = 'America/New_York'` through `_execute` (AUTOCOMMIT, already imported). The inserted instant is 1 December 01:30 UTC and 30 November in New York, so removing the cast then gives November. The migration does not change, nor does the test count. The editor proves it red once.
- `EMBED_DIM` at most 1024: `config.py:192`, because the column is `halfvec(1024)` (`0002_v3_schema.py:113`). Reject test for 1025 in `backend/tests/test_settings.py`. No test or doc uses a larger value.
- An https `COGNITO_JWKS_URL` is accepted: a 4-line test beside the refuse cases, `backend/tests/unit/test_cognito_jwt.py:363`.

`test_settings.py` also gets the four defaults, their `.env.example` values and the zero cases, like `test_edge_settings` (`:212`).

## Same-file risk

E2-T12 is the last ticket and runs alone (`execution.md:21`). Shared files touched: `config.py`, `.env.example`, `docker-compose.yml`, `test_settings.py`, `test_service_gate.py`. The migration head stays `0010`.

## Decisions

1. **Luna 429 with `slow_down` is "low", any other luna 429 is "refused".** The ticket's table puts `slow_down` in the row where degrade goes on, while its text says "any real 429 from luna" is "refused". Under the other reading the words "or `slow_down`" in the table would mean nothing.
2. **D2 without D1** when luna is not even tried because it is refused or the top-up fails: criterion 8 and table row 3 ("step 2 above") say so.
3. **`error`, not passages, for a non-429 4xx from luna.** The ticket's rule has no exception, and a 4xx is our own bad request.
4. **An in-band error or a missing finish reason before the first token** stays `UPSTREAM_INTERRUPTED` with no retry, as E2-T6 built it. The ticket degrades only on 429, 5xx and transport errors. It does count as a breaker failure.
5. **`OPEN_S`, `TEST_AFTER_S` and the 20% are constants**, like `RETRY_BACKOFF_S`: ticket and arch fix them and name no key.
6. **The connection limit is lifted** (Design 5). It goes beyond the ticket text; name it in the PR.
7. **A tenant near its limit** gets passages when the D20 top-up at terra's price is refused, even if terra would be skipped and luna would fit. The pipeline cannot know the tier in advance; the rule errs on the safe side.
8. **No early end for a level with an end time**, also when a healthy reply arrives: the ticket says the level ends at that time.

Follow-up for the ticket that adds the online judge to the worker: a worker makes no rerank, so a luna level with no end time would never be tested there. `optional_aux_allowed()` then needs a test call of its own.

## Unverified

- `error.code == "slow_down"`, the `x-ratelimit-*` names and the duration format are ASSUMPTIONS; only stubs prove them. Demo values: 499000 of 500000 tokens, `6m0s` (`support.py:128-132`). Live check: E9-T1.
- Kong's headers come from the E2-T13 probe on 3.9.5, not from a new run.
- That no integration test goes red is read from the code, not run. The test database is expected to run in UTC (no `TZ` or `PGTZ` found in compose or CI), not queried.
- A provider that sends a 429 body very slowly can hold a turn for up to 5 s per read. Accepted.
