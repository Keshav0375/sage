# E2-T16 Shape and order of the plain ASGI edge middleware; uvicorn with workers > 1

Short names: WT = `context/.runtime/sde/worktrees/E2-T16/backend`, SP = `.venv/lib/python3.12/site-packages`
(of `/private/tmp/claude-501/s/498598513722/scratchpad/copy/backend`), P = `research/probe/` beside this file.
Locked and imported: fastapi 0.168.1, starlette 1.11.2, uvicorn 0.47.0, structlog 25.5.0, httptools 0.7.1
(`WT/poetry.lock:889,2804,2823,2892,1213`; `P/order_output.txt:1-2`).

The "edge" observed here is a prototype in `P/order_probe.py`, put on the real `create_app()` in place of
today's two middlewares and served by real uvicorn on 127.0.0.1. The lifespan was not run in the order
probes; auth, `answer` and the fuse settings were stand-ins.

## Answer

### Where it sits
`app.add_middleware(EdgeMiddleware)`, the only user middleware. Observed stack, outer to inner:
`ServerErrorMiddleware > ExceptionTelemetryMiddleware > AppBodyLimitMiddleware (pass-through, no
max_body_size) > Edge > ExceptionMiddleware > AsyncExitStackMiddleware > APIRouter`
(`SP/fastapi/applications.py:1072-1105`, `_body_limit.py:53-55`, `P/order_output.txt:101`).

### Order inside `__call__`
| # | Step | Reason |
|---|---|---|
| 0 | `scope["type"] != "http"`: pass through | lifespan must reach the router |
| 1 | `start = perf_counter()` | the duration covers everything |
| 2 | Replace `scope["headers"]` **in place** with the filtered list | first, so no route, handler or log sees a forged value |
| 3 | Request id: keep the client value only if canonical UUID, else uuid4 | before any refusal, so 413, 429 and 500 carry it |
| 4 | `bind_request_context(request_id=...)` (clear, then bind) | before the first log line; the clear stops leftovers |
| 5 | Wrap `send`: on `http.response.start` add `X-Request-Id` and log `http_request`; track `started` and `finished` (`more_body` false); forward each message at once | one place covers every status; nothing is buffered |
| 6 | `try:` fuse, only for `/v1/*`; refuse with `error_response(429, ...)` through the wrapped send | before the body is read and before the token check (`get_principal` is a route dependency, inside) |
| 7 | Body limit (choice owned by another part); it answers 413 itself through the wrapped send | after the fuse, so a refused request costs no read |
| 8 | `await self.app(scope, receive, send_wrapped)` | |
| 9 | `except Exception:` one `unhandled_error` line; not started: send the fixed 500 with `X-Request-Id` on the raw `send` (no `http_request` line, as today); started and not finished: send `{"type": "http.response.body", "body": b"", "more_body": False}`; **never re-raise** | one failure, one reply, one error line |

### Who answers a route exception
- Today: `request_logging_middleware` (`WT/src/main.py:223-238`). One error line, the 500 has **no**
  `X-Request-Id`, and the line has no `request_id`. `unhandled_exception_handler` is not reached.
- Today, after the response started: `unhandled_exception_handler` runs and logs `detail=str(exc)`
  (`main.py:203-209`), then uvicorn logs the traceback: 2 lines, both with the exception text.
- `add_exception_handler(Exception, ...)` is the handler of `ServerErrorMiddleware`
  (`applications.py:1066-1068`). It answers and then re-raises (`SP/starlette/middleware/errors.py:165-186`).
  So an edge that re-raises gives 3 error lines, with the exception text in two of them (observed).
- After the change (edge swallows): 1 line, 500 with `X-Request-Id`. The handler then runs only for an
  error outside the edge's `try`.
- After start: ending the body gives exactly 1 line (observed, `P/order_finish_output.txt:3`). Returning
  without ending it also makes uvicorn log `ASGI callable returned without completing response.` (2 lines)
  and drops the connection. Sending a body after the response finished raises `RuntimeError`
  (`httptools_impl.py:558-560`), hence the `finished` flag (read, not run).
- `FinAdvisorError` and `HTTPException` are still answered inside by `ExceptionMiddleware`, so they go
  through the wrapped send and get the header (from the stack order; `FinAdvisorError` not run).

