# E2-T11 How are the chat HTTP edge and its database writes built?

Paths: `W` = `context/.runtime/sde/worktrees/E2-T11`, `V` = `~/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/lib/python3.12/site-packages`. Web read 2026-12-30. Nothing was executed (no Bash).

## Answer

- **(a)** Pin `fastapi==0.168.1` (it exists). Do NOT use `fastapi.sse` `EventSourceResponse` or `sse-starlette`. Send a plain `StreamingResponse` with our own frame encoder and silence ping. Turn FastAPI's new telemetry off.
- **(b)** One custom `APIRoute` class on the chat router maps every pre-stream failure to the 06 6.1 envelope. Without it, FastAPI's default 422 echoes the question.
- **(c)** One helper, one short scoped transaction per step.
- **(d)** Every write is allowed today. **No migration 0009.**
- **(e)** Make both message ids at turn start, user id first.
- **(f)** The `turn_events` primary key settles the race, if conversation and seq 0 are in one transaction.
- **(g)** No `turn.completed` schema or topic list exists.

## Evidence

### (a) SSE library

Versions
- `W/backend/poetry.lock`: fastapi 0.136.1 (:889-890), starlette 1.11.2 (:2824-2825), sse-starlette 3.4.4 (:2801-2802), pydantic 2.13.4, uvicorn 0.47.0, opentelemetry-api 1.45.2 (:1858-1859).
- Installed in venv `…lCjtSTVp`: fastapi 0.136.1, starlette 1.11.2, sse-starlette 3.4.4 (dist-info). A second venv `…if0SgaXh` has starlette **1.0.0** (stale); run `poetry install` in the worktree after the relock.
- `W/backend/pyproject.toml:9,17`: `fastapi = ">=0.115.0"`, `sse-starlette = ">=2.0.0"`. No file in `W/backend/src` imports sse-starlette.
- 0.168.1 exists: https://pypi.org/pypi/fastapi/0.168.1/json (uploaded 2026-12-14, not yanked, `requires_python >=3.11`); tag https://github.com/fastapi/fastapi/releases/tag/0.168.1.
- Its dependencies, https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/pyproject.toml : `starlette>=1.6.0`, `anyio>=4.1.0`, `pydantic>=2.9.0`, `typing-extensions>=4.13.0`, `typing-inspection>=0.4.2`, `annotated-doc>=0.0.2`, `opentelemetry-api>=1.44.0`. The locked versions of starlette (1.11.2), anyio (4.16.0), pydantic and opentelemetry-api already satisfy these.

`fastapi/sse.py` (installed 0.136.1 has it; 0.168.1 has it)
- `V/fastapi/sse.py:20-33`: `class EventSourceResponse(StreamingResponse): media_type = "text/event-stream"`. It is only a marker; encoding and ping live in `routing.py`, and only for generator path operations (`V/fastapi/routing.py:376,496-619`).
- Framing, `sse.py:146-214`: `format_sse_event(data_str, event, id, retry, comment) -> bytes`; order comment, event, data, id, retry; LF; blank line.
- Ping, `sse.py:218,222`: `KEEPALIVE_COMMENT = b": ping\n\n"`, `_PING_INTERVAL: float = 15.0`. `routing.py:572-576`: `with anyio.fail_after(_PING_INTERVAL): data = await receive_stream.receive()` else send the comment. So it is silence-based, with no public knob and no injectable clock.
- `routing.py:61-62` imports `_PING_INTERVAL` **by name**, so patching `fastapi.sse._PING_INTERVAL` would not change it. Same import at 0.168.1 (https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/fastapi/routing.py); value still 15.0 (…/0.168.1/fastapi/sse.py).
- A generator endpoint sends status 200 before the generator body runs (`routing.py:497-619`), so it cannot answer 409/404/503 from inside the generator.
- Headers it sets, `routing.py:611-618`: `Cache-Control: no-cache`, `X-Accel-Buffering: no`.

