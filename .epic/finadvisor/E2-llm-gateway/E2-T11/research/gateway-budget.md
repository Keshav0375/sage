# E2-T11 research: gateway, budget, model clients in lifespan

## Answer

- New `llm_gateway/budget.py`: `Reservation(month)`, `Budget`, `AlwaysAllowBudget`, `turn_amount_usd()` = `Decimal("0.014725")` with default settings.
- `LLMGateway.__init__` gets a required `budget`. That breaks 6 test constructors in 5 files, and nothing in `src/` or `scripts/`.
- Lost cancel: one guard at the top of `gateway.py:81` (`task.cancelling()` -> raise `CancelledError`).
- Retype `stream` to `AsyncGenerator[GatewayEvent, None]`. Close it, then `settle`. The ledger write is only started, not guaranteed committed, when the stream exits.
- Lifespan: `async with build_http_client()` around `yield`; await turn tasks inside it. `EmbedClient` needs a cache argument the ticket does not name.
- Context ids: `request_id` and `tenant_id` are bound today; `turn_id` and `budget_month` are not. `asyncio.create_task` copies them.

Paths below are relative to `backend/` of worktree `context/.runtime/sde/worktrees/E2-T11` unless absolute. Library versions read: httpx 0.28.1, httpcore 1.0.9, structlog 25.5.0, uvicorn 0.47.0 (match `poetry.lock`); CPython 3.12.16.

## Evidence

### (a) Budget and amount

- `src/llm_gateway/meter.py:26-33` `def cost_usd(provider, model, tokens_in, tokens_cached_in, tokens_cache_write, tokens_out) -> Decimal`. `:34` "`tokens_in` includes the cached and written tokens".
- `meter.py:42` `ordinary = tokens_in - cached - written`; `:51` `return per_million.scaleb(-6)`.
- `src/llm_gateway/prices.py:25` `"gpt-6.1-terra": _price("1.00", "0.05", "1.25", "5.00")` (input, cached, cache write, output, per 1M).
- `src/config.py:123` `answer_model` default `gpt-6.1-terra`; `:129` `answer_max_completion_tokens` default `1200`.
- Ticket, Budget: "`cost_usd` of `ANSWER_MODEL` with 6,100 input tokens at the cache-write price and `ANSWER_MAX_COMPLETION_TOKENS` output, plus 0.0011 for rerank (E2-T13 applies the 0.015 floor)."
- Arch `deep-dive/09-observability.md:118`: "`:r` = the larger of $0.015 and the worst case ... = $0.0147 (ESTIMATE)". `:109` "No paid call without a reservation."

Arithmetic, for `cost_usd("openai", "gpt-6.1-terra", 6100, 0, 6100, 1200)`:

| part | tokens x price per 1M | value |
|---|---|---|
| ordinary | (6100 - 0 - 6100) = 0 x 1.00 | 0 |
| cached | 0 x 0.05 | 0 |
| cache write | 6100 x 1.25 | 7625 |
| output | 1200 x 5.00 | 6000 |
| sum x 1e-6 | | Decimal("0.013625") |
| + rerank | Decimal("0.0011") | **Decimal("0.014725")** |

### (b) Top-up before the retry

- `gateway.py:48` `def __init__(self, transport: KongTransport, settings: Settings) -> None:`
- `gateway.py:61` `retries = 1 if request.role in ("answer", "degrade") else 0`; `:87-92` is the only retry decision (`if delay is None or not retries: ... yield ErrorEvent(code="UNAVAILABLE")` / `retries -= 1; await asyncio.sleep(delay)`). Line 87 is outside the `async with` of `:66`, so the first response is already closed.
- `types.py:69-70` `tenant_id: UUID`, `turn_id: UUID`; `:78` `max_completion_tokens: int = Field(1200, gt=0)`.
- The only token estimate in `src/` is `transport.py:232-234`: `# shortcut: bytes / 3 ...` `tokens_in = (len(request.content) + 2) // 3`. (`scripts/spikes/s_l1.py:135` has a `// 4` one; spike code, do not import it.)
- httpx `_content.py:178-179` encodes the body as `json_dumps(json, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")`, so the gateway can get the exact same byte count from `body`.

