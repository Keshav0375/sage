# E2-T7 How KongTransport records one llm_ledger row per provider response

`W` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T7/backend`.
`SP` = `/Users/keshav/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/lib/python3.12/site-packages`.
`PY` = `/Users/keshav/.local/share/uv/python/cpython-3.12.16-macos-aarch64-none/lib/python3.12`.

**Venv trap.** The venv named in the task (`...-if0SgaXh-...`) has anyio 4.13.0 and starlette 1.0.0; the lock says 4.16.0 and
1.11.2. Everything below was read in `SP`, which matches `backend/poetry.lock`: httpx 0.28.1, httpcore 1.0.9, anyio 4.16.0,
sse-starlette 3.4.4, structlog 25.5.0, SQLAlchemy 2.0.49, asyncpg 0.31.0. Nothing was run (no shell in this part).

## Answer

**(a) Wrap `response.aiter_bytes` in the transport, and append in one place: the `finally` of `stream()`.** Before
yielding, the transport replaces the instance method with a tap that feeds each decoded chunk to a small usage reader and
passes it on unchanged. The tap only remembers usage; it never writes and never raises.

| Option | Verdict |
|---|---|
| wrap `response.stream` | No. It sees wire bytes, before content decoding. httpx asks for gzip/deflate by default, so the tap would need its own decoder or an `Accept-Encoding: identity` header |
| wrap `response.aiter_bytes` | **Yes.** Same decoded bytes the adapter parses (`gateway.py:113`); `aread()` goes through it too. Cost: one `# type: ignore[method-assign]` |
| `httpx.Response` subclass | No. httpx builds the Response, so it must be rebuilt, to override the same method |

**(b)** A 2xx stream that breaks before the first token and is sent again gives **two rows**: attempt 1 `estimated`,
attempt 2 with its own usage (or `estimated`). Two provider responses, both maybe billed, so this keeps the ticket. A
failed close does not change the count. A cancel: see the table.

**(c) Every 2xx that gives no usable usage gets one `estimated` row** (stream and `post_json`). No status (timeout, drop,
cancel during send) gets no row here: E2-T13 owns it.

## Design (the recommended one, 16 lines)

```
KongTransport(settings, http, ledger); self._writes: set[asyncio.Task[None]]
stream(role, body, *, request_id=None, tenant_id=None, turn_id=None, month=None):
  ids = argument else structlog.contextvars.get_contextvars()      # read at ENTRY, not at exit
  response = await self._send(role, body, stream=True)             # raises: nothing to record
  tap = _UsageTap(); tap.attach(response)                          # replaces response.aiter_bytes
  try: yield response
  finally: await self._finish(response, role, body, tap.usage(), ids)
_finish: write = create_task(self._write(...)) if response.is_success else None   # no await before this
         add to self._writes, add_done_callback(self._writes.discard)
         try: await response.aclose()
         finally: if write: await asyncio.shield(write)
_write: try: counts = valid(usage) or estimate (+ warn ledger_usage_missing); cost = cost_usd(...)
             async with asyncio.timeout(LEDGER_TIMEOUT_S): await ledger.append(...)
        except Exception: log.error("ledger_append_failed", request_id, model, tokens, error=type(exc).__name__)
post_json: send(stream=True); try: await response.aread()  finally: _finish(.., json_usage(response), ..)
           then response.raise_for_status(); return response.json()
```

**When the append starts, what has the caller received?**
- Normal stream: **all events, `done` or `error` included.** `gateway.py:68-71` returns only when the consumer asks for
  the event after the last one, or calls `aclose()`. The consumer's last `anext`/`aclose` waits for the write.
- A 2xx that broke before the first token (and a non-200 2xx): the write runs before the retry sleep or before
  `error UNAVAILABLE`, so the caller has received nothing from it.
- `post_json`: nothing yet; the result is returned after the write.

**Why never twice:** one `create_task` site, reached once per `stream()`/`post_json` entry (`contextlib` runs the
`finally` once); one entry is one HTTP send (`gateway.py:66`, `httpx` retries 0, `test_retry.py:167-169`); the tap never
writes; `Ledger.append` is never retried ("No retry queue").

**Where the time limit belongs:** inside `_write`, around `ledger.append`. Without it an append can wait 30 s for a pool
connection or 60 s to connect; `statement_timeout` (`src/db/session.py:16-18`) bounds only the server side of a
statement. Suggested `LEDGER_TIMEOUT_S = 2.0`.

