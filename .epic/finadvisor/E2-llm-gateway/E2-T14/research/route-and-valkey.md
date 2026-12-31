# E2-T14 How does a rate-limit dependency on POST /v1/chat behave, how does its 429 leave, and what does Valkey cost?

Paths: `W/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T14/`.
`FA/` = `/Users/keshav/.cache/uv/archive-v0/SsvR5kYOC3L2t3hl/fastapi/` (fastapi **0.168.4**; the pinned 0.168.1, `W/backend/poetry.lock:890`, is installed nowhere on this machine).
`VK/` = `/Users/keshav/Projects/FinAdvisor/backend/.venv/lib/python3.12/site-packages/valkey/` (6.2.0, equal to `poetry.lock:2984`).

## Answer

**Order** (one request):
1. Body read and JSON decode. A decode error raises at once, before any dependency.
2. Decorator `dependencies=[...]`, then signature `Depends` (each solves its sub-dependencies first; `get_principal` is cached, so it runs once). A raised 401, 421, 503 or 429 stops here.
3. Header and body-field validation (collected, not raised, until all dependencies ran).
4. 422 if there are errors; else the route function: 413 size check, then `open_turn` (the `turn_events` insert, which is the Idempotency-Key replay check).

| Case (limit as a dependency) | Counted | Status |
|---|---|---|
| no token, valid JSON | no | 401 |
| no token, broken JSON (`Content-Type: application/json`) | no | **422**, not 401 |
| no token, bad field or missing Idempotency-Key | no | 401 |
| token, broken JSON | no | 422 |
| token, bad field | yes | 422 (429 if over) |
| token, missing or bad Idempotency-Key | yes | 422 (429 if over) |
| token, message over 16384 bytes | yes | 413 (429 if over) |
| repeat of the same Idempotency-Key | yes | resume stream (429 if over) |

**Three places**
| Place | 401 first | No key without token | 422 requests | Size |
|---|---|---|---|---|
| `Depends` parameter of `chat` | yes | yes | counted | 1 line + import, unused argument |
| `dependencies=[Depends(rate_limit)]` on the decorator | yes (its `get_principal` sub-dependency runs first) | yes | counted | **1 changed line + import** |
| first line of the route | yes | yes | **not counted** (breaks "Every POST counts") | 1 line + import |

Take the decorator. `check_rate_limit(client, settings, principal)` is not injectable as it stands (FastAPI cannot supply `client` or `settings`), so `rate_limit.py` needs a small dependency that calls it.

**429 and Retry-After.** Raise `ApiError` in the dependency. It reaches `ChatRoute.guarded` (`W/backend/src/api/chat.py:41-42`) and leaves as a `JSONResponse` through `error_response`, before any stream. Only the header is lost today.

**Valkey.** 50 ms per socket operation, 0 retries. Hung server: about 50 ms, then allow. Refused: immediate. No total bound is needed.

## Evidence

### FastAPI order
- `FA/routing.py:478-495` body read and `request.json()`; `:496-511` `except json.JSONDecodeError` raises `RequestValidationError` (`json_invalid`); `:534-542` `solve_dependencies`; `:546-548` `errors = solved_result.errors` / `if not errors:`.
- `FA/routing.py:939-943` decorator dependencies are `dependant.dependencies.insert(0, ...)`.
- `FA/dependencies/utils.py:776` `for sub_dependant in dependant.dependencies:`; `:816` recursion; `:835-836` cache hit; `:876-888` header params and `errors +=`; `:889-899` body fields. Both come after the dependency loop.
- The 0.168.1 tag (https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/fastapi/routing.py and `.../dependencies/utils.py`, WebFetch summary) shows the same order: decode error, then dependency solving, then `if not errors:`, decorator dependencies first, sub-dependencies before request parameters. Line numbers above are 0.168.4.
- `W/backend/src/api/chat.py:65-73`: the only signature `Depends` is `principal: Principal = Depends(get_principal)`.
- `W/backend/src/auth/principal.py:114-136`: 503 when auth is not configured, 401, then 421 `WrongCellError`. All raise before the limit. `:128-132` binds `tenant_id` and `user_hash` to `request.state.log_ids` and contextvars.
- `W/backend/src/auth/principal.py:42-44`: `tenant_id: uuid.UUID`, `user_id: uuid.UUID  # users.id, not the token's sub`.
- `W/backend/src/chat_pipeline/pipeline.py:291-305`: 413 check, `turn_id = uuid.uuid5(...)`, `deps.store.open_turn(...)`, `if not opened.new: return await resume(...)`. The insert is `store.py:38-43` (`INSERT INTO turn_events ... ON CONFLICT DO NOTHING`).

