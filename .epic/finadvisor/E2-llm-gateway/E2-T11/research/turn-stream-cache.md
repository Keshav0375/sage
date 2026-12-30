# E2-T11 How do the turn task, Valkey turn stream, resume, replay, answer cache and shutdown fit together?

Path keys: `W` = `context/.runtime/sde/worktrees/E2-T11/backend`. `V` = `/Users/keshav/Projects/FinAdvisor/backend/.venv/lib/python3.12/site-packages` (its dist-info matches `W/poetry.lock`: valkey 6.2.0, uvicorn 0.47.0, SQLAlchemy 2.0.49, fastapi 0.136.1, starlette 1.11.2). `TK` = the ticket file.

## Answer

One `asyncio` task per turn produces events. For each released event it does `queue.put_nowait` (live client), then `XADD` (resume). The POST response only drains the queue, so a disconnect cannot touch the task. Resume reads the seq 0 row, then the stream, and falls back to a rebuild from Postgres. Fixed numbers: heartbeat 10 s, silence 30 s, **XREAD BLOCK 12000 ms, stream-client socket timeout 15 s**. Do not set `timeout_graceful_shutdown`; drain the turn tasks in lifespan.

### (a) `src/cache/valkey.py`

`def build_valkey(settings: Settings, *, socket_timeout_s: float = 0.05) -> Valkey` (`W/src/cache/valkey.py:14`).
- `socket_connect_timeout=0.05` (`:11,26`), `socket_timeout=socket_timeout_s` (`:27`), `retry=Retry(NoBackoff(), 0)` (`:28`), `ssl_check_hostname=True` for `rediss://` (`:21-23`). No ping at build.
- `valkey.exceptions.ConnectionError` and `TimeoutError` subclass `ValkeyError` (`V/valkey/exceptions.py:4,8,12`). They are **not** subclasses of the builtin `ConnectionError`/`TimeoutError`, so `except TimeoutError` does not catch a Valkey timeout. Also `ResponseError`, `DataError`, `MaxConnectionsError` are `ValkeyError`. Not `ValkeyError`: `ChildDeadlockedError` (`:97`), `ValkeyClusterException` (`:112`, cluster only).
- Design: the stream code catches `Exception` (as `answer_cache.py:122,155`), logs `operation` and `type(exc).__name__` only. `CancelledError` is not an `Exception`, so it passes.
- Test: `test_turn_stream.py::test_entries_gap_and_replay` (Valkey raises), `test_chat.py::test_valkey_stopped`.

### (b) The XREAD client

- Second client in lifespan: `app.state.valkey_stream = build_valkey(settings, socket_timeout_s=STREAM_SOCKET_TIMEOUT_S)`; close with `await app.state.valkey_stream.aclose()` after the turns drain. `aclose` also disconnects the pool of a `from_url` client (`V/valkey/asyncio/client.py:589-605`).
- Constants in `turn_stream.py`: `HEARTBEAT_S = 10.0`, `SILENCE_S = 30.0`, `BLOCK_MS = 12_000`, `STREAM_SOCKET_TIMEOUT_S = 15.0`, `TTL_S = 600`.
- Why: the socket timeout bounds the whole reply read (`V/valkey/asyncio/connection.py:569,581-601`), server wait included. BLOCK equal to it raises `TimeoutError` (measured, `E2-T10/review.md:48`). 12 s leaves 3 s margin below 15 s. 12 s is above the 10 s heartbeat, so a live producer returns something inside one block. The 30 s rule is measured by the reader's own clock: each call uses `block = max(1, min(BLOCK_MS, int((silence_deadline - clock()) * 1000)))`, and any entry resets `silence_deadline = clock() + 30`. So death is detected at 30 s, not at a multiple of BLOCK. Three heartbeats must be lost first.
- Use the stream client only for blocking reads. Non-blocking reads and all writes use `app.state.valkey` (50 ms), per `TK:38`.
- Test: `test_turn_stream.py::test_entries_gap_and_replay` (fake clock, fake `xread` that records `block`). `W/tests/test_lifespan.py:25-31` must change: two `build_valkey` calls, two `aclose`.

### (c) `turn_stream.py`

