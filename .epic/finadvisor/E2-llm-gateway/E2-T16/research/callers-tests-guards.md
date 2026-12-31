# E2-T16 callers, tests and guards of the API edge change

## Answer

- Source edits: `main.py`, `observability/logging.py`, `entrypoint.py`, `config.py`, new `api/edge.py`, `chat_pipeline/pipeline.py` (bind, below). Plus `.env.example`, `docker-compose.yml`, `README.md`, `docs/repo-layout.md`.
- **Red after the change:** `test_chat_route.py::test_http_errors` (the `fits` post), `test_cell_directory.py:103`, `test_cognito_jwt.py::test_missing_or_bad_credentials_are_401` (3 cases), `test_logging.py` sets-request-id test, `test_entrypoint.py:45`. Order-dependent red: `test_cognito_jwt.py::test_logs_name_the_caller_by_tenant_and_user_hash_only`.
- No pinned list of settings or compose keys. `TEST_ENV` and `.env.integration` need none of the five keys (all have defaults).
- No existing test reaches a fuse (largest is about 14 `/v1` requests on one app).
- **Bind `MAX_MESSAGE_BYTES` to `settings.request_max_bytes` in this ticket.**

Paths below are relative to `context/.runtime/sde/worktrees/E2-T16/`. `B/` = `backend/`.

## Evidence

### 1. Files that change or break

| path:line | why | smallest edit |
|---|---|---|
| `B/src/api/edge.py` (new) | the middleware | pure ASGI class; see traps |
| `B/src/main.py:35,161,162` | imports and adds the two old middlewares | import and `add_middleware` the edge class; keep `configure_logging` |
| `B/src/main.py:217-249` | `request_logging_middleware` | delete; move `http_request` line, fixed 500 and `log_ids` into edge |
| `B/src/main.py:4-11` | `time`, `Callable`, `Coroutine`, `Any`, `Response` become unused (ruff) | remove the unused ones; `Request`, `JSONResponse` stay |
| `B/src/observability/logging.py:3,6-8,40-48` | `RequestContextMiddleware` and its imports | delete; keep `bind_request_context` (lines 35-37), the edge calls it |
| `B/src/entrypoint.py:70` | `workers=1`, no keep-alive | `workers=settings.api_workers, timeout_keep_alive=305` |
| `B/src/entrypoint.py:35` | help text `"serve the HTTP API (one uvicorn process)"` | drop "(one uvicorn process)" |
| `B/src/config.py:204-205` (add near here) | five settings | `_env(KEY, default=..., gt=0)`: `rate_limit_fuse_chat_per_min` 600, `..._resume_...` 600, `..._other_...` 1200, `request_max_bytes` 16384, `api_workers` 1 |
| `B/src/chat_pipeline/pipeline.py:75,291` | literal 16_384 | delete line 75; `> deps.settings.request_max_bytes` |
| `.env.example:150-152` | `test_settings.py:314,409` | add the five `KEY=value` lines with a comment |
| `docker-compose.yml:61-62` | `x-backend-env` pass-through (ticket) | five bare `KEY:` lines |
| `README.md:142` | "one uvicorn process" | "API_WORKERS uvicorn processes (default 1)" |
| `docs/repo-layout.md:13` | new module | row for `backend/src/api/edge.py` |
| `B/tests/unit/test_edge.py` (new) | criteria 1-5 | see section 6 |
| `B/tests/test_logging.py:130-145` | two middleware tests | delete (criterion 8) |
| `B/tests/test_entrypoint.py:45` | exact kwargs | add `"timeout_keep_alive": 305`; add `test_api_keep_alive_and_workers` |
| `B/tests/test_settings.py` | new test | `test_edge_settings` |
| `B/tests/unit/test_chat_route.py:68-74` | body limit | see section 2 |
| `B/tests/unit/test_cell_directory.py:103,110` | non-UUID id | use a UUID string in both places |
| `B/tests/unit/test_cognito_jwt.py:425,429` | non-UUID id | same, one constant |
| `B/tests/unit/test_cognito_jwt.py:482` | log lines move from `main.log` to `edge.log` | add `monkeypatch.setattr(edge, "log", structlog.get_logger())` (keep the `main` one: `auth_rejected` uses it) |

