# E2-T12 plan

Paths are relative to `context/.runtime/sde/worktrees/E2-T12/`. Design and reasons: `research.md` (Design 1-6); this plan fixes names and order.
Terra = `ANSWER_MODEL` (`/llm/answer`). Luna = `DEGRADE_MODEL` and `AUX_MODEL` (`/llm/degrade`, `/llm/aux`).
D1 = `{"type":"degraded","reason":"answer_model_unavailable"}`, D2 = `{"type":"degraded","reason":"retrieval_only"}`, DR = `done("retrieval_only")`.

## Criteria
Unit tests unless marked. `LG/` = `backend/tests/llm_gateway/`. New files: `LG/test_breaker.py`, `test_degrade.py`, `test_concurrency.py`, `test_shed.py`, `backend/tests/chat_pipeline/test_busy.py`, `backend/tests/integration/test_degrade_stub_kong.py`.

1. Breaker ->
   - `LG/test_breaker.py::test_opens_after_5_in_30s`: terra always 500, luna 200. `/llm/answer` requests per turn are 2, 2, 1, 0. Turn 3 makes one `top_up` only (the fallback's, none for a retry).
   - `::test_half_open_probe`: no terra request at 29.9 s; at 30 s one probe; its success closes: then one turn with terra 500 makes TWO `/llm/answer` requests and the turn after it still sends `/llm/answer` (a probe only given back sends one, then none).
   - `::test_window`: failing turns at t=0, 20 and 31; the next turn still sends `/llm/answer`.
   - `::test_429_does_not_open`: ten terra 429 without `retry-after`, the 11th turn still sends terra.
   - Extra, all read under `contextlib.aclosing` and stopped at the `error` event, as the pipeline reads:
     - `::test_drop_counts_when_caller_stops_at_error`: 5 mid-stream drops, the 6th turn sends no terra request.
     - `::test_dropped_probe_reopens`: no terra request until 30 s later.
     - `::test_malformed_probe_closes` (checker note 1): the probe ends `MALFORMED_OUTPUT`. Then one turn with terra 500: it makes TWO `/llm/answer` requests, and the turn after it still sends `/llm/answer` (one later failure does not reopen).
   - `::test_cancelled_probe_does_not_block`: the probe hangs and its task is cancelled; the very next turn probes again.
   - `::test_one_probe_at_a_time`: two concurrent turns after 30 s send one `/llm/answer`.
2. Terra 500, 500, luna 200; open breaker skips terra ->
   - `LG/test_degrade.py::test_terra_to_luna`: events `[D1, *A, *B, USAGE_EVENT, done("stop")]`; paths answer, answer, degrade; last body model `gpt-6-luna`.
   - `::test_open_breaker_skips_terra`: only `/llm/degrade`.
3. Both fail; drop after a delta ->
   - `::test_retrieval_only`: `[D1, D2, DR]`.
   - `::test_no_degrade_mid_stream`: `[*A, error("UPSTREAM_INTERRUPTED")]`, one request.
4. Slot ->
   - `LG/test_concurrency.py::test_queue_full_busy`: default 100 streams held open, the 101st raises `Busy` after 2 s and not at 1.9 s (`FakeClock`).
   - `::test_slot_freed` (`LLM_MAX_INFLIGHT=1`), ids `success`, `error`, `exception`, `early_close`: the next stream gets the slot. Id `finishes_while_waiting`: a queued stream succeeds when the holder finishes before 2 s.
   - `::test_cancel_releases`: a cancelled stream frees its slot.
   - `::test_disconnect_frees_the_slot`: a `pipeline` turn over a real gateway with `LLM_MAX_INFLIGHT=1`. The SSE iterator is closed after the first event; the turn finishes; the next `gateway.stream` gets the slot.
   - `::test_slot_held_through_degrade` (`LLM_QUEUE_WAIT_MS=10`): while luna streams, a second stream raises `Busy`.
   - `LG/test_retry.py::test_client_has_no_connection_limit`: `http._transport._pool._max_connections == sys.maxsize`.
5. `Busy` to SSE -> `backend/tests/chat_pipeline/test_busy.py::test_error_busy`: `build_app(gateway=FakeGateway(on_start=<raises Busy>))` of `tests/unit/test_chat_route.py`, POST `/v1/chat`. Status 200, `event: error`, `"code":"BUSY","retryable":true`; saved status `failed`; one `settle`; no cache write.
6. Shed ->
   - `LG/test_shed.py::test_terra_short_uses_luna`, ids `low_tokens` (terra 200, remaining 99999 of 500000) and `slow_down` (terra 429, body `{"error":{"code":"slow_down"}}`): the next turn sends only `/llm/degrade`. Id `at_20_percent` (100000 of 500000): still terra.
   - `::test_luna_short_stops_optional`: an aux `post_json` reply with low headers; `optional_aux_allowed()` is False; a turn with failing terra still sends `/llm/degrade`.
   - `::test_both_refuse`: terra low, then a luna 429 with NO `slow_down` code and `remaining` under 20% of `limit`. The next turn is `[D2, DR]` with no request at all.
   - `::test_kong_429_starts_no_level`: 429 with `x-kong-response-latency` (terra, and aux with low headers); the next turn still sends terra; `optional_aux_allowed()` stays True.
7. Recovery ->
   - `::test_recovery_from_header`, ids `reset_tokens` (`6m0s` on a low 200) and `retry_after` (429 `slow_down`, `retry-after: 5`): still luna just before the end time, terra at it.
   - `::test_recovery_after_10s`: no headers. Only luna at 9.9 s; at 10 s one terra test call, a concurrent turn goes to luna; after its healthy 200 terra is used again.
   - `::test_cancelled_test_call_does_not_block`: the test call at 10 s is cancelled; luna at 15 s; a new terra test at 20 s.
   - `::test_late_low_reply_keeps_refused` (checker note 2), ids `no_end_time` and `end_time` (`retry-after: 60`): aux 429, then within 10 s an aux 200 with low headers. A turn with failing terra ends `D2, DR` with no `/llm/degrade`.
8. `top_up` False ->
   - `LG/test_degrade.py::test_fallback_needs_top_up`, two fakes. `allow_then_refuse`: terra 500, 500, then `[D2, DR]`, no `/llm/degrade`; the second amount is the worst case of the luna body (bytes at cache-write price + `max_completion_tokens` at output price). `always_refuse`: one terra request, two `top_up` calls, `[D2, DR]`.
9. Transport error twice -> `::test_transport_error_degrades`: `[D1, *A, *B, USAGE_EVENT, done("stop")]`, third request `/llm/degrade`.
10. Real transport against a stub Kong -> (integration) `backend/tests/integration/test_degrade_stub_kong.py::test_degrade_and_shed_headers`, marked `pytest.mark.integration`, no services. Turn 1 runs through `pipeline` with `build_deps(gateway=<real>)`: answer 500 twice, degrade streams; `degraded`, `delta`, `done`; saved model `gpt-6-luna`. Turn 2 (`gateway.stream`): terra 200 with `x-ratelimit-remaining-tokens` under 20%. Turn 3: only `/llm/degrade`.

Also required (done-when):
- `LG/test_degrade.py::test_fallback_saved_cached_and_metered_as_luna`: `pipeline` turn, real gateway, `FakeLedger`, terra 500, 500, luna 200. `store.saved[0].model == "gpt-6-luna"`; `cache_names(deps) == []` (Decision 1); ledger row models `["gpt-6-luna"]`.
- `::test_cancel_starts_no_new_call`, ids below; each ends `CancelledError`. A "swallowed cancel" is `task.cancel()`, then `await asyncio.sleep(0)` inside `try/except CancelledError: pass`, done in the async handler or in the budget fake's `top_up`.
  - `before_retry_top_up`: handler swallows, replies 500. No `top_up` call, 1 request.
  - `before_retry`: `top_up` swallows, returns True. 1 request.
  - `before_fallback_top_up`: handler swallows, replies 429 without `retry-after`. No `top_up` call, 1 request.
  - `before_fallback`: 429 without `retry-after`, `top_up` swallows. 1 request, no `/llm/degrade`.
- `::test_skipped_terra_needs_no_top_up`: terra shed or breaker open: `[D1, ...]` from luna, zero `top_up` calls.
- `::test_terra_400_does_not_degrade`: `[error("UNAVAILABLE")]`, one request.
- E2-T13 item 1: (integration) `backend/tests/integration/test_llm_ledger.py::test_backfill_as_owner`, changed. After `new_database()`: `_run_async(_execute(database, f'ALTER DATABASE "{database}" SET timezone = \'America/New_York\''))`. Editor proves it red once with `AT TIME ZONE 'UTC'` removed from migration 0007, then restores it.
- E2-T13 item 2: `backend/tests/test_settings.py::test_embed_dim_capped`: `EMBED_DIM=1025` is refused, 1024 boots.
- E2-T13 item 3: `backend/tests/unit/test_cognito_jwt.py::test_https_jwks_url_is_accepted`: `COGNITO_JWKS_URL=https://jwks.example.com/keys`, `settings().jwks_url` equals it.
- Settings: `backend/tests/test_settings.py::test_gateway_limit_settings`, shaped like `test_edge_settings`: defaults 100, 2000, 5, 30; the same values in `.env.example`; `0` refused.

### Existing tests that change (10 ids, then one pin)
| Test | New expectation | Reason |
|---|---|---|
| `LG/test_retry.py::test_retry_rules[500_500]`, `[read_error_twice]`, `[500_then_read_error]` | calls 3, events `[D1, *OK]` | exhausted 5xx or transport error now goes to luna |
| same, `[429_negative]`, `[429_after_5]`, `[429_no_header]`, `[429_not_a_number]` | calls 2, `[D1, *OK]` | an unretried 429 now goes to luna |
| `LG/test_retry_top_up.py::test_retry_needs_top_up`, parts `refused` and `broken` | 1 request, 2 `top_up` calls, `[D2, DR]` | refused retry exhausts terra; the fallback asks too |
| `LG/test_transport_ledger.py::test_interrupted_stream_upper_bound` (second half) | `[D1, D2, DR]`, still 1 ledger row | both models answer 500 |
| `LG/test_cassettes.py::test_all_replay_offline[openai_answer_500_twice]` | 4 served, `[D1, D2, DR]`, no ledger row | add ONE `POST http://localhost:8000/llm/degrade` 500 entry to `backend/tests/fixtures/cassettes/openai_answer_500_twice.json` (the last entry answers the repeat) |
| `backend/tests/chat_pipeline/test_cache_rules.py::test_no_cache_write`, case `answer_model_unavailable` | also `deps.store.saved[0].model == "gpt-6-luna"` | new behaviour, not red today |

Test helpers (`LG/support.py`): add `class ManualClock` (`now = 0.0`, `__call__` returns it); `gateway_over(..., clock: Callable[[], float] | None = None)` passes it on only when given; `send_stream(writer, chunks, headers: dict[str, str] | None = None)` writes the extra header lines. `FakeClock` drives the queue wait, not the injected clock.

## Edits (in order)
Tests above first.

1. `backend/src/errors.py`: `class Busy(FinAdvisorError):  # noqa: N818 (the name the ticket gives)` with `code = "BUSY"`. (4, 5)
2. `backend/src/config.py`: `llm_max_inflight: int = _env("LLM_MAX_INFLIGHT", default=100, gt=0)`, `llm_queue_wait_ms: int = _env("LLM_QUEUE_WAIT_MS", default=2000, gt=0)`, `breaker_fails: int = _env("BREAKER_FAILS", default=5, gt=0)`, `breaker_window_s: float = _env("BREAKER_WINDOW_S", default=30, gt=0)`; `embed_dim` gets `le=1024` (column is `halfvec(1024)`).
3. `backend/src/llm_gateway/breaker.py` (new): `OPEN_S = 30.0`; `class Breaker(fails: int, window_s: float, clock: Callable[[], float])`.
   - State: `_times: deque[float](maxlen=fails)`, `_opened: float | None`, `_probing: bool`.
   - `@property blocked -> bool`: opened, and (probing or `clock() - _opened < OPEN_S`).
   - `start() -> Literal["call", "probe"] | None`: None if blocked; "call" if closed; else set `_probing`, "probe".
   - `finish(kind, ok: bool | None) -> None`. Probe: clear `_probing`; True closes and clears `_times`; False sets `_opened = clock()`; None changes nothing else. "call": only `ok is False` while closed counts: append now; open when `len == maxlen and now - _times[0] <= window_s`. (1)
4. `backend/src/llm_gateway/shed.py` (new): `TEST_AFTER_S = 10.0`, `_LOW_PARTS = 5` (under a fifth), `@dataclass _Level(refused: bool, until: float | None, started: float, tested: float)`, `class ShedLadder(clock)`. (6, 7)
   - `level(model) -> _Level | None`: drops and returns None when `until is not None and clock() >= until`.
   - `allows(role: Role, model: str) -> bool`: True if no level, or `role == "degrade" and not refused`. Else, if `until is None and now - tested >= TEST_AFTER_S`: set `tested = now`, True. Else False.
   - `observe(role: Role, model: str, response: httpx.Response) -> None`:
     - `usage = usage_event({}, response.headers)`; `low = bool(limit) and limit > 0 and remaining is not None and remaining * _LOW_PARTS < limit` (integers, no float overflow).
     - `code` only on a 429: `response.json()["error"]["code"]`, None on `httpx.StreamError, ValueError, RecursionError, LookupError, TypeError`.
     - `refused = status == 429 and role in ("degrade", "aux") and code != "slow_down"`.
     - If `refused or code == "slow_down" or low`: first, return without change when the current level is refused, the new one is not, and (`until is not None` or `now - started < TEST_AFTER_S`). Else store `_Level(refused, now + wait if wait is not None else None, now, now)`. `wait` = `retry-after` (429 only, a plain number), else the reset header.
     - Elif `response.is_success` and the current level has `until is None` and `now - started >= TEST_AFTER_S`: delete it.
   - `_seconds(text) -> float | None` for durations: full match of `(\d+(\.\d+)?(ms|d|h|m|s))+` (`ms` first in the group), summed; no match or not finite is None. `retry-after`: `float`, negative or not finite is None.
5. `backend/src/llm_gateway/transport.py`:
   - `build_http_client`: `httpx.AsyncClient(trust_env=False, limits=httpx.Limits(max_connections=None, max_keepalive_connections=20))`; one comment: the slot is the guard. (4)
   - New `_kong_made(response) -> bool` (`"x-kong-response-latency" in response.headers`); `_unbilled` uses it.
   - `KongTransport.__init__`: `self.on_response: Callable[[Role, str, httpx.Response], None] | None = None`.
   - New `_observe(role, body, response)`: calls `on_response(role, str(body.get("model")), response)` when set and not `_kong_made`. (6)
   - `stream`: inside the existing `try`, before `yield response`: on 429 `with contextlib.suppress(httpx.RequestError): await response.aread()`; then `_observe`.
   - `post_json`: `_observe` before `raise_for_status()`.
6. `backend/src/llm_gateway/gateway.py`: (1, 2, 3, 4, 6, 8, 9)
   - `LLMGateway.__init__(self, transport, settings, budget, clock: Callable[[], float] = time.monotonic)`: `self._shed = ShedLadder(clock)`; `transport.on_response = self._shed.observe`; `self._breakers = {m: Breaker(settings.breaker_fails, settings.breaker_window_s, clock) for m in (settings.answer_model, settings.degrade_model)}`; `self._slots = asyncio.Semaphore(settings.llm_max_inflight)`.
   - `optional_aux_allowed() -> bool`: `self._shed.level(self._settings.aux_model) is None`.
   - `_raise_if_cancelled()`: `raise asyncio.CancelledError from None` when `current_task().cancelling()`. Replaces the inline check in the `RequestError` branch.
   - `class _TierError(Exception)` with `sent: bool` ("no token from this model; the next may answer").
   - `_tier(request, body, breaker: Breaker | None) -> AsyncGenerator[GatewayEvent, None]`: today's loop, with:
     - top of each turn of the loop: `_raise_if_cancelled()`, then `kind = breaker.start()` (when there is a breaker); None raises `_TierError(sent)`. No `await` between `start()` and the `try`. Then `sent = True`, before the send.
     - `ok: bool | None = None`. On a `DoneEvent` or `ErrorEvent` set it BEFORE the yield: done, or code `MALFORMED_OUTPUT`, True; other error False. Status >= 500 False. `RequestError` with no status read False.
     - `try / except httpx.RequestError / finally: breaker.finish(kind, ok)`.
     - iterate `_events` under `contextlib.aclosing`; retype `_events` to `AsyncGenerator`.
     - retry only if `delay is not None and retries and not (breaker and breaker.blocked)`; then `_raise_if_cancelled()`, then `top_up`.
     - else log `llm_call_failed` as today; a status other than 429 below 500 (the local 413 too) yields `ErrorEvent("UNAVAILABLE")`; a 429, 5xx or transport error raises `_TierError(sent)`.
   - `_top_up(request, amount_usd: Decimal) -> bool` (the retry passes `worst_case_usd(body)`).
   - `_answer(request) -> AsyncGenerator`, both tiers under `aclosing`:
     1. `body = build_body(...)`, `sent = False`. If `self._shed.allows("answer", request.model)`: run `_tier(request, body, breaker)` and return; on `_TierError` take `sent`.
     2. `luna = request.model_copy(update={"role": "degrade", "model": degrade_model})`, its own `build_body`.
     3. If `self._shed.allows("degrade", luna.model)`: `amount = worst_case_usd(luna_body) - (0 if sent else worst_case_usd(body))`. When `amount > 0`: `_raise_if_cancelled()`, `_top_up(luna, amount)`. If allowed: log `llm_degraded reason=answer_model_unavailable`, yield D1, run the luna `_tier` with its breaker, return; `_TierError` falls through.
     4. Log `llm_degraded reason=retrieval_only`, yield D2, DR.
   - `stream`: model check as today. Role not `answer`: `_tier(request, body, None)`, `_TierError` becomes `ErrorEvent("UNAVAILABLE")`; no shed, breaker or slot. Role `answer`: `async with asyncio.timeout(llm_queue_wait_ms / 1000)` around `self._slots.acquire()` only, `TimeoutError` becomes `raise Busy from None`; then `try:` `_answer` under `aclosing`, `finally: self._slots.release()`.
7. `backend/src/chat_pipeline/pipeline.py`: import `Busy`; in `_run`, `isinstance(exc, (_TurnError, Busy))`; in `_answering`, under `event.reason == "answer_model_unavailable"` also `turn.model = settings.degrade_model`. `api/chat.py` does not change. (2, 5)
8. `.env.example`: the 4 keys with their defaults and one comment line each, beside `TURN_DEADLINE_S`. `docker-compose.yml` `x-backend-env`: the 4 bare names.
9. `backend/tests/test_service_gate.py` `ADDED_INTEGRATION`: `"integration/test_degrade_stub_kong.py": 1` with a comment `# (E2-T12)`.
10. `docs/repo-layout.md`: the `llm_gateway/` row also names `breaker.py` and `shed.py` (E2-T12).

## Also touched
- Change together: `config.py`, `.env.example`, `docker-compose.yml`, `test_settings.py`. No key is required, so no `.env.integration`, `TEST_ENV` or workflow env.
- Pins: `test_service_gate.py` count; the cassette.
- No change: `main.py`, `budget.py`, `meter.py`, `types.py`, `sse_schema.py`, migrations (head stays `0010`), `kong/`.
- `breaker.py` and `shed.py` must not contain the text `kong_llm_base_url` (`tests/test_import_boundary.py`) or import `chat_pipeline` or `retrieval`.
- PR text: the httpx connection limit is lifted (beyond the ticket); S-K1 passed the `x-ratelimit-*` row, so headers drive the ladder.

## Commands to prove it
`W=/Users/keshav/Projects/sage/factory/sde/scripts/worktree.py`
```
python3 $W run E2-T12 -- bash -c 'cd backend && poetry run pytest -q tests/llm_gateway tests/chat_pipeline tests/test_settings.py tests/unit/test_cognito_jwt.py tests/unit/test_chat_route.py tests/unit/test_import_rules.py tests/test_import_boundary.py tests/test_service_gate.py'
python3 $W run E2-T12 -- bash -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src'
python3 $W run E2-T12 -- make test-unit
python3 $W run E2-T12 --slot integration -- make test-integration
python3 $W run E2-T12 -- bash -c 'cd backend && set -a && . ../.env.integration && set +a && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
python3 $W run E2-T12 -- bash scripts/check_no_litellm.sh
python3 $W run E2-T12 --slot compose -- bash tests/compose/check_compose.sh
```

## Out of scope
- Tenant budget implementation (E2-T13), request limits (E2-T14), shared token bucket in Valkey.
- A caller for `optional_aux_allowed()`. Follow-up for the ticket that adds the online judge: a worker makes no rerank, so a luna level with no end time is never tested there.
- Any second path for a rerank 429. Live run (E9-T1).

## Decisions
1. "Cached under the model that wrote it": the luna answer is not cached at all. The cache key names terra, so a stored luna answer would later be served as terra's (research Design 6).
2. A luna 429 with `slow_down` is "low"; any other luna 429 is "refused".
3. D2 without D1 when luna is not tried (refused, or `top_up` False).
4. A non-429 4xx from either model is `error`; an in-band error before the first token stays `UPSTREAM_INTERRUPTED` with no retry, and counts for the breaker.
5. `OPEN_S`, `TEST_AFTER_S` and 20% are constants (ticket and arch name no key).
6. The retry is suppressed only while `breaker.blocked`, so a probe given back after a 429 may retry as a probe.
7. `sent` is set before the send: a failed send counts as sent, so the full luna amount is added. It over-reserves at worst; `settle` returns it.
8. Kong's own replies are filtered in `transport.py` (one helper with `_unbilled`), so `shed.py` never sees them. The usage values of E2-T6 come from the same headers, so there is no second source.
9. A level with an end time never ends early. A late "low" reply does not weaken "refused" (with an end time: while on; without: first 10 s).
10. A tenant near its limit can get passages when the D20 top-up at terra's price is refused, even if luna would fit.