### (c) The lost cancel

Trace, deadline fires while a 200 stream is being read, before any event went out:

1. The task waits at `gateway.py:75` -> `_events`, `gateway.py:120` `async for payload in iter_sse_data(response.aiter_bytes())`.
2. `task.cancel()`; `cancelling()` is now 1. httpcore `_async/http11.py:336-342` closes the body itself and re-raises. `gateway.py:138,142` do not catch `CancelledError`.
3. It unwinds into `transport.py:165` `yield response` -> `finally` (`:166`): the ledger task is created (`:169`), then `await response.aclose()` (`:171`). If that raises `httpx.RequestError`, it **replaces** the `CancelledError`. `:173-174` still runs; the cancel was already delivered, so nothing raises again.
4. `gateway.py:81` `except httpx.RequestError` catches it. `:82` `emitted` is False; `:84` `reason is None`, so `:86` sets `delay = 0.3`. `:92` sleeps and the loop **sends again** (a second billed call).
5. CPython `asyncio/timeouts.py:109-115`: state is EXPIRING, but `exc_type` is not `CancelledError`, so **no `TimeoutError`**.

Two more cases of the same hole: `emitted` True -> `:83` `return` ends the generator normally (cancel lost, no resend); a 500 read, then the close raises -> `delay` from `:79` stands and the call is resent.

Reachability: stub only. E2-T6 `history/attempt-4/review.md:10`: "80 real-socket cancels gave 1 call"; `:62` "keep a cancel even when the close fails (raise `CancelledError` when `asyncio.current_task().cancelling()` is set)". httpx `_models.py:1073-1076` `aclose` marks `is_closed` and awaits `self.stream.aclose()`.

### (d) Closing early and the ledger row

- `gateway.py:52` returns `AsyncIterator[GatewayEvent]`. mypy typeshed `contextlib.pyi:128-133`: `aclosing` needs `_SupportsAclose` (`def aclose(self)`), which `AsyncIterator` does not have. `pyproject.toml:55-57` mypy `strict = true`.
- `transport.py:168-169` `if response.is_success: write = self._record(...)` (`:212` `asyncio.create_task`), **before** `await response.aclose()` at `:171`; `:174` `await asyncio.wait({write}, timeout=LEDGER_WAIT_S)` **after** it. `:27-28` wait 0.1 s, write limit 5 s; `:249` `asyncio.timeout(LEDGER_WRITE_LIMIT_S)`.
- So: the row is *started* before `aclose`, and *committed* within 0.1 s after it in the normal case, but can land up to 5 s later. Nothing waits for it at `settle` time.
- `gateway.py:77` `yield event` is inside the transport context. **When the consumer receives `done`, the transport has not exited and no write exists.** It is started only when the consumer asks for the next item (`:78 return`) or closes.
- Pinned by `tests/llm_gateway/test_transport_ledger.py:361-374` (break at `done`, `aclose`, one exact row).
- E2-T7 follow-up: E2-T13 must "Drain `KongTransport._writes` before `settle` sums the ledger, and at shutdown; add a public method". E2-T11: "read the gateway stream to its end or close it (`contextlib.aclosing`) before settle".

### (e) Lifespan

Signatures:

- `transport.py:35` `def build_http_client() -> httpx.AsyncClient` (`trust_env=False`)
- `meter.py:57` `Ledger(sessionmaker: async_sessionmaker[AsyncSession])`; `app.state.db` is that (`src/db/session.py:8-20`, set at `main.py:55`)
- `transport.py:137` `KongTransport(settings, http, ledger)`
- `gateway.py:48` `LLMGateway(transport, settings)` (add `budget`)
- `retrieval/embeddings.py:115` `EmbedClient(settings: Settings, transport: KongPost, cache: EmbeddingCache)`
- `retrieval/rerank.py:103` `LunaRerankClient(transport: KongPost, settings: Settings)` (**argument order is the reverse of `EmbedClient`**)
- `retrieval/retriever.py:108` `Retriever(session, embedder, settings)`: needs a principal-scoped session, so it is built per turn, not in lifespan.
- `src/cache/valkey.py:14` `build_valkey(settings, *, socket_timeout_s: float = 0.05) -> Valkey`, connects on first use (`:15`).
- `embeddings.py:120-137` `embed()` (query path) never touches the cache; only `embed_documents` does.