### Carrying Retry-After
`W/backend/src/api/envelope.py:9-22` already takes `headers: dict[str, str] | None = None`. `ApiError.__init__` (`W/backend/src/errors.py:29`) has no headers.

Smallest way (2 files, 3 changed lines):
- `errors.py:29`: `def __init__(self, status, code, message, retryable: bool = False, headers: dict[str, str] | None = None) -> None:` and after `:34` `self.headers = headers`.
- `chat.py:42`: `return error_response(exc.status, exc.code, exc.message, exc.retryable, exc.headers)`.

Other ways, all larger or wrong:
- `class RateLimitedError(ApiError)` with `retry_after`: a new class plus an `isinstance` branch at `chat.py:42`.
- `HTTPException(429, headers=...)`: `chat.py:43-44` turns it into 422.
- Injected `response: Response`: its headers are lost when the dependency raises.

`main.py` needs **no** change (the ticket line 24 names it). `ChatRoute` handles `ApiError`; only this route is limited. An `ApiError` raised outside `ChatRoute` would fall to `finadvisor_exception_handler` (`main.py:185-199`, status 500, other body), so do not use the dependency on another router.

All other `ApiError` raisers, all positional with 3 or 4 arguments, unaffected by a trailing keyword: `pipeline.py:292`, `pipeline.py:327`, `store.py:270`, `store.py:281`, `W/backend/tests/unit/test_chat_route.py:98`. The one catcher is `chat.py:41`. One envelope only: `error_response`.

### app.state.valkey
- `W/backend/src/cache/valkey.py:11` `_CONNECT_TIMEOUT_S = 0.05`; `:14` `socket_timeout_s: float = 0.05`; `:28` `retry=Retry(NoBackoff(), 0)`. Built at `main.py:88`; the same object is `app.state.chat.valkey` (`main.py:107`).
- `VK/asyncio/connection.py:197-208`: `retry_on_timeout` false, so the retry stays at 0. `health_check_interval` 0, so no PING. `protocol` default 2 (`:163`), so no HELLO.
- Connect: `:789` `async with async_timeout(self.socket_connect_timeout)` around `open_connection` (DNS, TCP, TLS).
- `on_connect` `:360-454`: `AUTH` only with a password (1 read); `CLIENT SETNAME` none (no client_name); `CLIENT SETINFO LIB-NAME` and `LIB-VER` (`:432-435`); `SELECT` only if db is not 0 (`:437`); replies read at `:446-454`.
- Pipeline: `VK/asyncio/client.py:419` `transaction: bool = True`; `:1413-1447` one write of `MULTI, INCR, EXPIRE, EXEC`, then 4 reads. `:1579-1583` `get_connection` is outside `call_with_retry`.
- Each write is `asyncio.wait_for(..., socket_timeout)` (`connection.py:517-520`), each read `async_timeout(read_timeout)` (`:582`); a timeout disconnects and raises valkey `TimeoutError` (`:598-601`).
- Pool: `client.py:166` `ConnectionPool.from_url`; `connection.py:1045` `max_connections or 2**31`, so "Too many connections" (`:1091`) is not reachable in practice.