**Why `create_task` + `asyncio.shield`, not `anyio.CancelScope(shield=True)` or a bare await:** the SSE route will use
sse-starlette, which cancels through an anyio scope. That cancel is level-triggered, so an unshielded await in a
`finally` is cancelled again at once. An anyio shield does not stop a plain `task.cancel()`. A task made with
`create_task` is in no anyio scope, so it finishes; the caller is still cancelled.

## Exit paths

Tokens: **R** = real (`prompt_tokens`; `completion_tokens`, 0 for embeddings; cached; cache write). **E** = estimated:
`tokens_in = (len(response.request.content) + 2) // 3`, all cache write, cached 0; `tokens_out` =
`body["max_completion_tokens"]`, else 0 for embeddings, else `settings.answer_max_completion_tokens`.
Tests are new names in `tests/llm_gateway/test_transport_ledger.py` unless the ticket already pins them (marked `*`).

### stream()

| # | Exit path | Rows | est. | Tokens | Test |
|---|---|---|---|---|---|
| S1 | connect error, connect/pool timeout, bad header: request not sent | 0 | - | - | `test_no_response_no_row[not_sent]` |
| S2 | `ReadTimeout`, `ReadError`, `RemoteProtocolError`, `WriteTimeout` before a status: **maybe billed, unrecorded** | 0 | - | - | `test_no_response_no_row[sent]` |
| S3 | cancel/deadline during send, before a status: **maybe billed, unrecorded** | 0 | - | - | `test_cancel_before_status_no_row` |
| S4 | local 413 (nothing sent) | 0 | - | - | `test_no_row_for_error_status[local_413]` |
| S5 | 3xx, 4xx, 413, 429, 5xx | 0 | - | - | `test_interrupted_stream_upper_bound`* (500), `test_no_row_for_error_status` |
| S6 | 2xx, usage, normal end | 1 | no | R | `test_stream_and_post_json_append`* |
| S7 | 2xx, usage read, then transport error, bad line or failing close | 1 | no | R | `test_usage_then_break` |
| S8 | 2xx, clean end without usage (`openai_answer_interrupted`) | 1 | yes | E | `test_interrupted_stream_upper_bound`* |
| S9 | 2xx, transport error before first token, resent | 1 per attempt | 1st yes | E, then R | `test_retry_gives_two_rows` |
| S10 | 2xx, transport error after a delta | 1 | yes | E | `test_drop_after_delta_row` |
| S11 | adapter stops early (`ValueError`, over-long line) before usage | 1 | yes | E | `test_early_stop[bad_chunk, long_line]` |
| S12 | consumer `aclose()` after a delta | 1 | yes (R if usage was already in a read chunk) | E | `test_consumer_closes[after_delta]` |
| S13 | consumer `aclose()` right after `done` | 1 | no | R | `test_consumer_closes[after_done]` |
| S14 | cancel while reading | 1 | yes, unless usage read | E | `test_cancel_while_reading` |
| S15 | cancel while closing or during the append; second cancel | 1 (task finishes later) | as read | as read | `test_cancel_during_append_keeps_row` |
| S16 | `response.aclose()` raises | 1 | as read | as read | `test_close_failure_still_appends` |
| S17 | 2xx that is not 200 (gateway never reads it) | 1 | yes | E | `test_2xx_not_200` |
| S18 | append raises or times out: **unrecorded**, logged, call succeeds | 0 | - | - | `test_append_failure_does_not_fail_call`*, `test_slow_ledger_times_out` |
| S19 | process dies, or loop closes with a write pending or a generator never closed: **unrecorded** | 0 | - | - | none |

### post_json()