### Observed on the real `create_app()` (`P/order_output.txt`)
| Check | Result |
|---|---|
| `X-Request-Id` on 200 / 413 / 429 / 500 | present on all (lines 100, 190, 217, 104) |
| bad client id: 607 chars, non-UUID, tab, braced, bad value first of two | replaced; `BADMARK` in no app log line (140-165) |
| control characters `\x00 \x01 \x0c \x1b` | uvicorn (httptools) answers 400 before the app; value not logged (145-156) |
| `: ping` before the stream ends (ping 0.4 s, read 1.5 s) | 3 pings, no EOF (115) |
| client closes the stream | response task gone within 1 s, turn task not done, finishes after release (117-122) |
| `request_id` in route, turn task, event generator, child task | equal to the sent id (120, 131) |
| client leaves mid-body while the edge reads it | task gone, no log line (`order_finish_output.txt:6-8`) |

`uuid.UUID()` alone is **not** a safe check: it also accepts no hyphens, braces, `urn:uuid:`, a space, `_`
and a trailing `\x0c` (166-173). Use `str(uuid.UUID(raw)) == raw.lower()` and keep `raw`, so an
upper-case UUID comes back unchanged.

### `log_ids`, duration, path
- `log_ids` set through `request.state` is readable as `scope.get("state", {}).get("log_ids", {})`, when
  the edge keeps the same scope dict. A copy (`{**scope, "headers": ...}`) lost it where the server gives
  no `scope["state"]` (`httpx.ASGITransport`, lines 410-421). Read it lazily, after the app ran or at
  response start.
- `tenant_id` and `user_hash` bound in `get_principal` are now also visible in the edge through contextvars
  (line 118). The comment at `WT/src/auth/principal.py:126-127` becomes wrong.
- Duration: keep today's (log at `http.response.start`). For an open stream, today's line appeared at once
  with 3.5 ms; the time at app return was 1502.7 ms (86-88, 118). Logging at the start keeps the meaning,
  shows a stream when it opens and survives a killed process.
- Today's `http_request` line has no `request_id` (line 6); the new one has it.
- Path: keep it raw (`scope["path"]`). The ticket says keep today's line, and the field whitelist is E7-T18
  (ticket line 39). Known risk: text in place of `turn_id` is logged. uvicorn's own access log also writes
  path and client address (seen in `workers_output.txt:66`); same owner.

### Header strip
```python
DROP = {b"x-user-id", b"x-tenant-id", b"x-forwarded-user", b"traceparent"}
def dropped(name: bytes) -> bool:
    n = name.lower().replace(b"_", b"-")
    return n in DROP or n.startswith(b"x-fa-")
scope["headers"] = [(k, v) for k, v in scope["headers"] if not dropped(k)]
```
Letter case: compare lower-cased. Repeated headers: the comprehension drops every one. Underscore:
`x_user_id` is another header name that no code reads; folding it costs nothing and was removed. Observed:
of 9 forged headers only the control `X-Extra` reached the route (line 130).

**No inbound header reaches `/llm`:**
- `WT/src/llm_gateway/transport.py:282-291` sends only `_trace_headers(...)` plus `apikey`;
  `:35-37` `trust_env=False`.
- `transport.py:53-74` sets `X-FA-Trace-Sample`, `X-FA-Request-Id`, `X-FA-Tenant-Hash`,
  `X-FA-Prompt-Version` and `traceparent`, all from ids and contextvars.
- Contextvar binders: `observability/logging.py:37` (request_id), `auth/principal.py:132` (tenant, user
  hash), `chat_pipeline/pipeline.py:349,457` (tenant, turn, month). Nobody binds `traceparent` or
  `trace_sample`; grep of `src` for `Instrumentor|instrument(|propagat|traceparent` finds no instrumentation.
- The only `request.headers` read in `src` is `logging.py:42`.
- One inbound value does reach Kong, on purpose: the UUID-checked `X-Request-Id`, as `X-FA-Request-Id`.
  Observed `/llm` headers hold it and no forged value (132-133).

