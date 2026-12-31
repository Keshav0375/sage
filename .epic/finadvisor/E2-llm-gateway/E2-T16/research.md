# E2-T16 research: the api edge middleware

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T16/`; `B/` = `backend/`. `R/` = `.epic/finadvisor/E2-llm-gateway/E2-T16/research/`.
Parts: `R/body-limit.md`, `R/order-sse-workers.md`, `R/callers-tests-guards.md`, `R/whole-edge-run.md` (the first three put together and run against the whole unit suite). Where they differ, this file wins.
Checked: `research-check.md`, PASS. After that check only its own non-blocking notes were added here (16.2 row, question cap, coverage, two extra test cases, E501, the 2-worker run).

**Main result.** One plain ASGI class, `EdgeMiddleware`, does all jobs. A working probe, 148 lines, is `R/probe/whole_edge.py.txt`: ruff, format and mypy clean. On a copy of the repo the unit suite went from 981 passed to 979 passed (the ticket deletes 2 tests) with the edits below. The probe is a base for the editor, not merged code.

## Criteria

1. Forged headers do not reach the route or `/llm/*`: `backend/tests/unit/test_edge.py::test_forged_headers`.
2. Body of 16,385 bytes, declared and chunked, gets 413 `INPUT_TOO_LONG` with `request_id` and no gateway call; 16,384 is not refused for size: `::test_body_limit`.
3. Fuse with chat 6, `API_WORKERS=2`, fixed clock: the 4th chat gets 429 with `Retry-After`; the other groups, `/healthz` and the next minute pass: `::test_fuse`.
4. A UUID `X-Request-Id` comes back unchanged; a bad one is replaced and is in no log line: `::test_request_id`.
5. `: ping` arrives through the full app before the stream ends: `::test_ping_arrives`.
6. `run_api` passes `timeout_keep_alive=305` and `workers=API_WORKERS`: `backend/tests/test_entrypoint.py::test_api_keep_alive_and_workers`.
7. `git grep -nE "BaseHTTPMiddleware|RequestContextMiddleware|request_logging_middleware" -- backend/src` is empty; `backend-gate` passes.
8. The two `RequestContextMiddleware` tests are gone; `backend/tests/test_logging.py::test_contextvars_binding` is green.
9. Defaults 600, 600, 1200, 16384, 1; a 0 fails at boot: `backend/tests/test_settings.py::test_edge_settings`.

## Code today

- `B/src/main.py:161-162`: `add_middleware(RequestContextMiddleware)` and `app.middleware("http")(request_logging_middleware)`. The second is a `BaseHTTPMiddleware` too.
- `B/src/main.py:217-249`: `http_request` at the response headers; on an exception one `unhandled_error` with `exc_info=True`, and the fixed 500 `{"error": "InternalServerError", "detail": "An unexpected error occurred."}`. This 500 has no `X-Request-Id` today, and the two log lines have no `request_id`.
- `B/src/main.py:167,202-214`: `unhandled_exception_handler` is the handler of Starlette's `ServerErrorMiddleware`, which answers and then re-raises.
- `B/src/main.py:60-64,252`: `Settings` is built in the lifespan; `create_app()` runs at import.
- `B/src/observability/logging.py:35-48`: `bind_request_context` (clears, then binds) and `RequestContextMiddleware`, which accepts any client id.
- `B/src/api/chat.py:37-50`: `ChatRoute` turns every `HTTPException` into 422 and any other exception into 503.
- `B/src/api/envelope.py:9-22`: `error_response` builds the envelope; `request_id` comes from the structlog context.
- `B/src/auth/principal.py:126-132`: sets `request.state.log_ids`; binds `tenant_id` and `user_hash`.
- `B/src/llm_gateway/transport.py:53-74,282-291`: the `/llm` headers are built from ids and contextvars only. Job 2 is done already and needs only its test. The only `request.headers` read in `src` is `logging.py:42`.
- `B/src/entrypoint.py:69-71`: `uvicorn.run("src.main:app", ..., workers=1)`. It is already an import string, as `workers > 1` needs. Help text at `:35`.
- `B/src/chat_pipeline/pipeline.py:75,291`: `MAX_MESSAGE_BYTES = 16_384`, checked on the message only.

## Arch rules

- "16 KB body limit on `/v1/*`"; "Starlette `max_body_size` >= 1.6.0; FastAPI support UNCONFIRMED" (`deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22`, row 4).
- "`chat` 600, `chat-resume` 600, all other `/v1/` routes together 1,200 per minute per task (ESTIMATE ...)"; "each process limits to the per-task value / `API_WORKERS`" (same, row 5).
- "The fuse runs before the token check, so it does not trust a client key" (`08#86-edge-without-kong-ingest-scan-and-the-numeric-gate`).
- The api builds `/llm` headers from scratch and drops inbound `traceparent` (`08#83`, rows 2 and 3); `X-Request-Id` belongs to the api middleware (row 6).
- "plain ASGI, not `BaseHTTPMiddleware`" (`decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only`).
- "idle timeout 300 s (api keep-alive 305 s)" (`08#83`, network table). `API_WORKERS` = vCPU count (`deep-dive/06-interfaces-and-contracts.md#66-configuration-keys`; `decision-logs.md:229`).
- 413 `INPUT_TOO_LONG` and 429 `RATE_LIMITED` with `Retry-After` (`06#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront`).
- `deep-dive/16-everything-as-code.md#162-what-is-code`: two rows apply. "Backend code, api edge jobs" (`:28`: `backend/src/`, CI `backend-static`, `backend-unit`, `backend-integration`, E2-T16) and "Local compose" (`:25`, because `docker-compose.yml` changes). Neither adds a file.
- No conflict between ticket and arch. The UUID rule, one-minute windows and default `API_WORKERS=1` are ticket ASSUMPTIONs.

## Library facts

Observed on python 3.12.16, fastapi 0.168.1, starlette 1.11.2, uvicorn 0.47.0, structlog 25.5.0 (the versions in `B/poetry.lock`), on macOS.

**Body limit** (real `create_app()`, `/v1/chat` and `ChatRoute`; ASGI and real sockets; `R/probe/raw-output.txt`):

| Case | `FastAPI(max_body_size)` and Starlette `RequestBodyLimitMiddleware` | Own count |
|---|---|---|
| Declared 16,385 | 413 `text/plain` "Content Too Large" | 413, our envelope |
| Chunked 16,385, no `Content-Length` | 422 `INVALID_REQUEST` | 413, our envelope |
| `Content-Length` too small, socket | uvicorn answers 400 (httptools), app not called; with h11 the app sees the short body: 422 | same |
| `Content-Length` too small, ASGI only (all bytes reach the app) | 422 | 413, our envelope |
| `Content-Length` 20,000 with 40 bytes sent | 413 `text/plain` | 413, our envelope, at once |
| Exactly 16,384, declared and chunked | 200 | 200 |
| Non-numeric `Content-Length`, socket | uvicorn answers 400 | same |

- `max_body_size` exists on FastAPI 0.168.1 and is the same Starlette class. No change in `ChatRoute` saves it: the declared case stays plain text.
- On every 413 of our own count neither the route, the token check nor the gateway was reached.

**Middleware stack**, outer to inner: `ServerErrorMiddleware` > FastAPI's telemetry and pass-through body limit > our edge > `ExceptionMiddleware` > router. `HTTPException` and `FinAdvisorError` are answered inside the edge, so they get the header and the log line.

**Workers** (`R/probe/workers_output.txt`):
- `workers=2` gives a parent and 2 spawned processes; each runs the lifespan and `configure_logging`, with its own DB pool, principal cache and fuse counters.
- SIGTERM: the parent signals all workers at once and joins each with no limit. A worker in a 73 s shutdown wait was not killed; the parent exited 0 after 73.53 s, inside `stop_grace_period: 75s`.
- A worker that dies is replaced. If every worker refuses to boot, the parent restarts them for ever; with 1 worker the process exits (read from code).
- An app object in place of the import string: exit 1. `timeout_keep_alive=305` reaches the workers.
- With 2 processes structlog's `PrintLogger` glues JSON lines together: 4,596 to 7,492 of 10,000 lines were broken under load; with `WriteLoggerFactory` 0.

## Files to change

| File | Edit |
|---|---|
| `B/src/api/edge.py` (new) | `EdgeMiddleware`, base `R/probe/whole_edge.py.txt` |
| `B/src/main.py:4-11,35,161-162,217-249` | `app.add_middleware(EdgeMiddleware)` in place of both; delete `request_logging_middleware` and the unused imports `time`, `Callable`, `Coroutine`, `Any`, `Response`. Keep `unhandled_exception_handler` (errors outside the edge's `try`) |
| `B/src/observability/logging.py` | delete `RequestContextMiddleware` and its imports; `:30` `structlog.WriteLoggerFactory()` and `:31` `cache_logger_on_first_use=False`, **both together** (Decision 8) |
| `B/src/auth/principal.py:126-127` | the comment becomes wrong: the bound ids are now visible in the edge |
| `B/src/entrypoint.py:35,70` | `workers=settings.api_workers, timeout_keep_alive=305`; help text without "one uvicorn process" |
| `B/src/config.py`, after `:205` | `rate_limit_fuse_chat_per_min` 600, `rate_limit_fuse_resume_per_min` 600, `rate_limit_fuse_other_per_min` 1200, `request_max_bytes` 16384, `api_workers` 1; `int`, `_env(..., gt=0)`. The comment of `request_max_bytes` says that it is also the question cap (Decision 6) |
| `B/src/chat_pipeline/pipeline.py:75,291` | delete the literal; compare with `deps.settings.request_max_bytes` |
| `.env.example`, after `:152` | the five keys with a comment |
| `docker-compose.yml`, after `:62` | five bare `KEY:` lines (optional keys, defaults stay in `config.py`) |
| `README.md:142` | "one uvicorn process" becomes `API_WORKERS` processes, default 1 |
| `docs/repo-layout.md`, after `:13` | row for `backend/src/api/edge.py` |

**Order inside `__call__`:**
1. Not `http`: pass through (lifespan).
2. Strip headers in `scope["headers"]`, in place: first, so nothing sees a forged value. Lower-case the name, fold `_` to `-`, drop every match (repeats too). A copy of the scope would lose `state`, which holds `log_ids`.
3. Request id, then `bind_request_context`: before any refusal, because `error_response` reads the id from the context. Run it for every request; it clears leftovers.
4. Wrap `send`: at `http.response.start` add `X-Request-Id` and log `http_request`; forward every message at once.
5. Only for `/v1/`: read `scope["app"].state.settings` (not in `__init__`: the app is built before the lifespan; probes and `/stub` tests have no settings). Fuse first, before the body and the token check.
6. Body limit: refuse on a declared length over the limit without reading; else count while reading. On `http.disconnect` return with no response. Then a `receive` that gives the body once and after that calls the server's `receive`, so a stream still sees the disconnect.
7. Call the app.
8. `except Exception`: one `unhandled_error` line; not started: the fixed 500 with `X-Request-Id`; started and not finished: send the empty last chunk. Never re-raise.

Log lines by status: 200, 413 and 429 give one `http_request`. The fixed 500 gives one `unhandled_error` with method, path, duration, `log_ids` and `request_id`, and no `http_request`, as today; `test_cognito_jwt.py:493-499` pins this event list.

**Fuse:** counters on the instance (one per app, so tests do not share them); window `int(monotonic()) // 60`; `Retry-After = 60 - now % 60`; limit `max(1, per_task // api_workers)`. Groups: `POST` and exactly `/v1/chat`; `GET` and `/v1/chat/[^/]+/events`; every other `/v1/` path or method (also trailing slash, `HEAD`, `OPTIONS`). A request refused with 413 counts.

## Tests

**Existing tests.** Observed in a full unit run with the source edits and no test edit: 8 red, no others (the checker's own run gave the same 8).

| Test | Assert that fails | Edit |
|---|---|---|
| `B/tests/test_entrypoint.py:45` | exact kwargs | add `"timeout_keep_alive": 305`, then `ruff format` (one line is over 100 characters) |
| `B/tests/test_logging.py:130-145` | `:135 == "custom-req-id"` | delete both middleware tests (ticket) |
| `B/tests/unit/test_cell_directory.py:103,110` | `request_id` is `req-9` | use a UUID constant |
| `B/tests/unit/test_cognito_jwt.py:425,429` (3 cases) | `request_id` is `req-9` | the same |
| `B/tests/unit/test_cognito_jwt.py:492` | 2 entries, not 5, in a full run | nothing with the logger cache off; with the cache on, patch `edge.log` |
| `B/tests/unit/test_chat_route.py:73` | 413, not 200: the body of the 16,384-byte message is 16,398 bytes | after `:62`: `app.state.settings = app.state.chat.settings.model_copy(update={"request_max_bytes": 32768})`. The edge then lets it pass and the pipeline (`deps.settings`) still tests the message size |

- No existing test reaches a fuse: the largest makes 14 `/v1` requests on one app.
- No pinned list needs the five keys. `test_settings.py:314-324,409-418` only require that each `.env.example` key is in `config.py`. `check_compose.sh`, `tests/ci`, `TEST_ENV`, `.env.integration`, `test_service_gate.py`, workflows, Dockerfile, Makefile and `docker-compose.override.yml` need no change.
- `httpx.ASGITransport` gives the whole response at the end: it cannot prove the ping.
- `backend-gate` also needs 90% coverage on changed lines (`B/scripts/coverage_gate.sh`, `docs/ci.md:47`). The tests below do not reach two branches of the edge, so add one short case for each in `test_edge.py`: the client disconnects while the body is read (no response, route not called), and an exception after the response started (one `unhandled_error`, last chunk sent, nothing raised).

**New tests, one per criterion:**

| # | Reuse | Must assert |
|---|---|---|
| 1 | `build_app`/`client_of` (`B/tests/unit/test_chat_route.py:35-45`); `gateway_over(settings, handler)` with an `httpx.MockTransport` handler and `sse_reply` (`B/tests/llm_gateway/support.py:180,254-265`), passed as `build_deps(gateway=...)` | a probe route echoes its headers: the five forged names in mixed case are absent and a harmless control header is present; then a real `POST /v1/chat`: the captured `/llm` list is not empty, no value in it is a forged one, `x-fa-request-id` equals the returned `X-Request-Id` |
| 2 | `build_deps(calls=calls)`, `FakeGateway(calls=calls)` (`B/tests/chat_pipeline/support.py:316,396`) | raw bytes `b'{"message":"' + b"a" * (n - 14) + b'"}'`, so the message is under the limit and only the edge can refuse; chunked through an async generator as `content=`, and the sent request has no `content-length`; 413, code, `retryable` false, `request_id`, `calls == []`; 16,384 bytes gives 200 both ways |
| 3 | settings by `model_copy`; `monkeypatch.setattr("src.api.edge.monotonic", ...)`, as `B/tests/unit/test_rate_limit.py:59`. Do not patch `time.monotonic` | 3 pass; the 4th is 429 with `retryable` true and the exact `Retry-After`, also with no token; events GET and another `/v1/` path pass; many `/healthz` change nothing; 60 s later chat passes |
| 4 | `capsys` and `configure_logging` as `B/tests/test_logging.py:40-48` | lower- and upper-case UUID echoed as sent; long, non-UUID and control-character values give another valid UUID and are not in the output, while `http_request` is; the header is also on 413, 429 and 500 |
| 5 | `R/probe/whole_ping_test.py.txt` (raw ASGI driver, `FakeClock`, `FakeGateway(pause_at=0)`) | as written there; it passed, and failed with a buffering middleware in front |
| 6 | monkeypatch of `uvicorn.run`, `B/tests/test_entrypoint.py:41-45` | `API_WORKERS=3` gives `workers == 3` and `timeout_keep_alive == 305` |
| 7 | grep and CI | no comment in `B/src` names the three words |
| 8 | exists | unchanged and green |
| 9 | `test_rate_limit_settings` (`B/tests/test_settings.py:198-208`) | five defaults, five `.env.example` values, `"0"` raises for each key |

## Same-file risk

- E2-T12 and E2-T13 also change `docker-compose.yml` (`x-backend-env`) and `B/src/config.py`; E2-T12, E2-T13 and E2-T17 change the pipeline or the chat tests. The execution plan does not run T16 with T12 or T13, and T17 waits for T16.
- `B/tests/conftest.py`, `test_service_gate.py`, `poetry.lock` and migrations are not touched.

## Decisions

1. **Own byte count, not Starlette's limit.** D10's fallback: measured, see Library facts. PR text: "Starlette `max_body_size` does not give our error shape (plain text when declared, 422 when chunked); the middleware counts the bytes." The executor records this in `decision.md`; the arch text of `08#83` row 4 should follow.
2. **Count before the app is called.** While the app reads, a refusal must travel through `receive`, and `ChatRoute` makes it 422 or 503. Memory is bounded by the limit plus one receive chunk (up to 262,144 bytes seen). An endless chunked body is refused when it passes the limit. GET and SSE requests are not held. `error_response` builds the 413.
3. **Never re-raise.** A re-raise gave 3 error lines and exception text in two of them. This overrides the "re-raise if started" advice in `callers-tests-guards.md`: measured, the client gets the same last bytes as today, and there is 1 error line in place of 2.
4. **UUID check is `str(uuid.UUID(v)) == v.lower()`**, and the value is returned as sent. `uuid.UUID` alone also accepts braces, `urn:uuid:` and a trailing control character (observed).
5. **`http_request` at the response start, raw `scope["path"]`**: today's meaning. For a stream, a line at the end would appear only when it closes. The raw path can hold text put in place of `turn_id`; the field whitelist is E7-T18.
6. **Bind `MAX_MESSAGE_BYTES` to `request_max_bytes` here.** The follow-up asks for it if small; it is 2 lines and `deps.settings` is in scope. With equal limits the inner 413 catches nothing over HTTP, because the JSON adds at least 14 bytes; it stays as a guard for direct callers of `answer()`. The largest message over HTTP becomes 16,370 bytes (less with escapes); this comes from the body limit, bound or not. The E2-T8 follow-up says to keep the 16 KB question cap, because the OR-word search fails with `stack depth limit exceeded` from about 14,600 words. The default keeps it: 16,384 bytes hold at most about 8,200 words. Raising `REQUEST_MAX_BYTES` now raises the question cap too, so the setting's comment says so. No upper bound in code: the ticket asks only for > 0.
7. **Settings are read per request inside the `/v1/` branch**, from `scope["app"].state.settings`.
8. **`WriteLoggerFactory` with `cache_logger_on_first_use=False` is in this ticket**, because this ticket makes 2 processes possible and they would break the JSON log. The factory alone turns 9 unit tests red (closed `capsys` file); both together: 979 passed. The cost of an uncached logger per call was not measured.
9. **No fix for the endless restart** when all workers refuse to boot. The default of 1 keeps today's exit. Follow-up for the E7 deploy ticket: do not rely on the process exiting when `API_WORKERS > 1`.
10. The fuse uses the 429 text of `api/rate_limit.py`; the 413 message is "The request is too large." (ASSUMPTION: the arch fixes only the code).

## Unverified

- Integration tests (155 deselected), `check_compose.sh`, coverage of the final tests, Docker and Linux were not run. By reading, the integration tests stay green: none sends `X-Request-Id` or pins 16,384. Demo value used: the unit `TEST_ENV`; no container. `tests/ci` was green in the checker's copy (72 tests).
- The final tests for criteria 1 to 4, 6 and 9 are not written; the behaviour behind 1 to 4 was observed with probes.
- `API_WORKERS=2` with the final logger settings: the checker ran it with real processes under a small load (42 JSON lines, 0 broken). Under heavy load only the separate log probe was run.
- Shutdown with an open SSE stream and 2 workers: uvicorn waits for open connections before the lifespan wait. The sum against the 75 s grace was not measured; the order is the same with 1 worker today.
- A body under the limit that never completes gets no answer from uvicorn (2 s observed, same as today).
- `unhandled_error` keeps the traceback, which can hold exception text, as today. A response with a `Content-Length` that fails in the middle gives 3 error lines; no route in `src` does that.
- Connections do not spread evenly over workers: in the checker's run all requests reached one process, so a process may refuse before the task total is reached.