Today: `main.py:66-75` builds auth, redactor, valkey, tracer; `:78` `yield`; `:80-83` tracer shutdown, `valkey.aclose()`. No `try/finally`; the DB engine is never disposed.

uvicorn 0.47.0 `server.py:280-301`: it shuts connections, waits for connections and its own `server_state.tasks`, then `await self.lifespan.shutdown()`. A task made by the route with `asyncio.create_task` is not in that set, so lifespan must wait for it. `src/entrypoint.py:70` sets no `timeout_graceful_shutdown`.

### (f) Context ids

These are structlog contextvars (`structlog.contextvars`), not module `ContextVar`s. There is no `tenant_id_var`.

| key | bound by | read by |
|---|---|---|
| `request_id` | `observability/logging.py:35-37` (`clear_contextvars()` then bind), from `:44` in `RequestContextMiddleware` | `transport.py:46` -> ledger and `X-FA-Request-Id` (`:62`); `main.py:127` |
| `tenant_id` (str) | `auth/principal.py:128-132` | `transport.py:47` -> ledger, `X-FA-Tenant-Hash` (`:60,63`) |
| `user_hash` | `principal.py:130-132` | logs only |
| `turn_id` | **nothing** | `transport.py:48` |
| `budget_month` | **nothing** | `transport.py:49` -> ledger `month` |
| `trace_sample`, `traceparent` | **nothing** in `src/` | `transport.py:58, 65` |

- The middleware binds and clears at request **start** only; it never clears on exit (`logging.py:41-48`).
- `post_json` callers (embed, rerank) pass no ids, so all come from context. `stream` gets `request_id`, `tenant_id`, `turn_id` from the request (`gateway.py:69-71`) but **not `month`**.
- `transport.py:157-158` ids are read at stream open. `:257-259` `UUID(str(...))`, `date.fromisoformat(str(month))`: a bad value drops the whole ledger row (logged only).
- **`create_task` keeps them**: CPython `asyncio/tasks.py:132` `self._context = contextvars.copy_context()`. structlog `contextvars.py:106-109` `clear_contextvars` sets `Ellipsis` in the current context only, so neither the end of the request nor the next request changes the task's copy.
- FastAPI `dependencies/utils.py:677-678` awaits an async dependency directly (`solved = await call(...)`), so `get_principal`'s bind is visible in the route and in a task the route creates.

### Import rules

- `tests/unit/test_import_rules.py:3-4`: "Nothing imports `src.api` except `src/main.py` (and `api` itself). `llm_gateway` and `retrieval` import neither `chat_pipeline` nor each other's internals (only `interfaces` or `types`)." Enforced at `:38-49`; relative and `TYPE_CHECKING` imports count.
- Arch `deep-dive/17-frontend.md:57`: the same rule, "ASSUMPTION for the exact list".
- `tests/test_import_boundary.py:14-17`: only `src/config.py` and `src/llm_gateway/transport.py` may contain the text `kong_llm_base_url` (a comment counts too).
- So: `budget.py` may import `src.config` and `src.llm_gateway.*`, never `chat_pipeline`, `api` or `retrieval` internals. `chat_pipeline` may import anything but `src.api` (put SSE types in `chat_pipeline`). `api` may import `chat_pipeline`; only `main.py` imports `api`.

## For the plan

### (a) `src/llm_gateway/budget.py` (new)

```python
# ASSUMPTION (ticket E2-T11): the input size and rerank cost of a worst-case turn.
TURN_INPUT_TOKENS = 6100
RERANK_COST_USD = Decimal("0.0011")

@dataclass(frozen=True)
class Reservation:
    month: date  # first day of the UTC month

class Budget(Protocol):
    async def reserve(self, tenant_id: UUID, turn_id: UUID, amount_usd: Decimal) -> Reservation | None: ...
    async def top_up(self, tenant_id: UUID, turn_id: UUID, amount_usd: Decimal) -> bool: ...
    async def settle(self, tenant_id: UUID, turn_id: UUID) -> None: ...

class AlwaysAllowBudget:  # reserve -> Reservation(datetime.now(UTC).date().replace(day=1)); top_up -> True; settle -> None
    ...

def turn_amount_usd(settings: Settings) -> Decimal:
    return cost_usd("openai", settings.answer_model, TURN_INPUT_TOKENS, 0, TURN_INPUT_TOKENS,
                    settings.answer_max_completion_tokens) + RERANK_COST_USD
```