sse-starlette
- 3.6.0 exists (https://pypi.org/pypi/sse-starlette/3.6.0/json, 2026-10-25, `starlette>=0.49.1`); latest is 5.0.1.
- Ping is a **fixed timer**, not silence-based: `while self.active: await anyio.sleep(self._ping_interval)` (`V/sse_starlette/sse.py:440-441`, 3.4.4; same in https://raw.githubusercontent.com/sysid/sse-starlette/v3.6.0/sse_starlette/sse.py).
- Default ping text is `: ping - <timestamp>` with `\r\n` (3.4.4 :260, :446). It patches `uvicorn Server.handle_exit` on import (:219-223) and by default cancels streams on SIGTERM, which fights the "wait for running turns" rule.

What the bump breaks (read, not run)
- Starlette does not move. Tests use `httpx.ASGITransport`, no `TestClient` (grep over `W`). No `.routes` iteration (the 0.137.0 breaking change: routers are no longer flattened, https://github.com/fastapi/fastapi/releases/tag/0.137.0). No `Form`, `on_event`, `root_path=` or parameter `**extra` (the other breaking changes 0.145-0.162, release notes at tag 0.168.1). `app.middleware("http")`, `BaseHTTPMiddleware` and `add_exception_handler` are still there. `tests/docker/check_image.sh:27` reads the version from the lock, so it follows.
- `route_class` + `get_route_handler` is still the documented override (https://fastapi.tiangolo.com/how-to/custom-request-and-route/).
- **New:** since 0.142.0 FastAPI emits OpenTelemetry by default, on global providers. https://fastapi.tiangolo.com/advanced/opentelemetry/ : "Exception logs include the exception's type, message, and stack trace." Settings `tracing`, `metrics`, `logs`, `operation_spans` all default `True`. That breaks "no prompt, answer or personal data in logs or traces" once any provider is global.
- `FASTAPI_OTEL_AUTO_CONFIGURE` is off unless set (0.143.0).

**Ping choice:** own encoder + `StreamingResponse`. It is the only one of the three that is silence-based, configurable by `SSE_PING_S`, testable on a fake clock, sends exactly `: ping`, serves both routes, and lets the route fail before the stream. No new dependency, no private name (D8).

### (b) Route shape

- `W/backend/src/auth/principal.py:110-112`: `async def get_principal(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> Principal`. Fields :41-49: `tenant_id, user_id, sub, role, tier, jurisdictions, home_cell`. It binds `tenant_id` (str) and `user_hash` into contextvars (:128-132) and uses the DB on a cache miss (:120-122).
- `get_principal_session` (:155-161) is a yield dependency. Do not use it on the chat route: it would live as long as the stream.
- The envelope exists only inline for auth errors, `W/backend/src/main.py:121-131`: `{"error": {"code","message","request_id","retryable"}}`, `request_id` from contextvars. No shared helper.
- `main.py:134-148` returns and logs `detail: str(exc)`; `:151-163` logs `str(exc)` with `exc_info`; `:173-183` logs `exc_info=True`. Neither 500 body is the envelope.
- No `RequestValidationError` handler in `main.py`. The default, `V/fastapi/exception_handlers.py:20-26`: `content={"detail": jsonable_encoder(exc.errors())}`. `errors()` holds `input` (see `entrypoint.py:61-66`), so **the default 422 returns the question**. It does not log it.
- Invalid JSON: `V/fastapi/routing.py:427-441` raises `RequestValidationError(body=e.doc)` (the raw body). Other parse errors: HTTPException 400 with a non-envelope body (:445-449).
- Order of errors in arch 06 6.1 (`06-interfaces-and-contracts.md:9,14,23`): "Errors are JSON ... with a stable code and a fixed message, never exception text."

Middleware
- Two `BaseHTTPMiddleware` layers (`main.py:106-107`; `observability/logging.py:40-48`). Outermost is `request_logging_middleware` (added last).
- Streaming: chunks pass through a zero-size memory stream, one by one (`V/starlette/middleware/base.py:184-198,200,242-248`). No buffering. `http_request.duration_ms` is time to headers only (`main.py:173-197`).
- Disconnect: uvicorn 0.47 reports ASGI spec 2.3 (`V/uvicorn/protocols/http/h11_impl.py:206`), so `StreamingResponse` runs `listen_for_disconnect` and cancels the body iterator (`V/starlette/responses.py:272-287`). A task made with `asyncio.create_task` is not cancelled. `send` after disconnect is silently dropped (`h11_impl.py:463-464`).
- Contextvars: `request_id` is bound before `call_next` (`logging.py:44-46`) and `tenant_id` by `get_principal`; a task created in the route copies both. Bind `turn_id` in the task. The transport reads `request_id`, `tenant_id`, `turn_id`, `budget_month` from there (`llm_gateway/transport.py:40-50`). This also meets `follow-ups/E2-T15-bind-ids-before-rerank.md`.
- An exception that escapes a streaming body reaches `ServerErrorMiddleware`, which runs the handler (logs `str(exc)`) and re-raises (`V/starlette/middleware/errors.py:165-186`). The body iterator must catch everything.
- `httpx.ASGITransport` collects the whole body before it returns (`V/httpx/_transports/asgi.py:128-187`): it cannot show pings arriving, or a client disconnect.

### (c) Sessions

- `W/backend/src/db/session.py:8-20`: `build_engine(settings) -> async_sessionmaker[AsyncSession]`; `hide_parameters=True`, `pool_size=DB_POOL_SIZE`, `max_overflow=10`, `statement_timeout`; `expire_on_commit=False`. Pool wait is SQLAlchemy's default 30 s (`V/sqlalchemy/pool/impl.py:76`).
- `main.py:55`: `app.state.db = build_engine(settings)`. Engine: `app.state.db.kw["bind"]`. **It is never disposed** (`main.py:80-83`).
- `principal.py:139-152`: `scope_session(session, principal) -> None`, an `after_begin` listener, so every transaction of the session gets `set_config(..., true)`. Without it the policies raise on the unset setting.
- Arch `12-ai-system.md:46`: "No DB connection or transaction is held during a model stream; use short transactions only."

### (d) Tables (migrations in `W/backend/migrations/versions/`)

| Table | Columns (NN = NOT NULL) | Keys | RLS for `fa_app` | Grant to `fa_app` |
|---|---|---|---|---|
| `conversations` 0002:148-157 | tenant_id NN, id NN, user_id NN, title, created_at NN now(), updated_at NN now() | PK (tenant_id,id); FK users, tenants | `conversations_app` ALL: own tenant AND own user; check also `tenant_id <> public` (0003:207-223) | SELECT, INSERT, UPDATE (0003:79-80) |
| `messages` 0002:158-176 | tenant_id NN, id NN, conversation_id NN, turn_id NN, role text NN (no CHECK), content NN, status NN CHECK `complete,refused,interrupted,failed`, model, prompt_version, citations jsonb, retrieval_chunk_ids uuid[], retrieval_degraded NN false, usage jsonb, refusal_code | PK (tenant_id,id); FK conversations. No unique on turn_id; no index on turn_id or conversation_id; no time column | `messages_app` ALL: own tenant AND `EXISTS` own conversation (0003:40-43,209) | SELECT, INSERT, UPDATE |
| `turn_events` 0002:178-189 | tenant_id NN, turn_id NN, seq int NN, user_id NN, event text NN, data jsonb NN, request_hash, expires_at NN (no default) | PK (tenant_id,turn_id,seq); FK users. No CHECK on seq or data | `turn_events_app` ALL: own tenant AND own user (0003:210) | SELECT, INSERT, UPDATE |
| `outbox` 0002:209-220 | tenant_id NN, id NN, aggregate_id NN, aggregate_seq bigint NN, event_type NN, schema_version int NN, payload jsonb NN, created_at NN now(), published_at | PK (tenant_id,id). No unique on aggregate | `outbox_app` ALL: own tenant; check also non-public (0003:217) | SELECT, INSERT, UPDATE |
| `tenants` 0002:40-49 | id PK, slug NN UNIQUE, kind NN CHECK `firm,public,eval`, home_cell NN 'use1-a', corpus_epoch NN 0, acl_version NN 0, active_embed_gen NN (default 2 after 0008:38), **llm_egress_ack boolean NN DEFAULT false** | PK id | `tenants_select`: own OR public row (0003:164-170). Filter by id | SELECT only (0003:77) |
| `users` 0002:50-59 (+ FK tenants) | tenant_id, id, idp_sub, role CHECK `advisor,compliance,admin`, tier CHECK 1-3, jurisdictions text[] CHECK ⊆ US,EU,UK; all NN | PK (tenant_id,id); UNIQUE (tenant_id,idp_sub) | `users_select_app` (own row or admin), `users_update_admin`, `users_lookup` (0004:21-25) | SELECT only |

FORCE RLS on all of them: 0003:314-316. 0005-0008 change none of these grants or policies; 0008 changes only `active_embed_gen` here.

| Write the ticket needs | Verdict | Lines / note |
|---|---|---|
| `conversations` insert, id = uuid5 | **allowed** | 0002:148-157; 0003:79,221. No version check on uuid; `title` may be NULL |
| `turn_events` seq 0 `ON CONFLICT (tenant_id,turn_id,seq) DO NOTHING RETURNING` | **allowed** | 0002:187; 0003:79,210. Must set `event` and `expires_at` |
| update seq 0 `data.status`, `data.events` | **allowed** | UPDATE grant 0003:79; policy is FOR ALL |
| `messages` two rows, one `turn_id` | **allowed** | no unique, 0002:174 |
| user row status `complete`; assistant `complete/refused/interrupted/failed` | **allowed** | CHECK 0002:165-166 |
| assistant `citations` jsonb | **allowed** | 0002:169 |
| assistant `model` NULL (passages only, gate refusal) | **allowed** | 0002:167. `content` is NN: use `''` for no text |
| one `outbox` `turn.completed` v1 | **allowed** | 0002:209-220; 0003:79,217 |
| `conversations.updated_at` | allowed, but E2-T17 owns it | E2-T17 "Each saved turn sets conversations.updated_at = now()" |
| read `tenants.llm_egress_ack` | **allowed** | SELECT 0003:77; no write needed |
| `users` | no write | |

Caveat: verdicts come from the SQL text; the integration tests below are the proof.

### (e)-(g)

- `W/backend/src/ids.py:32-42,53-58`: `new_id(cell_id) -> str` is strictly increasing in one process (`max(_last + 1, _fresh())`); `to_uuid(value) -> uuid.UUID` keeps the order.
- D7 (`decision.md`): ids by `to_uuid(new_id(settings.home_cell))`, question before answer, order by `messages.id`.
- Arch `05-data-model-and-storage.md:40`: "`seq 0` insert `ON CONFLICT DO NOTHING` enforces `Idempotency-Key` (a different hash returns 409)".
- Arch `06-interfaces-and-contracts.md:79-83`: `event_id` UUIDv7, order `(aggregate_id, aggregate_seq)`, schema per type in `schemas/events/`, "ids and hashes only".
- Grep of `W` for `turn.completed|turn_completed|schemas/events`: no hit. E4-T7 ticket line 25 creates `schemas/events/` with "one schema per event type the code emits".

## For the plan

### (a) SSE writer, `chat_pipeline/sse.py`

```python
PING = b": ping\n\n"

def encode(e: SseEvent) -> bytes:   # json.dumps default ensure_ascii: always one data line
    return f"id: {e.seq}\nevent: {e.name}\ndata: {json.dumps(e.data)}\n\n".encode()

async def sse_frames(events: AsyncIterator[SseEvent], ping_s: float,
                     sleep: Callable[[float], Awaitable[None]] = asyncio.sleep) -> AsyncGenerator[bytes, None]:
    # pending = ensure_future(anext(events, None)); loop: timer = ensure_future(sleep(ping_s));
    # asyncio.wait({pending, timer}, FIRST_COMPLETED); timer.cancel();
    # pending not done -> yield PING, keep the same pending; else yield encode() and renew it.
    # None -> return. finally: pending.cancel(). Last-resort `except Exception`: log class name, end.
```

- Never cancel `pending` for a ping. Each `anext` runs in its own task, so the source must not hold a cancel scope, `asyncio.timeout` or DB session across a `yield`. A queue reader and the XREAD reader qualify.
- Response: `StreamingResponse(sse_frames(...), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`.
- `create_app`: `FastAPI(..., telemetry={"tracing": False, "metrics": False, "logs": False, "operation_spans": False})` (`main.py:104`).
- `config.py`: `sse_ping_s: float = _env("SSE_PING_S", default=15, gt=0)`.
- `pyproject.toml`: `fastapi = "0.168.1"`, relock. `sse-starlette` (:17, mypy :68) is unused: remove it, or leave it.
- Test: `test_sse_order.py::test_order_and_ping` with a fake `sleep`; 31 s silence gives 2 pings.

### (b) Route, `api/chat.py`

```python
class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    conversation_id: uuid.UUID | None = None
    message: str = Field(min_length=1)   # validator: no "\x00"; .encode() must work
    as_of: date | None = None

router = APIRouter(prefix="/v1", route_class=ChatRoute)
# POST /chat(body, principal = Depends(get_principal),
#   idempotency_key: Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=255, pattern=r"^[\x21-\x7e]+$")])
# GET /chat/{turn_id}/events(turn_id: uuid.UUID, principal, last_event_id: Annotated[int, Header(alias="Last-Event-ID", ge=0)] = 0)
```

- 16 KB is checked in code: `len(message.encode()) > 16384` gives 413 (a pydantic `max_length` would give 422).
- `ChatRoute.get_route_handler` wraps the original handler (covers dependencies, body parsing, the handler):
  - `ApiError` -> its envelope.
  - `AuthenticationError`, `AuthUnavailableError`, `WrongCellError` -> re-raise (`main.py:110-111` already answers).
  - `RequestValidationError`, `HTTPException` -> 422 `INVALID_REQUEST`, fixed message; never read `exc.errors()` or `exc.body`.
  - `Exception` (DB errors, timeouts) -> 503 `UNAVAILABLE`, retryable; log class name, `request_id`, `turn_id` only.
- Envelope helper `error_response(status, code, message, retryable, headers=None) -> JSONResponse` in new `api/envelope.py`; make `auth_exception_handler` use it; E2-T14 reuses it. `ApiError(FinAdvisorError)` in `errors.py`.

| HTTP | code | retryable | when |
|---|---|---|---|
| 413 | `INPUT_TOO_LONG` | no | message over 16,384 bytes |
| 409 | `IDEMPOTENCY_KEY_REUSED` | no | same key, other body hash |
| 404 | `NOT_FOUND` | no | unknown or foreign conversation or turn |
| 422 | `INVALID_REQUEST` | no | bad or missing body or header |
| 503 | `UNAVAILABLE` | yes | DB failure before the stream |

- Tests: `test_chat.py::test_no_exception_text`, `::test_foreign_conversation_404`, `::test_db_down`. 413 and 422 have no named test: add `chat_pipeline/test_refusals.py::test_http_errors` with a marker word that must not appear in the body.

### (c) Transactions

```python
@asynccontextmanager
async def principal_tx(db: async_sessionmaker[AsyncSession], principal: Principal) -> AsyncIterator[AsyncSession]:
    async with db() as session:
        scope_session(session, principal)
        async with session.begin():
            yield session
```

- Steps, each its own `principal_tx`: T1 open turn (route); T2 egress ack, `current_date`, history; T3 citation and source reads (SELECT on chunks, documents, document_versions is granted); T4 save.
- Wrap T1 in `asyncio.timeout(settings.db_connect_timeout_s)`.
- Never `yield`, await the provider, or await Valkey inside the block.
- SQL through `text()`: write `CAST(:x AS jsonb)`, not `:x::jsonb`.
- Lifespan: keep `app.state.turn_tasks: set[asyncio.Task]` (strong reference, `add_done_callback(discard)`); on shutdown await them, then close Valkey, then `await app.state.db.kw["bind"].dispose()`. `tests/test_lifespan.py:15` and `tests/test_tracing.py:413,431` patch `build_engine` with `MagicMock`, which cannot be awaited: change those mocks.
- uvicorn waits for open connections first, then runs lifespan shutdown (`V/uvicorn/server.py:271-316`), so only disconnected turns are left for the lifespan.
- Test: `test_turn_limits.py::test_deadline_and_no_held_connection`, `test_chat.py::test_shutdown_waits_for_turns`.

### (d) Writes

- T1, one transaction, in this order:
  1. `INSERT turn_events (seq 0, event 'turn', data {status:'running', conversation_id, message_id}, request_hash, expires_at = now() + make_interval(secs => :ttl)) ON CONFLICT DO NOTHING RETURNING turn_id`.
  2. No row returned: `SELECT request_hash, data`; hash differs -> 409; else replay.
  3. New row and a `conversation_id` given: `SELECT 1 FROM conversations`; none -> 404. The rollback removes seq 0, so no row stays.
  4. New row, none given: insert the conversation with `uuid5(_CONVERSATION_NS, str(turn_id))`.
- T4, one transaction: both messages, seq 0 `data = data || CAST(:patch AS jsonb)` (`done` for complete/refused, `failed` for interrupted/failed; adds `events`), outbox row.
- `turn_id = uuid.uuid5(_TURN_NS, f"{tenant_id}:{user_id}:{key}")`. `request_hash` = sha256 of `ChatRequest.model_dump_json()`.
- A cache-hit assistant row must set `model = ANSWER_MODEL`; NULL marks passages only and gate refusals.
- Redactor failure: save no message rows (there is no redacted question); seq 0 `failed`.
- Strip `\x00` from model text before the insert.
- `turn_events` has no created time: `test_seq0_expires_at` must bound `expires_at - TTL` between two DB `now()` reads.
- `llm_egress_ack` defaults false: tests and the local demo must set it, else every turn is `refusal POLICY`.
- Tests: `test_new_conversation`, `test_history_rows`, `test_seq0_expires_at`, `test_turn_completed_outbox`, `test_failure_replay_resume`.

### (e) Message ids

- At turn start, with no `await` between: `user_msg = to_uuid(new_id(settings.home_cell))`, then `message_id = to_uuid(new_id(settings.home_cell))`. `meta.message_id` = the second; the user row is inserted later with the first. Both rows sort in order and pairs do not interleave.
- History (last 4 turns):

```sql
WITH t AS (SELECT turn_id FROM messages WHERE tenant_id=:t AND conversation_id=:c
           AND role='assistant' AND status='complete' AND model IS NOT NULL ORDER BY id DESC LIMIT 4)
SELECT m.role, m.content FROM messages m JOIN t USING (turn_id)
WHERE m.tenant_id=:t AND m.conversation_id=:c ORDER BY m.id
```
- "History turn" (no cache write) = this list is not empty (ASSUMPTION).
- Tests: `test_chat.py::test_meta_message_id`, `::test_history_rows`.

### (f) Race

- The loser's INSERT waits for the winner's commit, then inserts nothing; its next statement sees the row (READ COMMITTED). This is why T1 is one transaction with no other work.
- Loser and a later repeat: same hash -> resume path from seq 0; no task, no `reserve`, no gateway call. The stream may still be empty: the reader blocks (30 s rule). With Valkey down and no saved message it gives the retryable error.
- Create the turn task right after the T1 commit, only on the insert winner.
- Tests: `test_failure_replay_resume`. It does not name the concurrent case: add two `asyncio.gather` POSTs and a repeat while a fake gateway is blocked, assert one gateway call.

### (g) Outbox row

- `event_type='turn.completed'`, `schema_version=1`, `id=to_uuid(new_id(home_cell))`, `aggregate_id=turn_id`, `aggregate_seq=1`.
- `payload = {turn_id, conversation_id, message_id, question_message_id, question_sha256, answer_sha256}` (hashes of the stored, redacted text).
- Only for turns that end with `done` (ASSUMPTION).
- T11 adds no schema file; E4-T7 writes `schemas/events/turn.completed.v1.json` from these names.
- Test: `test_chat.py::test_turn_completed_outbox`.

### Interface

`async def answer(principal, request: ChatRequest, idempotency_key: str) -> AsyncIterator[SseEvent]`: a coroutine that runs T1 (so it can raise 409/404/503), starts the task and returns the iterator. An async generator cannot fail before the first frame.

## Decisions

Contradictions, each with the proposal.

| # | Contradiction | Proposed decision |
|---|---|---|
| 1 | Ticket and `11-tech-stack.md:14`: use `fastapi.sse`, alt sse-starlette 3.6. D8 and `SSE_PING_S` need a set ping; both libraries fail on it | Own encoder; keep the 0.168.1 pin; say it in the PR and fix 11-tech-stack |
| 2 | 0.168.1 telemetry is on by default and records exception messages; no text may reach traces | Switch all four off in `create_app` |
| 3 | 12.1 and ticket: `answer(principal, question, idempotency_key)` has no `conversation_id`, `as_of`, and pre-stream errors must be raised | `answer(principal, ChatRequest, key)`, awaited |
| 4 | Ticket: nothing reaches `main.py` handlers; FastAPI's default 422 echoes input; DB failure in `get_principal` gives a non-envelope 500 today, ticket wants 503 | `ChatRoute` |
| 5 | Guard is stage 1 inside the stream (`status checking`), but its errors are listed like HTTP errors | 413 before the stream; `GUARD_ERROR` as SSE `error` (not retryable) |
| 6 | 06 6.1 names no 422 code and no `Idempotency-Key` limits | `INVALID_REQUEST` (same as E2-T17); 1-255 visible ASCII (ASSUMPTION) |
| 7 | Arch 12.2 stage 13: "outbox rows (usage, audit, sampled eval)"; ticket: exactly one `turn.completed` | Ticket. E5-T12 adds `eval.sample` |
| 8 | 06 6.4: `event_id` is UUIDv7; `ids.new_id` gives ULID bits (no v7 version bits) | Use `to_uuid(new_id())` like D7: unique and time-ordered |
| 9 | Ticket: "before it closes the DB and Valkey clients"; lifespan closes no DB engine | Add `dispose()` |
| 10 | Ticket names no `turn_events.event` value (column is NOT NULL) | `'turn'` |
| 11 | D10 says FastAPI 0.136.1 has no `max_body_size`; after the bump `FastAPI(max_body_size=...)` exists (FastAPI reference docs) | Tell E2-T16; not T11 work |
| 12 | 16 KB message (T11) vs 16,384-byte whole body (E2-T16) | Keep both; after T16 the body limit hits first |
| 13 | ADR-070 lists the 15 s ping among the api middleware jobs; E2-T16 job 7 only passes it through | Ping stays in T11's writer |
| 14 | `TURN_DEADLINE_S=60`, but `docker-compose.yml` sets no `stop_grace_period` (Docker's default is shorter, about 10 s, UNVERIFIED) | Set `stop_grace_period: 70s` on `api`; ECS `stopTimeout` is E7 |

## Unverified

- No command was run: the suite on 0.168.1, `mypy` on it, the SQL on Postgres, the disconnect path through both middlewares.
- That 0.168.1 telemetry, when off, adds nothing: read from docs, not from its source. Whether Langfuse 5.1.0's global provider would export FastAPI spans was not checked.
- `ON CONFLICT DO NOTHING` waiting on an uncommitted row is PostgreSQL behaviour not re-read in its docs; the concurrent test proves it.
- Release notes between 0.137.1 and 0.168.1 were read through a summarizing fetch.
- Whether pydantic 2.13.4 accepts a lone surrogate in `message`; the validator's `.encode()` covers both cases.