| # | Exit path | Rows | est. | Tokens | Test |
|---|---|---|---|---|---|
| P1 | no status (not sent, or sent: the latter maybe billed, **unrecorded**) | 0 | - | - | `test_no_response_no_row` |
| P2 | local 413, 3xx, 4xx, 5xx: `HTTPStatusError` | 0 | - | - | `test_no_row_for_error_status` |
| P3 | 2xx with valid usage (also when the caller's validation fails later) | 1 | no | R | `test_stream_and_post_json_append`* |
| P4 | 2xx, usage missing, `{}`, not an object, `prompt_tokens` <= 0 / bool / string, bad `completion_tokens` | 1 | yes | E | `test_post_json_bad_usage` |
| P5 | 2xx, body not JSON (raises `ValueError` as today) or not an object (returned as today) | 1 | yes | E | `test_post_json_bad_body` |
| P6 | 2xx status, then the body read times out or drops | 1 | yes | E | `test_post_json_body_read_fails` |
| P7 | cancel during body read / during the append | 1 | yes / as read | E / as read | `test_post_json_cancel` |
| P8 | append raises or times out: **unrecorded** | 0 | - | - | `test_append_failure_does_not_fail_call`* |

## Evidence

### (a) the stream and the tap
- `W/src/llm_gateway/transport.py:31-35`: `response = await self._send(...)`, `try: yield response`,
  `finally: await response.aclose()`. No await between send and `try`, so no cancel gap there.
- `W/src/llm_gateway/gateway.py:113-119`: `async for payload in iter_sse_data(response.aiter_bytes()):` ... `usage = chunk.usage`.
- `SP/httpx/_models.py:980`: `aread` is `b"".join([part async for part in self.aiter_bytes()])`.
- `SP/httpx/_models.py:997-998`: `async for raw_bytes in self.aiter_raw():` / `decoded = decoder.decode(raw_bytes)`, so
  `response.stream` carries the undecoded bytes.
- `SP/httpx/_client.py:120-122`: `ACCEPT_ENCODING = ", ".join([key for key in SUPPORTED_DECODERS.keys() if key != "identity"])`
  (sent as a default header, `:310`). Kong forces `Accept-Encoding:identity` upstream on chat routes and `gzip` on
  embeddings (`kong/kong.yml.tmpl:18`, `:52`); what Kong sends back to the api is not proven, and the tap on `aiter_bytes`
  does not care.
- `SP/httpx/_models.py:1063`: `aiter_raw` ends with `await self.aclose()`; `:1073-1074`: `if not self.is_closed:` /
  `self.is_closed = True`, so our later close is a no-op.
- `SP/httpcore/_async/http11.py:336-342`: `except BaseException as exc:` ... `with AsyncShieldCancellation(): await self.aclose()`;
  `connection_pool.py:412`: `with AsyncShieldCancellation():`. Cancel while reading closes the connection by itself.
- `SP/anyio/_backends/_asyncio.py:643-644`: `self._cancel_handle = get_running_loop().call_soon(self._deliver_cancellation, origin)`
  (repeats while tasks remain); `:614` walks only `self._tasks` (filled at `:435`, `:980-981`, `:2805`: host task and
  anyio children, not `asyncio.create_task`).
- `SP/sse_starlette/sse.py:481-483`: `await coro()` / `task_group.cancel_scope.cancel()` (run when disconnect is seen).
- `PY/asyncio/tasks.py:877-880`: "if the coroutine containing it is cancelled, the task running in something() is not
  cancelled"; `:893-894`: "Save a reference to tasks passed to this function" (`:986` `_scheduled_tasks = weakref.WeakSet()`).
- `PY/asyncio/base_events.py:551-554`: `_asyncgen_finalizer_hook` ... `self.create_task, agen.aclose()`. An abandoned
  gateway generator is closed later in a new task, which is why ids are read at entry.
- `SP/sqlalchemy/pool/impl.py:76` `timeout: float = 30.0`; `SP/asyncpg/connection.py:2090` `timeout=60,`, `:2094`
  `command_timeout=None,`; `SP/sqlalchemy/ext/asyncio/session.py:1070-1071` shields `close()`;
  `SP/sqlalchemy/util/_concurrency_py3k.py:201` `result = context.throw(*sys.exc_info())` (cancel reaches a pool wait).

**Usage reader rules** (`_UsageTap`):
- Lines: same tail logic as `parser.py:50-51` (`splitlines(keepends=True)`; on `bytes` it cuts at CR, LF, CRLF only, as
  `parser.py:46` relies on). A CRLF cut across chunks only yields an empty line. Parse the last tail in `usage()`.
- Size: if the tail grows past `MAX_SSE_LINE_BYTES` (`parser.py:26`), drop it; do not raise.
- Take `usage` from a `data:` JSON object with `choices == []` and `usage` a dict; the last one wins. `"usage": null` is
  ignored. `json.loads` errors (`ValueError`, `RecursionError`) are ignored. Answer text cannot fake a top-level key.
- Adapter differs a little: it takes usage from any chunk (`openai_adapter.py:82-83`). The `choices == []` rule is the
  ticket's ("from the final `usage` chunk (`choices: []`)"); the miss goes to `estimated`, never lower.
- OpenAI streaming reference (https://developers.openai.com/api/reference/resources/chat/subresources/completions/streaming-events,
  read 2026-12-30): usage "contains a null value **except for the last chunk**"; "If the stream is interrupted or
  cancelled, you may not receive the final usage chunk".
- Adapter stops early (`gateway.py:135-136`, `except ValueError: broken = not done`): the transport does not drain the
  rest; it uses what was read, else `estimated`.

### (b) the retry loop
- `gateway.py:66-71`: `async with self._transport.stream(...)` / `if response.status_code == 200:` ... `return`.
- `gateway.py:74-79`: `except httpx.RequestError` ... `delay, reason = RETRY_BACKOFF_S, type(exc).__name__`; `:84-85` retries once.
  So the first response's `finally` has run (row 1) before the sleep.
- `_write` swallows `Exception`, so it never replaces the `RequestError` the gateway retries on.
- Failed close: the write task exists before `aclose()`, so the row survives; the close error propagates as today.
- Cancel: during attempt 1 reading: row 1 (estimated), no resend. During the backoff sleep: row 1 only. During attempt 2
  before a status: attempt 2 unrecorded (S3).
- `429`/`5xx` then 200: one row (the 200). Existing case `close_fails_after_answer` (`test_retry.py:132`): one row.

### (c) post_json and odd inputs
Ticket, word for word (`tickets/E2-T7-cost-meter-ledger-cassettes.md`):
- `:37` "`ledger` is required, so no call goes unrecorded. Append once per provider response that carries `usage`".
- `:39` "embeddings have `prompt_tokens` only, `tokens_out` 0." ... "A rerank or embed call that returns `usage` and later
  fails validation is still recorded."
- `:43` "A 2xx stream that ends without `usage` (interrupted, also when the client closes it) appends one row with
  `estimated=true` at an upper bound" ... "A provider error answer (4xx, 5xx) appends no row."

Left open: `post_json` 2xx without usable usage; non-JSON body; timeout after send; non-200 2xx.
- Related tickets: `E2-T9...md:26` "A call cancelled at the timeout writes no row here; `settle` adds the `estimated` row".
  `E2-T13...md:42`: when "a call of this turn that the provider may have billed returned no `usage` (rerank or embed
  timeout, dropped reply), `KongTransport` records the `turn_id` and settle adds an `estimated` row for amount minus the
  ledger sum when above 0. (`Ledger` and `KongTransport` keep these `turn_id`s in memory; add this.)" That is E2-T13's work.