- Trap: argument 4 is *cached*, argument 5 is *cache write*. Swapped, the input is priced at 0.05 and not 1.25.
- The pipeline must set `GatewayRequest.max_completion_tokens=settings.answer_max_completion_tokens` (the type default is a literal 1200).
- Test: new `tests/llm_gateway/test_budget.py::test_turn_amount_and_always_allow` (`== Decimal("0.014725")`; month is day 1; top_up True).

### (b) `gateway.py`

- `def __init__(self, transport: KongTransport, settings: Settings, budget: Budget) -> None` -> `self._budget`. Required, no default: a default would let the real budget of E2-T13 be left out unnoticed (mypy catches a missing argument).
- Replace `:87-92`:

```python
if delay is not None and retries and await self._top_up(request, body):
    retries -= 1
    await asyncio.sleep(delay)
    continue
log.warning("llm_call_failed", role=request.role, reason=reason)
yield ErrorEvent(code="UNAVAILABLE")
return
```

- `_top_up(request, body) -> bool`:
  - `size = len(json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode())`, `tokens = (size + 2) // 3`
  - `amount = cost_usd("openai", request.model, tokens, 0, tokens, request.max_completion_tokens)`
  - `try: return await self._budget.top_up(request.tenant_id, request.turn_id, amount)`
  - `except Exception as exc:` log `budget_top_up_failed` with `error=type(exc).__name__`, return False. No reservation, no paid call. `CancelledError` is not an `Exception`, so it passes.
- Refused or raised: same end as a failed retry, `error UNAVAILABLE`. `top_up` is not called for aux/offline or a non-retryable status.
- Optional: share one `(n + 2) // 3` helper with `transport.py:234` so the two cannot drift. Comment it `shortcut:` as there.

**Constructors of `LLMGateway`** (all break; add `AlwaysAllowBudget()` or a fake):

| place | note |
|---|---|
| `tests/llm_gateway/support.py:257` `gateway_over` | give it a `budget: Budget | None = None` parameter; most gateway tests go through it |
| `tests/llm_gateway/test_retry.py:189` | breaks |
| `tests/llm_gateway/test_cassettes.py:94` | breaks |
| `tests/llm_gateway/test_transport_ledger.py:141` | breaks |
| `tests/llm_gateway/test_transport_ledger.py:179` | breaks |
| `tests/integration/test_llm_gateway_stub_kong.py:42` | breaks; the test count does not change |

`src/`: none today (main.py gets the first one). `backend/scripts/`: none (they import only config, model_lifecycle, gate, interfaces, cells).

**Constructors of `KongTransport`** (none break, signature unchanged): `support.py:257`; `test_retry.py:189`; `test_cassettes.py:93`; `test_transport_ledger.py:137,149,178,199,227,257,456,524,537`; `test_trace_headers.py:53`; `test_payload.py:172`; `unit/test_embed.py:80,133`; `unit/test_rerank.py:84,166`; `integration/test_embedding_cache_s3.py:48`; `integration/test_generations.py:382`; `integration/test_llm_gateway_stub_kong.py:42`; `integration/test_rerank_stub_kong.py:45`.

Test (ticket name): new `tests/llm_gateway/test_retry_top_up.py::test_retry_needs_top_up`: 500 + False -> 1 call, `[error UNAVAILABLE]`; 500 + True -> 2 calls, exactly one `top_up` with `(tenant_id, turn_id, amount)`; `top_up` raising -> 1 call. Amount expected from `sent.content`: `n = (len+2)//3`, `(n*Decimal("1.25") + 1200*Decimal("5.00")).scaleb(-6)`.

### (c) Fix: `gateway.py`, first lines inside `:81`