### Fuse
- Counters on the middleware instance (`self.minute`, `self.counts`). Starlette builds one stack per app on
  its first call (`applications.py:94-95`), so two apps do not share: observed (277).
- Settings: read `scope["app"].state.settings` **per request, inside the `/v1/` branch**. `__init__` runs on
  the first ASGI call, before the lifespan body sets them. Probes and `/stub` tests then need no settings.
  A `/v1/` test without the lifespan must set `app.state.settings` (as `WT/tests/unit/test_chat_route.py:38`).
- Clock: `from time import monotonic` in `edge.py`, called as `monotonic()`; a test does
  `monkeypatch.setattr("src.api.edge.monotonic", lambda: 615.0)` (same pattern as
  `tests/unit/test_rate_limit.py:59`). Do not patch `time.monotonic`: the event loop uses it.
  Window `int(monotonic()) // 60`; `Retry-After = 60 - now % 60`.
- Groups: `POST` and path `== "/v1/chat"`; `GET` and `fullmatch(r"/v1/chat/[^/]+/events")`; else any path
  starting `/v1/`. No other special case is needed (observed, 241-266):

| Request | Group | Reply |
|---|---|---|
| `POST /v1/chat/` | other | 307; the followed POST counts as chat |
| `HEAD .../events` | other | 405 |
| `OPTIONS /v1/chat`, `GET /v1/chat`, `GET .../events/` | other | counted |
| `POST /v1/%63hat` | chat (`scope["path"]` is decoded, as routing sees it) | counted |
| `//v1/chat`, `/v1`, `/healthz`, `/readyz` | not counted | |

- Limit per process `max(1, per_task // settings.api_workers)`. Observed with 6 and 2: the 4th chat got 429
  with `Retry-After: 45`, also with no token; resume and other passed; five `/healthz` passed; next minute
  passed (202-270). A request refused with 413 is counted too.

### Workers (`P/workers_output.txt`)
`run_api` passes today: `"src.main:app"`, `host`, `port`, `workers=1` (`WT/src/entrypoint.py:69-71`). With
one worker uvicorn serves in the same process; with more, the parent binds the socket and spawns
(`SP/uvicorn/main.py:616-620`).