| Per call (`INCR`+`EXPIRE`) | Timed operations | Round trips | Worst if every reply arrives just under 50 ms |
|---|---|---|---|
| warm | 1 write, 4 reads | 1 | 200 ms |
| cold, compose URL (db 0, no password) | connect, 3 writes, 6 reads | 3 | about 350 ms |
| cold, with password and db not 0 | connect, 5 writes, 8 reads | 4 (AUTH waits alone) | about 450 ms |

Writes finish at once on a small payload, so they are not in the ms figures. Hung server (accepts, never replies): the first read times out, about 50 ms cold or warm; about 100 ms if the connect itself takes nearly 50 ms first. Refused: fails at connect in milliseconds. Black hole: 50 ms. User then tenant: worst slow-but-successful about 650 ms; on any failure return at once and skip the second call, so a dead Valkey costs one failure only. These are read from the code, not timed.

**Total bound:** not needed. The ticket's "timeout (50 ms)" is the client's per-operation setting, as for every other use. An `asyncio.timeout(0.05)` around the whole check would also count the cold connect and could fail open on a healthy first request.

**Exceptions.** `valkey.exceptions` (all `ValkeyError`): `ConnectionError` (refused and any `OSError` at connect, `connection.py:316-321`; read and write `OSError`, `:527-536`, `:602-605`), `TimeoutError` (`:317`, `:476`, `:526`, `:601`), `AuthenticationError` and `AuthorizationError` (subclasses of `ConnectionError`), `ResponseError` and its children (`OutOfMemoryError`, `ReadOnlyError`, `NoPermissionError`, `ExecAbortError`, `BusyLoadingError` is a `ConnectionError`), `InvalidResponse`. Builtin `TimeoutError` and `OSError` are converted on these paths. A non-Valkey error (for example `RuntimeError` from a closed loop) is not ruled out, and `ChatRoute` would answer 503 instead of allowing. So catch `Exception`, as `answer_cache.py:122` and `:155` do. `CancelledError` is a `BaseException` and passes through.

### Clock and log line
- `answer_cache.py:122-123`: `except Exception as exc:` / `log.warning("valkey_error", operation="get", error_type=type(exc).__name__)`. For this ticket: `log.warning("rate_limit_unavailable", error_type=type(exc).__name__)`. No `str(exc)` and no key. `merge_contextvars` (`observability/logging.py:13`) adds `request_id`, `tenant_id` and `user_hash`; no raw user id.
- `answer_cache.py` uses only `get` and `set`. The pipeline pattern in the code is `chat_pipeline/turn_stream.py:58` `async with client.pipeline() as pipe:`.
- Clock: `from time import time` in `rate_limit.py`, and in the test `monkeypatch.setattr("src.api.rate_limit.time", lambda: 6000000.0)`. Only this module's name is rebound. Do **not** write `import time` and patch `src.api.rate_limit.time.time`: that is the global `time.time`, seen by every other module. asyncio uses `loop.time` (`tests/helpers/fake_clock.py:14-16`), so it is untouched. Valkey TTLs run on the server, so a fixed clock does not freeze expiry.

### Binding design lines
- 06 6.1 (`06-interfaces-and-contracts.md:33`): "api, after the token check | 6/min per user (`RATE_LIMIT_USER_PER_MIN`; 120 only in a demo environment during the end-to-end quality run), default 120/min per tenant ... if Valkey is down, allow and alarm | 429 `RATE_LIMITED` with `Retry-After`".
- 06 6.1 (`:14`): `POST /v1/chat` ... "429 `RATE_LIMITED` with `Retry-After`".
- 04 4.13 (`04-...md:106`): "`fa:rl:{tenant_id}:{user_id}:{minute}`, `fa:rl:{tenant_id}:{minute}` ... INCR + EXPIRE | 2 min | Internal uuids from the token | one window restarts | allow (fail open) and alarm".
- 12.2 (`12-ai-system.md:33`): "JWT verify ... + principal ..., then request limits per user and tenant in the api | 5 / 15 | 401; wrong cell 421; ... over a limit: 429".
- ADR-064 (`decision-logs.md:409`): "the api limits per user and per tenant after the token check, counted in Valkey (ADR-058)".