Checked, no change:
- src: `api/chat.py`, `api/envelope.py`, `api/rate_limit.py`, `api/probes.py` (not counted by the fuse), `auth/principal.py:128-132` (still sets `request.state.log_ids`), `llm_gateway/transport.py:286` (builds `/llm` headers itself).
- tests: `conftest.py`, `test_service_gate.py` (no new integration file), `test_lifespan.py`, `test_probes.py`, `test_probes_integration.py`, `test_tracing.py`, `integration/test_chat.py`, `integration/test_rate_limit.py`, `integration/test_principal.py`.
- `tests/ci/*` (compose is read only for image pins and compose command lines), `tests/compose/check_compose.sh` (probes `/healthz` only), `tests/kong/*` (no api).
- `.github/workflows/*`, `.env.integration`, `docker-compose.override.yml`, `backend/Dockerfile`, `Makefile`, `scripts/*`, `docs/ci.md`, `docs/testing.md`.
- `docker-compose.override.yml:11` and `Dockerfile:57` (dev) call `uvicorn --reload` directly, so local dev gets neither keep-alive 305 nor workers. Leave them. With `API_WORKERS=2` in a local `.env`, the one dev process still halves the fuse.

### 2. Existing tests touched by the behaviour

| test | verdict | assert line |
|---|---|---|
| `unit/test_chat_route.py::test_http_errors` | **RED** | `:73 assert fits.status_code == 200` |
| same, the `long` post `:69-71` | green, but now answered by the edge | `check_error(long, 413, "INPUT_TOO_LONG", False)` |
| `unit/test_cell_directory.py` (`/stub`) | **RED** | `:106-113 assert response.json() == {... "request_id": "req-9" ...}` |
| `unit/test_cognito_jwt.py::test_missing_or_bad_credentials_are_401` | **RED** x3 | `:440 assert response.json() == _envelope(...)` (`:429 "request_id": "req-9"`) |
| `test_cognito_jwt.py::test_unreachable_jwks_is_503`, `test_unconfigured_auth_is_503` | green | `:450 ["code"] == "UNAVAILABLE"`, `:458 == 503` |
| `test_cognito_jwt.py::test_logs_name_the_caller_...` | **RED in a full run** without the `edge.log` patch | `:493-499 assert [e["event"] for e in entries] == ["in_route","http_request","unhandled_error","auth_rejected","http_request"]` |
| `test_logging.py::..._sets_request_id` | **RED** (deleted by ticket) | `:135 == "custom-req-id"` |
| `test_logging.py::..._generates_request_id` | green (deleted by ticket) | `:145 assert len(request_id) > 0` |
| `test_logging.py::test_unhandled_error_returns_500_generic` | green if edge keeps the fixed 500 | `:123 assert data["error"] == "InternalServerError"` |
| `test_logging.py::test_contextvars_binding` | green | `:49 assert parsed["request_id"] == "req-123"` |
| `integration/test_chat.py` | green | `:148 set(error) == {...,"request_id",...}`, `:566 assert error["request_id"]` |

Why `fits` breaks: httpx (lock 0.28.1) encodes `json=` compactly with `ensure_ascii=False` (`httpx/_content.py:176-179` in the Poetry venv). The body of `"é"*8192` is 16,384 + 14 = 16,398 bytes, over 16,384. The order-dependent red comes from `cache_logger_on_first_use=True` (`logging.py:31`): `capture_logs` misses an already cached `edge.log` (inference, not run).

Smallest `test_http_errors` fix: after `build_app`, give the edge a larger limit and keep the pipeline default: `app.state.settings = app.state.chat.settings.model_copy(update={"request_max_bytes": 32768})`. The edge reads `app.state.settings`, the pipeline `deps.settings`, so both asserts again test the pipeline's message check.

Posts to `/v1/` without the lifespan: only `test_chat_route.py`, and it sets `app.state.settings` (`:38`). But `test_logging.py`, `test_probes.py:197`, `test_cognito_jwt.py`, `test_cell_directory.py` and `test_principal.py` call non-`/v1` paths with **no** `app.state.settings`. The edge must read settings only for `/v1/` paths, and lazily (not in `create_app`: `main.py:252` builds the app at import).

### 3. Pinned lists

- `test_settings.py`: `REQUIRED_KEYS`/`SECRET_KEYS`/`KONG_ONLY_KEYS` (`:15-34`) need nothing. `:314-324` and `:409-418` require every `.env.example` key to be a `config.py` alias: add both sides together. No list in the other direction.
- `check_compose.sh`: no key list (it checks ports, `OPENAI_API_KEY` holder, shared `EMBED_MODEL`, `:66-102`).
- `tests/ci`: no settings or compose-key list.
- No test guards the compose pass-through lines (also `E2-T14-notes-for-later-tickets.md:10`).
- `TEST_ENV` (`conftest.py:21-40`) and `.env.integration`: none needed.