- Today `post_json` cannot see a 2xx whose body fails: `SP/httpx/_client.py:1635-1643` reads the body inside `send` and on
  any error closes and re-raises (`if not stream: await response.aread()` / `except BaseException`). Hence
  `send(stream=True)` + `aread()`. `test_payload.py:157-176` still holds (body is read before `raise_for_status`).
- `transport.py:40` calls `raise_for_status()` before anything else; record must come first.
- Usage validity: `openai_adapter.py:103-105` `_count` turns missing and bool into 0. Using it alone would give a 0-cost
  row with `estimated=false`. Check `type(v) is int` first: `prompt_tokens > 0`, `completion_tokens >= 0` (not needed for
  embeddings). Cached and cache-write counts: missing = 0, negative -> 0.
- Cached + cache write > `prompt_tokens` (for `meter.cost_usd`): set cached to 0 and `uncached = max(0, tokens_in - write)`.
  The plain subtraction goes negative and prices too low.
- Missing `max_completion_tokens`: the rerank body in `E2-T9...md:28-32` lists none, so the fallback is used.
  `GatewayRequest` always has one (`types.py:78`).
- 2xx test is `response.is_success`, the same set `raise_for_status` accepts (`SP/httpx/_models.py:805-806`). It excludes
  the local 413 (`transport.py:60-61`) and every 3xx/4xx/5xx.
- max_completion_tokens: "An upper bound for the number of tokens that can be generated for a completion, including
  visible output tokens and reasoning tokens"
  (https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create, read 2026-12-30).