Differences from the ticket: none in the rule. The ticket omits the demo-only value 120 (a setting already covers it). It adds what arch does not say (user key first, no tenant count when over, retries counted). Its `main.py` edit is not needed.

## For the plan

- New `backend/src/api/rate_limit.py`: `check_rate_limit(client, settings, principal)` and a dependency, for example `rate_limit(request: Request, principal: Principal = Depends(get_principal))`.
  - Read `request.app.state.chat.valkey` and `.settings`, not `app.state.valkey`/`app.state.settings`. Trap: `tests/unit/test_chat_route.py:34-39` sets no `app.state.valkey`, so `app.state.valkey` raises `AttributeError` outside the `try` and the route tests get 503. With `chat.valkey` the `FakeValkey` (`tests/chat_pipeline/fakes.py:24`, no `pipeline`) makes the check fail open and no test edit is needed there. If the ticket's wording must be kept, add `app.state.valkey = app.state.chat.valkey` to that `build_app`.
  - Per key: `async with client.pipeline(transaction=True) as pipe: pipe.incr(key); pipe.expire(key, 120); count, _ = await pipe.execute()`, inside `try/except Exception` that logs and returns. Raise the 429 **outside** that `try`, or it is swallowed.
  - `Retry-After`: `str(math.ceil(60 - now % 60))`, always 1 to 60. Take `now` once.
  - `ApiError(429, "RATE_LIMITED", "<fixed message>", True, {"Retry-After": ...})`.
- `chat.py:65`: `@router.post("/chat", operation_id="chat", dependencies=[Depends(rate_limit)])`; `:42` pass `exc.headers`.
- `errors.py:29-34`: `headers`.
- `config.py`: `rate_limit_user_per_min: int = _env("RATE_LIMIT_USER_PER_MIN", default=6, gt=0)`, tenant default 120. `.env.example`. `docker-compose.yml` `x-backend-env`: follow the optional-key form (`RATE_LIMIT_USER_PER_MIN:` with no value, lines 17-60). `tests/test_settings.py:94-100`: add both keys to `test_non_positive_int_rejected`, plus `test_rate_limit_settings`.
- `tests/integration/test_chat.py:246-254` `set_env`: add both limits with high values to `values` (before `**env`).
- `tests/test_service_gate.py:39-61` `ADDED_INTEGRATION`: add `"integration/test_rate_limit.py": 4`.
- `test_limit_after_auth`: `build_app` of `test_chat.py:263-269` overrides `get_principal`, and a bare app with no auth gives 503, not 401. Configure auth (`cognito.ENV`, as `tests/integration/test_principal.py:59-60`) and send valid JSON, else the answer is 422.
- World ids are random per test (`tests/integration/rls_support.py:98-101`), so `fa:rl:` counts do not carry between tests; assert on this world's keys, not on all `fa:rl:*`.

## Decisions

- Decorator `dependencies=`: smallest place that counts every authenticated POST with a readable body.
- `headers` on `ApiError`, not a subclass or handler.
- No `asyncio.timeout`; catch `Exception`; one failure skips the second call.
- "Every POST counts" excludes undecodable JSON (422 before any dependency). Accept it; the api fuse before the token check is E2-T16.

## Unverified

- fastapi 0.168.1 itself was not opened line by line (not installed); line numbers are from 0.168.4 and the order was checked against the 0.168.1 tag only through a summary. `test_limit_after_auth` and a 422-counting assert would prove it.
- Nothing was run: no timing of Valkey, no test.
- The broken-JSON-without-token 422 is read from the code, not sent.