```python
except httpx.RequestError as exc:
    task = asyncio.current_task()
    if task is not None and task.cancelling():
        raise asyncio.CancelledError from None  # a failing close replaced the caller's cancel
```

- Before `if emitted`, so it covers all three cases. `asyncio.timeout` then turns it into `TimeoutError`.
- A fresh turn task has `cancelling() == 0`, and `asyncio.timeout` un-cancels what it handles, so there is no false positive unless our own code swallows a `CancelledError`. Do not write such code in the pipeline.
- Not covered: `_events` `:138-141` with a token already seen turns a `RequestError` into `error UPSTREAM_INTERRUPTED`. That needs the *read's* cancel cleanup to raise. The pipeline can close it with `deadline.expired()` (`timeouts.py:73-75`) after the loop.

Test: add to `tests/llm_gateway/test_retry.py::test_cancel_survives_a_failing_close`, parametrized `cancel` / `deadline`:

- stream class: `__aiter__` yields `chunk({"content": HEAD})` (a token, no event yet), sets `reading`, then `await asyncio.Event().wait()`; `aclose` raises `httpx.ReadError`.
- handler: call 1 returns `httpx.Response(200, headers=HEADERS, stream=...)`, later calls return `ok()`; count calls.
- consume `collect(...)` in a task; `await reading.wait()`; then `task.cancel()` (expect `CancelledError`), or `deadline.reschedule(loop.time())` on an `asyncio.timeout(None)` entered inside the task (expect `TimeoutError`). Assert `calls == 1`. No sleeps decide the order. Without the fix: 2 calls and a full answer.

### (d) Retype and use