### 4. Fuse reach

Largest: `test_chat_route.py::test_http_errors`, 13 `POST /v1/chat` + 1 events GET on one app. Next: `test_rate_limit.py::test_user_limit` (8 POSTs). Limits are 600/600/1200. Keep counters on the middleware instance (one per `create_app()`), not module-global, so tests do not share them. `test_logging.py` shares the module `app` but calls no `/v1`.

### 5. MAX_MESSAGE_BYTES: bind

- Reason: the follow-up says bind "here if small" (`follow-ups/E2-T11-e6-verifier-and-guard.md:9`); the diff is 2 lines (`pipeline.py:75,291`) and `deps.settings` is already in scope (`:295`). E6-T2 item 1 takes the message cap from `request_max_bytes` too. "Every tunable value lives in Settings".
- What the inner 413 catches at equal limits: nothing over HTTP. A JSON body is at least message bytes + 14, so any message over 16,384 is already refused by the edge. It stays only a backstop for a non-HTTP caller of `answer()`. Raising the one setting raises both, so it stays so. Accept that; do not add a second setting.
- Behaviour change that comes from the body limit, bound or not: the largest message over HTTP is now at most 16,370 bytes (less with escapes).
- Pinned literal: only `test_chat_route.py:68-74` (`8192` = 16,385/16,384 bytes). The grep for `16_384|16384|16385|8192|INPUT_TOO_LONG` over backend, tests, docs and kong found no other message pin.

### 6. Acceptance criteria

| # | test | reuse | must assert, so it cannot pass by accident |
|---|---|---|---|
| 1 | `test_edge.py::test_forged_headers` | `build_app`/`client_of` pattern (`unit/test_chat_route.py:35-45`); fake: an `httpx.MockTransport` handler via `gateway_over(settings, handler)` (`llm_gateway/support.py:254-265`) returning `sse_reply([...])` (`:180`), passed as `build_deps(gateway=...)` (`chat_pipeline/support.py:396`) | a probe route added to the app echoes `request.headers`: the five forged names (mixed case) are absent AND a harmless control header is present; then a real `POST /v1/chat`: captured list is non-empty, no forged value appears in any captured header value, `x-fa-request-id` equals the response `X-Request-Id` |
| 2 | `::test_body_limit` | `build_deps(calls=calls)`, `FakeGateway(calls=calls)` (`support.py:316`) | send exact raw bytes (`content=`), body 16,385 whose message is under 16,384 (so only the edge can refuse); chunked case via async generator of several chunks, and assert the sent request has no `content-length`; 413, code, `retryable False`, `request_id`, `calls == []`; then 16,384 bytes gives 200 |
| 3 | `::test_fuse` | settings override with `model_copy` or env before `create_app`; `limit_chat` override (`test_chat_route.py:40`); fixed clock by monkeypatching the edge's time function, as `test_rate_limit.py:32-37` | 3 pass and the 4th is 429 `RATE_LIMITED`, `retryable True`, exact `Retry-After`; in the same minute the events GET and another `/v1/x` pass; many `/healthz` neither refuse nor change the chat count; clock +60 passes |
| 4 | `::test_request_id` | `capsys` + `configure_logging` as `test_logging.py:40-48` | UUID (also upper case) echoed byte for byte; long, non-UUID and control-character values give a different, valid UUID; `value not in captured.out`, and `"http_request"` IS in it (so the absence check is not empty) |
| 5 | `::test_ping_arrives` | `FakeClock` (`helpers/fake_clock.py:10-22`), `FakeGateway(pause_at=0)` and the flow of `chat_pipeline/test_sse_order.py:47-69` | `httpx.ASGITransport` buffers the whole response (`httpx/_transports/asgi.py:128-185`), so it cannot prove this. Write a small raw driver: `await app(scope, receive, send)` as a task, record `send` messages; after `clock.advance(16)` a body message holds `b": ping\n\n"`, the task is not done, no `event: done` yet; then `gateway.resume.set()`. No ASGI driver exists in the tests |
| 6 | `test_entrypoint.py::test_api_keep_alive_and_workers` | `:41-45` monkeypatch of `uvicorn.run` | set `API_WORKERS=3` (not the default 1); `timeout_keep_alive == 305`, `workers == 3` |
| 7 | grep | `ci-backend.yml:301` `backend-gate` | no comment or docstring in `B/src` may name the three; `app.middleware("http")` is `BaseHTTPMiddleware` too |
| 8 | `test_logging.py::test_contextvars_binding` (`:40`) | exists, green | optionally call `bind_request_context` there, since it no longer has another direct caller test |
| 9 | `test_settings.py::test_edge_settings` | copy `test_rate_limit_settings` (`:198-208`) | five defaults, five `.env.example` values, `"0"` raises with the key name, one by one |