| Question | Observed |
|---|---|
| `workers=2`, real `src.main:app` | parent + 2 spawned workers (+ Python's resource tracker); two `db_pool_initialized`, two `app_startup_complete`, both JSON, so each ran its lifespan and `configure_logging` (lines 4-25) |
| SIGTERM to parent | it sends SIGTERM to all workers at once, then `join()`s each with no limit (`multiprocess.py:129-135,156-157,94-96`). Exit 0, both lifespans shut down (28-44) |
| worker in a 73 s shutdown wait | not killed: alive at 70 s, parent exited 0 after 73.53 s; waits run side by side (46-85). The 5 s healthcheck does not run while exiting (`multiprocess.py:163-165`) |
| idle keep-alive connection at shutdown | closed at once, shutdown not delayed (66-74) |
| a worker is SIGKILLed or SIGTERMed alone | parent logs `Child process [pid] died` and starts a new one (87-119) |
| **every worker refuses to start** | parent never exits, restarts for ever: 45 starts in 12 s; real app with unknown `HOME_CELL`, 57 refusals in 20 s (121-148). With `workers=1` the process exits 3 (`main.py:627-628`, read, not run) |
| app object instead of import string | warning, exit 1 (150-152; `main.py:604-607`) |
| `timeout_keep_alive=305` | reaches the workers: a connection idle 8 s is reused; with the default 5 s it is closed (154-156) |
| help text "one uvicorn process" (`entrypoint.py:35`) | wrong when `API_WORKERS > 1`; `README.md:142` says it too |

**Log lines break with 2 processes.** `backend/Dockerfile:62` sets `PYTHONUNBUFFERED=1`, and structlog's
`PrintLogger` uses `print()` (`SP/structlog/_output.py:110`), which writes text and newline apart. Seen in
the worker run (`workers_output.txt:14`, two JSON objects glued). Load probe, two processes into one pipe,
3 runs: `PrintLoggerFactory` 4,596 to 7,492 of 10,000 lines not one JSON object; `WriteLoggerFactory` 0
(`P/workers_log_output.txt`). macOS, short lines.

## Evidence
- Scripts: `P/order_probe.py`, `P/order_finish_probe.py`, `P/workers_probe.py`, `P/workers_log_probe.py`
  (how to run: `P/order_run.md`). Raw output: `P/order_output.txt`, `P/order_finish_output.txt`,
  `P/workers_output.txt`, `P/workers_log_output.txt`.
- `SP/starlette/responses.py:272-287`: for ASGI spec below 2.4 (uvicorn here) the stream runs
  `listen_for_disconnect(receive)` beside the sender; that is why `receive` must stay truthful.
- `SP/uvicorn/server.py:271-319`: on shutdown uvicorn waits for open connections before the lifespan
  shutdown.

## For the plan
- New `WT/src/api/edge.py` as above. `error_response` (`src/api/envelope.py:9-22`) takes `request_id` from
  the contextvars, so step 4 must come before any refusal.
- `WT/src/main.py`: `add_middleware(EdgeMiddleware)` replaces lines 161-162; drop `request_logging_middleware`
  and the imports it leaves unused (`time`, `Callable`, `Coroutine`, `Response`, `RequestContextMiddleware`).
- `WT/src/observability/logging.py`: drop `RequestContextMiddleware`; change line 30 to
  `structlog.WriteLoggerFactory()`. Trap: `WriteLogger` takes `sys.stdout` when the logger is made
  (`_output.py:160`), `PrintLogger` the one from import (`:56`), and loggers are cached: run the whole unit
  suite (`capsys` in `tests/test_logging.py:26-47`). Not tried against the tests.
- `WT/src/entrypoint.py`: keep the import string; `workers=settings.api_workers`, `timeout_keep_alive=305`;
  help text, for example "serve the HTTP API (API_WORKERS uvicorn processes)"; same in `README.md:142`.
- Traps:
  - Do not re-raise in the edge; do not copy the scope.
  - If the edge reads the body, its replacement `receive` must give the body once and then call the
    original `receive`. Anything else breaks the disconnect of a stream. The prototype did this and the
    disconnect worked on `POST /v1/chat`.
  - Do not raise from `receive` to signal "too large" without testing it: `ChatRoute` turns `HTTPException`
    into 422 and any other error into 503 (`src/api/chat.py:40-50`).
  - Existing tests send non-UUID ids and will fail: `tests/test_logging.py:134-135`,
    `tests/unit/test_cell_directory.py:103,110`, `tests/unit/test_cognito_jwt.py:425,429`.
  - All per-process state doubles with 2 workers (DB pool, principal cache, fuse counters).

## Decisions
- Never re-raise; after a started response, end the body. One error line, and the client sees a normal end
  as it does today. A cut SSE stream is known to the client by the missing `done` or `error` event.
- `X-Request-Id`: canonical 36-character UUID only, any letter case, echoed unchanged.
- `http_request` is logged at response start; `duration_ms` keeps today's meaning. Raw `scope["path"]`.
- Fuse clock is `monotonic`, settings are read per request from `app.state`.
- Restart loop on a boot refusal with `API_WORKERS > 1`: assumption, out of E2-T16 (default 1 keeps today's
  exit). Record a follow-up for the deploy (E7), which sets the vCPU count: it must not rely on the process
  exiting. Settings errors still exit, as `main()` builds `Settings` first (`entrypoint.py:98-102`).
- The `WriteLoggerFactory` change belongs in this ticket, since it is the ticket that allows 2 processes.

## Unverified
- The real `edge.py` does not exist; results are from the prototype. `/llm` capture ran without the lifespan,
  so without Langfuse or tracing set up.
- Shutdown with an **open SSE stream** and `workers=2`: uvicorn waits for the connection before the lifespan
  wait (`server.py:286-301`); the sum against compose `stop_grace_period: 75s` (`docker-compose.yml:189`)
  was not measured. The 73.53 s run leaves 1.5 s.
- Linux and Docker behaviour (all runs on macOS); glued lines above the pipe buffer size (long tracebacks).
- How evenly connections spread over workers: with a per-process limit a task may refuse before its
  per-task total.
- Pipelined requests on one connection (only sequential keep-alive requests were run; no contextvar leak
  seen there).