**Is body bytes / 3 a true upper bound of input tokens? No.** BPE starts from single bytes
(`parts = [bytes([b]) for b in input]`, https://github.com/openai/tiktoken/blob/main/tiktoken/_educational.py), so a
token covers at least one byte and only about `bytes` (plus message framing) is a hard bound. Text under 3 bytes per
token exceeds bytes/3. In money: the estimate prices at 1.25x input, so it undercounts the input part only when real
text averages under 2.4 bytes per token and is billed uncached. The JSON schema and keys add slack. The ticket and its
criterion fix bytes/3: keep it and record the limit. httpx sends UTF-8 unescaped
(`SP/httpx/_content.py:178` `ensure_ascii=False`).

### Where request_id, tenant_id, turn_id, month come from
- `request_id` bound today: `W/src/observability/logging.py:35-37` `structlog.contextvars.clear_contextvars()` /
  `bind_contextvars(request_id=request_id)`, called at `:42-44` from header `X-Request-Id` or `uuid4`; middleware added at
  `src/main.py:106`.
- `tenant_id` bound today as a `str`: `src/auth/principal.py:128-132`.
- `turn_id`, `budget_month`: `grep -rnE "turn_id|budget_month" backend/src` finds only `llm_gateway/types.py:70`. E2-T13
  binds both (`E2-T13...md:39`).
- `GatewayRequest` has `request_id: str`, `tenant_id: UUID`, `turn_id: UUID` (`types.py:68-70`).
- `SP/structlog/contextvars.py:46-59` `get_contextvars()` returns a copy; `create_task` copies the context.
- `llm_ledger.request_id` is nullable `text` (`migrations/versions/0002_v3_schema.py:258`), so `None` is a valid value
  outside a request.

## For the plan

Files: `src/llm_gateway/transport.py`; `gateway.py:66` becomes
`self._transport.stream(request.role, body, request_id=request.request_id, tenant_id=request.tenant_id, turn_id=request.turn_id)`;
the constructor change hits `tests/llm_gateway/support.py:229` (give it a list-backed fake ledger),
`test_payload.py:170`, `test_retry.py:187`, `tests/integration/test_llm_gateway_stub_kong.py:41`.
`types.py:146-151` (`KongPost`) needs no change. `Ledger.append` takes `request_id: str | None`.

Traps:
- Convert `tenant_id`/`turn_id` (str from contextvars) and `budget_month` (`date.fromisoformat`) inside `_write`'s `try`,
  never at entry.
- Do not put a write or a flush in the tap generator: abandoned generators are finalized later.
- Do not log `str(exc)` of the append error; the class name is enough.
- A test that cancels must wait for `transport._writes` before asserting.
- `body.get("model")`, not `body["model"]` outside the `try`.

Follow-ups to hand on:
- E2-T13: settle sums the ledger right after the turn. It must first await the pending writes (after a cancel the task
  is still running), and must also mark the `turn_id` for **stream** attempts that got no status (S2, S3), not only rerank
  and embed. An estimate from a retried turn is counted on top of the real row, on purpose.
- E2-T8/T9: the ledger wait is inside `post_json`, so the caller's `asyncio.timeout` counts it
  (`EMBED_QUERY_TIMEOUT_MS` = 350): a slow database can fail a paid, answered query (row still written). Not awaiting the
  write would avoid it but lets settle read the ledger too early, so it is rejected.
- E2-T9: send `max_completion_tokens` in the rerank body.
- E2-T11: close the gateway stream (`contextlib.aclosing`), and drain pending writes at shutdown.

Ways a paid call is unrecorded: S2, S3, P1 (sent), a Kong/ALB 5xx such as a 504 after `read_timeout` 65000
(`kong.yml.tmpl:13`; ticket says no row), S18/P8, S19.
Ways it is priced too low: bytes/3 (above); the fallback `tokens_out` for a body with no `max_completion_tokens`; an
unpriced model dearer than `gpt-6.2-sol`; cache writes billed outside `prompt_tokens` (the ticket's ASSUMPTION is inside;
neither OpenAI page read says which).

A slow or failing ledger delays: the end of the stream, the retry, `post_json`'s return and `aclose()`, each by at most
`LEDGER_TIMEOUT_S`. It fails a call only through a caller's own deadline.

## Decisions

- ASSUMPTION: tap `response.aiter_bytes`; one write site in the `finally`.
- ASSUMPTION: 2xx without usable usage in `post_json` also writes an `estimated` row (ticket `:37` "no call goes
  unrecorded", `:43` "never undercounts"). The strict reading of `:37` would write none.
- ASSUMPTION: no status, no row; no extra code for it in E2-T7.
- ASSUMPTION: `LEDGER_TIMEOUT_S = 2.0` as a module constant marked as a safety limit (precedent `parser.py:24-26`). If the
  "every tunable is in Settings" rule is applied, it goes to `config.py` + `.env.example` + `test_settings.py`.
- ASSUMPTION: fallback `tokens_out` = `settings.answer_max_completion_tokens` for a chat body without the key.

## Unverified

- Nothing was executed. The design and all test names are proposals; the library behaviour is from reading the source.
- That `asyncio.timeout` ends an asyncpg operation against a black-holed database within 2 s (the cleanup may take longer).
- The E2-T6 note "a caller cancel at the same moment as a close that raises sends the call again and loses the cancel":
  the extra shielded await may give the cancel a place to land; not tested, still E2-T11's.
- Real OpenAI and Kong: that the usage chunk arrives with `choices: []` (S-K1 saw it against a stub only). E9-T1.
- Bytes per token of the real prompts (no tokenizer run).