- `gateway.py:7` import `AsyncGenerator`; `:52` `-> AsyncGenerator[GatewayEvent, None]`. `_events` and `KongTransport.stream` need no change (closing the outer generator runs the transport's `finally`; the response closes at once).
- Any gateway Protocol or fake in `chat_pipeline` must return `AsyncGenerator` too.
- Pipeline order:

```python
try:
    async with asyncio.timeout(settings.turn_deadline_s) as deadline:
        async with contextlib.aclosing(gateway.stream(request)) as events:
            async for event in events: ...   # never break on `done` without aclosing
finally:
    await budget.settle(tenant_id, turn_id)  # outside the timeout, after the stream is closed
```

- With `AlwaysAllowBudget` the late row does not matter. E2-T13 owns the drain of `_writes`; do not add it here.
- `test_retry.py:163` and `test_transport_ledger.py:371` carry `# type: ignore[attr-defined]` on `aclose`; it can go (mypy runs on `src/` only, so nothing fails).
- Test: `tests/llm_gateway/test_transport_ledger.py::test_aclosing_writes_the_row_before_exit` (FakeLedger, `aclosing`, break at `done`, assert `response.is_closed` and one row after the block).

### (e) `main.py`, after `:75`

```python
app.state.turns = set()          # no annotation: mypy refuses one on a non-self attribute
async with build_http_client() as http:
    transport = KongTransport(settings, http, Ledger(app.state.db))
    app.state.budget = AlwaysAllowBudget()
    app.state.gateway = LLMGateway(transport, settings, app.state.budget)
    # The query path never reads or writes the cache; only ingest does.
    app.state.embedder = EmbedClient(settings, transport, InMemoryEmbeddingCache())
    app.state.reranker = LunaRerankClient(transport, settings)
    log.info("app_startup_complete")
    yield
    if app.state.turns:
        _, pending = await asyncio.wait(set(app.state.turns), timeout=settings.turn_deadline_s)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
# then: tracer.shutdown(), the blocking valkey client, app.state.valkey.aclose()
```

- Close order: turn tasks, then http, tracer, both Valkey clients. The DB is not closed today.
- The route adds each turn task to `app.state.turns` with `add_done_callback(app.state.turns.discard)` (this also holds the strong reference).
- Half-way failure: everything that can raise (cell check, `_check_db_role`, settings, redactor) runs before the client is built; the constructors do no I/O. A failure in there leaves nothing of ours open, and `async with` closes `http` if anything is thrown into the generator.
- `settings.turn_deadline_s` does not exist yet (`config.py`); the ticket adds it.
- Do **not** add `engine.dispose()` without fixing tests: `test_lifespan.py:15`, `test_tracing.py:413,431`, `unit/test_cell_directory.py:35` pass a `MagicMock` as the sessionmaker (not awaitable), `test_probes.py:300` a `StubFactory`.
- Pending ledger writes at shutdown are not drained (E2-T13).

**Callers of `lifespan`:**

| place | breaks? |
|---|---|
| `src/main.py:104` `FastAPI(lifespan=lifespan)` | no |
| `tests/test_lifespan.py:18` | **yes, if lifespan also builds the XREAD client**: `:30` `build.assert_called_once()` and `:31` `client.mock_calls == [call.aclose()]`. Use `side_effect=[client, blocking]` and assert both closed |
| `tests/test_tracing.py:417, 435` | no |
| `tests/test_probes.py:303` | no |
| `tests/unit/test_cell_directory.py:38` | no |
| `tests/integration/test_rls_roles.py:166, 170` | no |

`create_app()` without lifespan (`test_probes.py:95,197,217,297`, `test_probes_integration.py:33`, `test_principal.py:74`, `test_cognito_jwt.py:416,469`, `test_cell_directory.py:93`) is unaffected: the new state exists only for the chat routes. `backend/scripts/` never uses lifespan.

Tests: `tests/test_lifespan.py::test_lifespan_builds_the_model_clients_and_closes_http` (patch `src.main.build_http_client`; `app.state.gateway/embedder/reranker` set; client `is_closed` after). Shutdown wait: ticket's `tests/integration/test_chat.py::test_shutdown_waits_for_turns`.

### (f) Binding

- Inside the turn task, right after `reserve` and **before** any `create_task` for cache or retrieval and any model call:
  `structlog.contextvars.bind_contextvars(tenant_id=str(principal.tenant_id), turn_id=str(turn_id), budget_month=reservation.month.isoformat())`.
- Bind `tenant_id` there even though `get_principal` did: the pipeline is also called without the dependency. `request_id` comes from the copied context; do not clear it.
- Bind strings, not UUIDs (they also go into the JSON log lines).
- Refused reservation: there is no month; leave `budget_month` unbound (no paid call follows).
- A bind made in the parent after `create_task` is not seen by the task, and a bind in the task does not reach the parent.
- Test (follow-up `E2-T15-bind-ids-before-rerank.md` asks for it): `tests/chat_pipeline/test_budget_calls.py::test_ids_on_rerank_request`: a rerank request carries `X-FA-Request-Id` and `X-FA-Tenant-Hash`, and its ledger row has `turn_id` and `month`.

## Decisions

- `budget` is a required constructor argument.
- A raising `top_up` counts as a refusal (fail closed).
- Top-up size uses the ledger's own bytes/3 estimate of the body actually sent; output at `request.max_completion_tokens`; all input at cache-write price.
- The turn amount and its two constants live in `budget.py`, not in `Settings` (they are the ticket's assumptions, and E2-T13 is the one that changes budget code).
- The cancel guard uses plain `cancelling()`, as the E2-T6 review proposed.
- `InMemoryEmbeddingCache` in the api (never written by the query path); `S3EmbeddingCache` raises without `PERSIST_BUCKET`.

## Unverified

- The lost cancel is reproduced by the E2-T6 review's stub only; it was not re-run here. No code was run for this research (no shell): the amount, the traces and the proposed tests are from reading.
- That mypy accepts the proposed code, and that a `raise ... from None` inside the generator behaves under `anyio` cancel scopes as under `task.cancel()`.
- `git log` of the worktree was not checked; line numbers are those of the files as read.
- Container stop grace: `docker-compose.yml` sets no `stop_grace_period`; the runtime's default against a 60 s turn was not checked (compose/ECS, not this part).
- Adjacent, not fixed here: `EmbedClient._request` (`embeddings.py:183-184`) retries on `TransportError`, and httpx `_client.py:1641-1642` closes on `BaseException`, so the same stub-only shape could swallow the 350 ms cancel there. `rerank.py:145` has the same shape without a retry.
- E2-T16 owns the client-controlled `X-Request-Id` (`logging.py:42`), which reaches the ledger.