```python
def stream_key(tenant_id: UUID, turn_id: UUID) -> str            # f"fa:turn:{tenant_id}:{turn_id}"
def parse_last_event_id(value: str | None) -> int                # re.fullmatch(r"[0-9]{1,9}") else 0
class TurnWriter:
    def __init__(self, client: Valkey, tenant_id: UUID, turn_id: UUID) -> None
    async def add(self, seq: int, event: str, data: str) -> None  # XADD {seq}-0
    async def heartbeat(self) -> None                             # XADD {last_seq}-{n}, n from 1
    async def run_heartbeats(self, sleep=asyncio.sleep) -> None
```
- **Ids.** XADD needs an id greater than every id in the stream, else it errors (https://valkey.io/commands/xadd/, read 2026-12-30). So one `asyncio.Lock` in the writer covers both events and heartbeats, and the id is computed inside it. Without the lock, two pooled connections can write out of order. `n` resets on each new event. Before the first event a heartbeat is `0-{n}` (minimum explicit id is `0-1`). Heartbeat fields must be non-empty (`V/valkey/commands/core.py:3555`): `{"event": "heartbeat", "data": "{}"}`.
- **EXPIRE: every entry**, in one MULTI: `async with client.pipeline() as pipe: pipe.xadd(key, fields, id=eid); pipe.expire(key, TTL_S); await pipe.execute()`. Reason: a single EXPIRE that times out leaves a key with no TTL, which `volatile-lru` never evicts, against "every key has a TTL" (arch 04 4.13 table). `E2-T10/review.md:49` confirms a MULTI works on this client.
- **Cursor.** XREAD returns only ids greater than the one passed (https://valkey.io/commands/xread/). Pass `f"{after}-0"` (`"0-0"` when there is no header). That returns heartbeats `{after}-n` and events from `after+1`. Then pass the last id received. Never pass the raw header: `$` or junk would change the meaning or raise, and look like Valkey down.
- **Reply shape** (RESP2): `[[key, [(b"1-0", {b"event": .., b"data": ..})]]]`, `[]` on a block timeout (`V/valkey/_parsers/helpers.py:238-247,302-305`).
- **Gap rules.** Keep `last` (highest event seq sent, starts at `after`). Sub-id `0` = event: it must be `last + 1`, else gap. Sub-id `> 0` = heartbeat: its seq `> last` means an event was lost (gap); otherwise ignore it and reset the silence timer. This also catches a stream evicted and re-created mid-turn.
- **Terminal events** are `done` and `error` only. `refusal` and `degraded` are followed by `done`.
- Test: `test_turn_stream.py::test_entries_gap_and_replay`; `test_chat.py::test_failure_replay_resume`.

### (d) Resume and replay from Postgres

Seq 0 `data` (from `TK:43`, names of the inner keys are a proposal):
```json
{"status": "done", "conversation_id": "<uuid>",
 "events": [{"seq": 1, "event": "status", "payload": {...}},
            {"seq": 5, "event": "delta", "payload": {"sentence": 0, "start": 0, "end": 41}},
            {"seq": 6, "event": "citation", "payload": {"index": 0}}]}
```
At insert: `{"status": "running"}`. `events` is written in the same transaction as the messages.

| event | rebuilt as |
|---|---|
| `meta` | stored payload whole (ids, `as_of`, flag; holds `message_id`, `conversation_id`) |
| `status` | stored payload; `deciding.facts.sources` was removed before storing (`TK:84`), so `sources` must be optional in the schema |
| `delta` | `{sentence, text: content[start:end]}`; `content = " ".join(sentences)`, offsets are Python code points |
| `citation` | `messages.citations[index]` |
| `refusal` | stored `{reason}` |
| `degraded` | stored `{reason}` |
| `done` | stored `{finish_reason, verification?}` |
| `error` | never rebuilt; synthesised (a failed or interrupted turn is not replayed) |

Reader algorithm (one function for GET resume and for a POST retry, which uses `after=0`):
1. Read seq 0 under RLS in a short session. No row: 404 (before streaming).
2. If `data.status == "running"`: blocking XREAD on the stream client. Else: non-blocking `xread` (no `block`) on `app.state.valkey`. A missing or expired stream would otherwise block the full 30 s for a finished turn.
3. Forward entries. Stop at `done` or `error`.
4. Fall back on: exception, gap, 30 s silence, or (finished turn) an empty read before a terminal event.
5. Fallback: **re-read** seq 0. `status == "done"`: select the assistant message and send rebuilt events with `seq > last` (not only `> after`, so nothing is sent twice). Otherwise send `error {code: UPSTREAM_INTERRUPTED, retryable: true}` with **id `last + 1`** (the SPA ignores ids not greater than the last one, arch 17 `:126`). Postgres failing here: `error UNAVAILABLE`.

End states:

| Turn state | seq 0 status / message | Stream present | Stream gone, Valkey down, or gap |
|---|---|---|---|
| complete (incl. partial, passages only) | done / complete | events `> after` through `done` | rebuilt events `> last`, through `done` |
| refused | done / refused | through `refusal`, `done` | same, rebuilt |
| interrupted by the api | failed / interrupted | events `> after`, then the live `error` code | `error UPSTREAM_INTERRUPTED` retryable |
| failed | failed / failed | events `> after`, then the live `error` code | `error UPSTREAM_INTERRUPTED` retryable |
| interrupted by the worker (E4-T7) | interrupted / none | released events, no terminal, then fallback | `error UPSTREAM_INTERRUPTED` retryable |
| running, producer alive | running / none | block; live events | Valkey down or gap: `error` at once, retryable (turn goes on) |
| running, producer dead | running / none | released events, 30 s silence, `error` | `error` |
| Valkey down | any | n/a | done: rebuild; else `error` |
| gap | any | stop forwarding | done: rebuild `> last`; else `error`, never `done` |
| `after` at or past the terminal seq, finished | done | nothing | nothing (empty stream, ends) |

- `meta.message_id` for replay comes from the stored `meta` payload. Select the message by `tenant_id, turn_id, role='assistant'`. There is no `(tenant_id, turn_id)` index (`W/migrations/versions/0002_v3_schema.py:158-176`); the PK prefix serves it.
- Do not use `get_principal_session` for these reads: it keeps one session open for the request (`W/src/auth/principal.py:155-161`). Use `async with app.state.db() as s: scope_session(s, principal)` blocks (`:139,152`).
- Test: `test_failure_replay_resume`, `test_valkey_stopped`, `test_foreign_resume_404`, `test_meta_message_id`. For the failed turn, `Last-Event-ID: 3` returns seq > 3 only because the stream still exists; from Postgres it is just the error.

### (e) The turn task

```python
events: asyncio.Queue[SseEvent | None] = asyncio.Queue()           # unbounded
task = asyncio.create_task(run_turn(turn))
app.state.turns.add(task); task.add_done_callback(app.state.turns.discard)

async def emit(event, payload):                                     # in Turn
    seq += 1; queue.put_nowait(...); await writer.add(seq, event, json)

async def run_turn(turn):                                           # never raises an Exception
    beat = asyncio.create_task(turn.writer.run_heartbeats())
    try:
        try:
            async with asyncio.timeout(settings.turn_deadline_s) as deadline:
                await stages(turn)
        except Exception as exc:   # class name only; if deadline.expired(): UPSTREAM_INTERRUPTED
            await turn.emit("error", ...)
    finally:
        # each step in its own try that logs the class only
        await turn.save()            # one retry
        await budget.settle(tenant_id, turn_id)
        beat.cancel(); turn.queue.put_nowait(None)                  # sentinel last
```
- **Reader gone:** the producer never blocks. `maxsize <= 0` means infinite (https://docs.python.org/3.12/library/asyncio-queue.html). Memory is at most one turn's events, freed with the task. Do not use a bounded queue.
- **Client side:** `while (e := await queue.get()) is not None: yield e`. Never `await task` there: cancelling the awaiting coroutine cancels the awaited task (https://docs.python.org/3.12/library/asyncio-task.html).
- **Strong reference:** "The event loop only keeps weak references to tasks" (same page). Same pattern as `W/src/llm_gateway/transport.py:141-142,213-214`.
- **Exceptions:** an exception left in a task is logged by asyncio with its message, which can hold question text. So every step in `run_turn` catches.
- **Deadline:** `asyncio.timeout` turns the cancel into `TimeoutError` outside the block; test `deadline.expired()`, not the exception type, because cleanup code can replace the `CancelledError`. Emit the error outside the block.
- **Known hole** (`E2-T6-notes-for-later-tickets.md:16`): `W/src/llm_gateway/gateway.py:81-92` can swallow a cancel when `aclose` raises a `RequestError`, then retry past the deadline. Fix in `gateway.py` (already in the ticket's change list), before `retries -= 1`: `if (t := asyncio.current_task()) and t.cancelling(): raise asyncio.CancelledError`.
- **Gateway stream:** wrap in `contextlib.aclosing` so the response closes before settle (`E2-T7-notes...:11`).
- **Contextvars:** bind `request_id`, `tenant_id`, `turn_id`, `budget_month` inside the task, before retrieval (`E2-T15-bind-ids-before-rerank.md`).
- Create the task in the pre-stream part of the route, after seq 0 is committed, so a client that leaves at once cannot prevent it.
- Test: `test_turn_limits.py::test_deadline_and_no_held_connection`, `test_budget_calls.py::test_reserve_and_settle`.

### (f) Shutdown

- **Today** (`W/src/main.py:80-83`): tracer shutdown, `app.state.valkey.aclose()`. The DB engine is not disposed.
- **It can be:** `app.state.db` is an `async_sessionmaker` with the engine in `.kw["bind"]` (`W/src/db/session.py:20`; used at `W/tests/integration/test_principal.py:77`).
- **entrypoint.py sets no `timeout_graceful_shutdown`** (`W/src/entrypoint.py:70`). uvicorn then waits without limit for connections and request tasks, and only then runs lifespan shutdown (`V/uvicorn/server.py:271-301`). An open stream is not cut; `shutdown()` only turns keep-alive off (`V/uvicorn/protocols/http/httptools_impl.py:348-355`). Turn tasks are not uvicorn request tasks, so a turn whose client left is protected only by the lifespan drain.
- If it were set: request tasks are cancelled after it (`server.py:296-297`), turn tasks are not. Keep it unset; `W/tests/test_entrypoint.py:45` pins the exact kwargs.
- After lifespan shutdown uvicorn re-raises SIGTERM (`server.py:329-339`), so anything not awaited in lifespan can be killed without its `finally`.

```python
    yield
    if app.state.turns:
        await asyncio.wait(app.state.turns)      # each bounded by its own deadline
    if app.state.tracer is not None: app.state.tracer.shutdown()
    await dispose_engine(app.state.db)           # new, src/db/session.py
    await app.state.valkey_stream.aclose()
    await app.state.valkey.aclose()
    await app.state.http.aclose()                # build_http_client(), transport.py:35
```
- No outer timeout on the wait: started later than every turn's own deadline, it could still cut a turn that started just before SIGTERM in its save.
- `dispose_engine`: `bind = getattr(sessions, "kw", {}).get("bind"); if isinstance(bind, AsyncEngine): await bind.dispose()`. A bare `await app.state.db.kw["bind"].dispose()` breaks five lifespan tests that patch `build_engine` with a mock or stub (`test_lifespan.py:15`, `test_tracing.py:413,431`, `test_probes.py:300`, `tests/unit/test_cell_directory.py:35`).
- Test: `test_chat.py::test_shutdown_waits_for_turns`.

### (g) Answer cache

There is **no `CacheKey` type**. Signatures (`W/src/cache/answer_cache.py`):
```python
cache_key(*, question: str, tenant: UUID, tier: int, jurisdictions: Iterable[str], acl_version: int,
          user_corpus_epoch: int, public_corpus_epoch: int, as_of: date, embed_gen: int,
          prompt_version: str, model: str) -> str                                            # :59-72
async get(client, tenant_id: UUID, key: str) -> CachedAnswer | None                          # :104
    # CachedAnswer(answer: str, citations: list[dict], source_document_ids, chunk_ids)       # :38-43
async put(client, tenant_id, key, answer: str, citations: list[dict], source_document_ids: Sequence[UUID],
          status: str, *, ttl_s: int) -> None                                                # :127-137
async refetch_cited_chunks(session, chunk_ids: Sequence[UUID], *, as_of: date)
    -> dict[UUID, CitedChunk(content, parent_id)] | None                                     # :159-161
```
- **Size limits:** none in the code. The question is hashed. The answer is bounded by `ANSWER_MAX_COMPLETION_TOKENS` 1200 (`W/src/config.py:129`); Valkey has 128 MB `volatile-lru` (`docker-compose.yml:125`); each socket operation has 50 ms.
- **`put` can raise:** `_chunk_ids` and `json.dumps` are outside its `try` (`:145-152`). Pass `model_dump(mode="json")`, and put it in its own `try` after the save, so it never turns a finished turn into an error. `put` writes only for `status == "complete"` (`:143`).
- **One read before retrieval** (RLS lets `fa_app` see its own and the public tenant, `0003_roles_rls.py:77-78,165-169`):
  `SELECT id, acl_version, corpus_epoch, active_embed_gen, llm_egress_ack FROM tenants WHERE id = ANY(:ids)` with `[principal.tenant_id, PUBLIC_TENANT_ID]` (`W/src/db/rls.py:23`).
  Epochs: own row = `user_corpus_epoch`, public row = `public_corpus_epoch`. `prompt_version = gateway.PROMPT_VERSION` (`gateway.py:27`), `model = settings.answer_model` (`config.py:123`), `ttl_s = settings.answer_cache_ttl_s` (`:196`), `tier`/`jurisdictions` from `Principal`, `question` redacted, `as_of` a `date`.
- Keep that `key` and `gen` on the turn; `get` and `put` use the same object. No re-read. `put` only if `result.embed_gen == gen` and not history, degraded, refused, partial, passages only.
- **`source_document_ids`:** the title/licence join the citations need already returns `document_id`; reuse it, one query for all passages:
  `SELECT c.id, c.document_id, d.title, d.licence_class FROM chunks c JOIN documents d ON (d.tenant_id, d.id) = (c.tenant_id, c.document_id) WHERE c.id = ANY(:ids) AND c.valid_range @> CAST(:as_of AS date) AND upper_inf(c.system_range)`; then the distinct ids of the cited chunks.
- **"A gate refusal is stored `refused`"** = the assistant `messages` row (`status='refused'`, `TK:69,93`; CHECK at `0002:165-166`). No cache row: `put` ignores every status but `complete`.
- **Hit:** `json.loads(hit.answer)` must give a list of strings, else treat as a miss (`get` only checks `str`). Then `refetch_cited_chunks`; None = miss. Then verify again and stream.
- Test: `test_chat.py::test_cache_key_and_sources`, `::test_no_cache_write`, `::test_cache_hit_replay`; `test_cache_rules.py::test_no_cache_write`.

### (h) Cache get and retrieval in parallel

```python
async def _retrieve():                       # owns its session; never shared
    async with db() as session:
        scope_session(session, principal)
        return await Retriever(session, embedder, settings).retrieve(principal, question, as_of)

retrieval = asyncio.create_task(_retrieve())
try:
    hit = await _lookup()                    # get, refetch in another session, verify
    result = None if hit else await retrieval
finally:
    retrieval.cancel()                       # no-op when done
    await asyncio.wait({retrieval})          # does not swallow the turn's own cancel
    if not retrieval.cancelled():
        retrieval.exception()                # marks it retrieved; never log its text
```
- Cancel only after the hit passed refetch and verify; a stale entry still needs the retrieval.
- **No leak.** `retrieve` embeds first (`W/src/retrieval/retriever.py:117-122`), so a fast hit normally cancels before any connection is checked out. If a query is running: the session close is shielded (`V/sqlalchemy/ext/asyncio/session.py:1069-1071`); a `CancelledError` in execute marks the connection (not the pool) invalid (`V/sqlalchemy/engine/base.py:2244-2257,2374-2376`) and the asyncpg connection is closed (`V/sqlalchemy/connectors/asyncio.py:397-412`). The slot is freed; the cost is one reconnect.
- Avoid `with suppress(CancelledError): await retrieval`: it can swallow the deadline cancel.
- Test: `test_cache_rules.py::test_lookup_parallel_with_embed` (get blocks, embed already started); add an assert of 0 checked-out connections after a hit.

## Evidence

Quoted lines behind the key facts (all others are cited inline above).
- `W/src/cache/valkey.py:26-28`: `socket_connect_timeout=_CONNECT_TIMEOUT_S, socket_timeout=socket_timeout_s, retry=Retry(NoBackoff(), 0),`
- `W/src/entrypoint.py:70`: `uvicorn.run("src.main:app", host=API_HOST, port=settings.port, workers=1)`
- `V/uvicorn/server.py:287-289,301`: `await asyncio.wait_for(self._wait_tasks_to_complete(), timeout=self.config.timeout_graceful_shutdown)` ... `await self.lifespan.shutdown()`
- arch 04 4.13 `:110-112`: "Client timeout 50 ms, except the blocking XREAD (15 s, longer than the heartbeat)." "The reader requires consecutive `seq`. On a gap ... It never sends `done` after a gap."
- arch 12.2 turn rules `:46`: "On SIGTERM the process waits for running turns, up to the deadline."
- arch 07 `:85`: api `stopTimeout` 120 s; "the longest turn is about 30 s (ESTIMATE)".

## For the plan

- New: `src/chat_pipeline/turn_stream.py` (names in (c)), the turn task in `pipeline.py` (e).
- Change: `src/main.py` (`app.state.http`, `app.state.valkey_stream`, `app.state.turns: set[asyncio.Task[None]]`, shutdown order (f)); `src/db/session.py` (`dispose_engine`, not in the ticket's list); `src/llm_gateway/gateway.py` (cancel check before retry); `tests/test_lifespan.py` (two Valkey clients).
- Do not change: `src/entrypoint.py`, `src/cache/valkey.py`, `src/cache/answer_cache.py`.
- Traps: builtin `TimeoutError` does not catch Valkey's; BLOCK 0 or equal to the socket timeout; XADD from two tasks without a lock; `await task` in the response; unretrieved task exception; a blocking XREAD on a finished turn; `put` raising after `done`.
- For the gateway owner: `KongTransport._writes` is not drained at shutdown (`transport.py:203-215`; `E2-T7-notes...:6` gives it to E2-T13). A few lines (`async def drain()` before dispose) would close it here.

## Decisions

Contradictions between goal, ticket, arch and code, each with the proposed choice:

| # | Conflict | Proposed decision |
|---|---|---|
| 1 | "XREAD uses 15 s" (`TK:38`, arch 4.13) reads as BLOCK and socket timeout 15 s; equal values raise | socket 15 s, BLOCK 12 s |
| 2 | Goal names `timeout_graceful_shutdown` in entrypoint.py; it is not there | leave unset; drain in lifespan |
| 3 | Goal names `CacheKey`; code has `cache_key()` only | use the function, no new type |
| 4 | "Valkey down or stream gone: replay" (`TK:42`), but XREAD BLOCK on a gone stream just waits | non-blocking read when seq 0 is not `running` |
| 5 | Replay sends `seq > Last-Event-ID` (`TK:43`); after a partial stream read that repeats events | send `seq > last sent`; synthetic error id `last + 1` |
| 6 | "Never send `done` after a gap" (`TK:40`) vs "replay the saved message" (which has `done`) | a full rebuild of `seq > last` may send its `done`; a stream `done` after a gap is never forwarded |
| 7 | `EXPIRE 600` (`TK:36`) does not say when | on every XADD, in one MULTI (TTL counts from the last entry) |
| 8 | Stored `status` payloads lack `sources` (`TK:84`), so a Postgres replay differs from the live one | accept; `sources` optional in the schema |
| 9 | Five existing tests mock `build_engine`; disposal breaks them | guarded `dispose_engine` |
| 10 | `test_shutdown`: "no longer than `TURN_DEADLINE_S`", but save and settle run after the deadline | rely on DB statement timeout; no outer timeout |
| 11 | `test_turn_limits` asks for a fake clock; `asyncio.timeout` uses the loop clock | type `turn_deadline_s` as float and set it tiny in the test; reader and heartbeat take injected `clock`/`sleep` |
| 12 | Bad `Last-Event-ID` has no error code in arch 06 | treat as 0; the client drops ids it already has |

## Unverified

- That `XREAD BLOCK` on a key that does not exist yet waits, and that `BLOCK 0` means forever: the valkey.io page read does not say it outright. The integration resume test proves the first; the `max(1, ...)` guard avoids the second.
- `Task.cancelling()` behaviour in the gateway fix was not quoted from docs; needs a test with a response whose `aclose` raises.
- Docker compose stop grace for the local `api` service (no `stop_grace_period` in `docker-compose.yml`): its default was not checked; a local `compose stop` may kill a long turn. ECS has 120 s (arch).
- A cancelled embed call on a cache hit can leave no ledger row (`transport.py:189-201` records only after a reply). Known to E2-T7 (`E2-T7-notes...:7`, owner E2-T13).
- No code or test was run; library behaviour is from reading the installed source.