### 7. Arch lines

- Fuse: "`chat` 600, `chat-resume` 600, all other `/v1/` routes together 1,200 per minute per task (ESTIMATE; E8-T24 checks them)" / "api in-process counter; each process limits to the per-task value / `API_WORKERS`" (`deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22`, row 5). "The fuse runs before the token check, so it does not trust a client key" (`08#86-edge-without-kong-ingest-scan-and-the-numeric-gate`). `decision-logs.md#adr-070` line 285: "divided by `API_WORKERS`".
- Body: "16 KB body limit on `/v1/*`" / "Starlette `max_body_size` >= 1.6.0; FastAPI support UNCONFIRMED" (`08#83`, row 4). "`request_max_bytes` | body limit, 16 KB (8.3 row 4)" (`08#811-config-keys-failure-modes-and-done-checks`). "`INPUT_TOO_LONG` 413 (api and WAF size rule)"; WAF and ALB bodies "have no `request_id`" (`06#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront`).
- Strip: "api middleware; the api builds `/llm` headers from scratch | test: a forged `X-FA-Tenant-Hash` does not reach the tracer" (`08#83` rows 2-3; "The api also drops inbound `traceparent`"). `09-observability.md:14`: "It drops any inbound `traceparent`".
- Request id: "`X-Request-Id` | api middleware | requests that the edge blocks get none" (`08#83` row 6); "`X-Request-Id` is returned" (`06#61`); "CLOSED: yes, the api edge middleware validates it (E2-T16)" (`10-open-questions.md:68`). The arch gives no format; UUID-only is from `follow-ups/E2-T15-client-request-id.md:7`.
- API_WORKERS: "`api`: `API_WORKERS` = vCPU count (ASSUMPTION ...)" (`06#66-configuration-keys`); `decision-logs.md:229`.
- Keep-alive: "idle timeout 300 s (api keep-alive 305 s)" (`08#83` network table, line 38); also `04-components-and-responsibilities.md:17`.
- Limits and 429: "429 `RATE_LIMITED` with `Retry-After`" and the table "api fuse, per task ... | 429" (`06#61`).
- 16.2: only the "Local compose" row (`docker-compose.yml`, checked by CI `compose`) applies (`16-everything-as-code.md#162-what-is-code`); no new infrastructure.
- Ticket against arch: no conflict found. The UUID rule, one-minute windows and `API_WORKERS` default 1 are ticket ASSUMPTIONs the arch does not state.

## For the plan

Traps for `edge.py`:
- Store the client id as sent, but validate strictly: `str(uuid.UUID(v)) == v.lower()` in a `try`. A bare `uuid.UUID(v)` parse accepts more than the canonical form (not verified here; the strict compare is safe either way).
- Call `bind_request_context` (it clears contextvars) for **every** request. In pure ASGI the route runs in the caller's task, so `tenant_id` bound by the principal stays bound afterwards in tests.
- Read `log_ids` from `scope.get("state", {})` for both `http_request` and `unhandled_error`.
- Catch exceptions and answer the fixed 500 with `X-Request-Id` in the edge; the `Exception` handler of `main.py:167` sits outside user middleware and would not get the header. If the response already started, re-raise.
- `ChatRoute.guarded` (`api/chat.py:37-50`) turns `HTTPException` into 422 and any other exception into 503. A limit raised from `receive` inside the route would not come out as 413 (for the body-limit part).
- Reuse `error_response` (`api/envelope.py:9`) for 413 and 429 after the id is bound.
- `scope["app"].state.settings` is available to the middleware (`starlette/applications.py:87`).

## Decisions

- Bind `MAX_MESSAGE_BYTES` to `request_max_bytes` (section 5).
- `.env.integration`, `TEST_ENV`, override file and dev Dockerfile stay unchanged.

## Unverified

- No test was run (no shell). Red/green is from reading; the `capture_logs` order dependence is inference.
- Starlette `max_body_size`, middleware order and uvicorn behaviour belong to other parts.
- The venv read for httpx is `finadvisor-backend-if0SgaXh-py3.12`; its httpx version was not opened, the lock says 0.28.1.
