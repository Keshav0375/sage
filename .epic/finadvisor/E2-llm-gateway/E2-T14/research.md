# E2-T14 research: limit requests per user and tenant in the api

Paths are relative to `context/.runtime/sde/worktrees/E2-T14/`. `tc` = `backend/tests/integration/test_chat.py`, `ur` = `backend/tests/unit/test_chat_route.py`. Parts: `research/route-and-valkey.md`, `research/tests-and-guards.md`. Nothing was run; facts come from reading.

## Criteria

1. `test_user_limit`: the 7th request of a user in a minute gets 429 `RATE_LIMITED`, `retryable: true`, JSON, `Retry-After` 1 to 60; no `turn_events` row, no gateway call; next minute passes.
2. `test_tenant_limit_isolated`: tenant limit 3, two users; the 4th gets 429, another tenant passes.
3. `test_keys`: over the user limit the tenant counter does not rise; key names as in the ticket, TTL 1 to 120.
4. `test_fails_open` (unit): Valkey not reachable: allowed, `rate_limit_unavailable` logged.
5. `test_limit_after_auth`: no token gives 401 and no `fa:rl:` key.
6. `test_rate_limit_settings`: defaults 6 and 120, 0 fails at boot.

## Code today

- `backend/src/api/chat.py:65-73`: the `chat` route; its only dependency is `get_principal`. `:41-42`: `ChatRoute` turns `ApiError` into `error_response(...)` but passes no headers. `:43-49`: `HTTPException` becomes 422, any other error becomes 503.
- `backend/src/api/envelope.py:9-22`: `error_response(..., headers=None)` already takes headers.
- `backend/src/errors.py:26-34`: `ApiError(status, code, message, retryable=False)`, no headers. Raised at `pipeline.py:292,327`, `store.py:270,281` and `ur:98`, all with positional arguments; caught only at `chat.py:41`.
- `backend/src/auth/principal.py:110-136`: 503 (auth not configured), 401 (no bearer, before any JWKS fetch), 421; all raised before it returns. `:42-44`: `tenant_id` and `user_id` are `uuid.UUID`, `user_id` is `users.id`. `:128-132` binds `tenant_id` and `user_hash` to the log context.
- `backend/src/chat_pipeline/pipeline.py:291-305`: 413 check, then `open_turn` (the `turn_events` insert, which is also the Idempotency-Key replay and 409 check).
- `backend/src/main.py:64,88`: `app.state.settings`, `app.state.valkey` (the same client is `app.state.chat.valkey`, `:107`).
- `backend/src/chat_pipeline/turn_stream.py:58-63`: the pipeline and log pattern to copy.

### Order of one request (FastAPI)

1. Body read and JSON decode; a decode error raises before any dependency.
2. Dependencies, each after its own sub-dependencies: `get_principal` (401, 421, 503), then the limit (429). A raise stops here. `get_principal` runs once (cached per request).
3. Header (`Idempotency-Key` present and well formed) and body fields; errors are collected and give 422.
4. The route function: 413, then the replay or 409 check in Postgres.

| Request | Counted | Status |
|---|---|---|
| no token, valid JSON (also a bad field or no Idempotency-Key) | no | 401 |
| no token, broken JSON | no | 422 (true today, known from E2-T11, owner E2-T16) |
| token, broken JSON | no | 422 |
| token, bad field, or missing or bad Idempotency-Key | yes | 422, or 429 when over |
| token, too long message | yes | 413, or 429 when over |
| repeat of an Idempotency-Key | yes | resume stream, or 429 when over |

## Arch rules

- 06 6.1 (`06-interfaces-and-contracts.md:33`): "api, after the token check | 6/min per user ..., default 120/min per tenant ...; one-minute windows (up to 2x at a window edge, accepted); if Valkey is down, allow and alarm | 429 `RATE_LIMITED` with `Retry-After`".
- 04 4.13 (`04-components-and-responsibilities.md:106`): "`fa:rl:{tenant_id}:{user_id}:{minute}`, `fa:rl:{tenant_id}:{minute}` ... INCR + EXPIRE | 2 min | Internal uuids from the token | one window restarts | allow (fail open) and alarm".
- 12.2 (`12-ai-system.md:33`), stage 2: "JWT verify ... + principal ..., then request limits per user and tenant in the api".
- ADR-064: "the api limits per user and per tenant after the token check, counted in Valkey (ADR-058)".
- No conflict with the ticket. `fa:rl:ce:` (client events) and the fuse keys belong to other tickets.

## Library facts

- fastapi 0.168.1 (`backend/poetry.lock:890`). Order above: `routing.py` (body, then `solve_dependencies`, then `if not errors`), `dependencies/utils.py` (dependency loop before header and body validation). Line numbers in the part are from an installed 0.168.4; the 0.168.1 tag was checked through a summarising fetch.
- valkey 6.2.0 (`backend/poetry.lock:2984`): `pipeline()` has `transaction=True` by default, so `MULTI, INCR, EXPIRE, EXEC` go out in one write.
- `app.state.valkey` limits (`backend/src/cache/valkey.py:11-30`): connect 50 ms, each socket operation 50 ms, 0 retries. There is no limit on the whole call.

| Valkey state | Cost to a request (from the code, not timed) |
|---|---|
| refused | a failed connect, then allow |
| silent (accepts, never answers) or no route | about 50 ms, up to about 100 ms, then allow; the second key is not tried |
| healthy, warm | 1 round trip per key, 2 in total |
| healthy, cold | about 3 round trips for the first key (connect, client info, pipeline) |
| slow but always just under 50 ms per operation | about 550 ms (cold, compose URL) to 650 ms (cold, password and db); worst case |

- Error classes: refused, timeout and socket errors all come out as subclasses of `ValkeyError`; other classes are not ruled out.

## Files to change

1. New `backend/src/api/rate_limit.py`: `check_rate_limit(client, settings, principal)` plus a small dependency, because FastAPI cannot inject `client` and `settings`:
   - `limit_chat(request: Request, principal: Principal = Depends(get_principal))` calls `check_rate_limit(request.app.state.valkey, request.app.state.settings, principal)`.
   - Take the time once: `now = int(time())` with `from time import time`; `minute = now // 60`; `Retry-After` = `60 - now % 60`, always 1 to 60.
   - Per key: `async with client.pipeline() as pipe: pipe.incr(key); pipe.expire(key, 120); count = (await pipe.execute())[0]`.
   - One `try` around both counts: `over = user count > user limit or tenant count > tenant limit`. The short circuit gives "user first, do not count on the tenant key". `except Exception` logs and returns. Raise the 429 after the `try`, else it is swallowed.
   - `log.warning("rate_limit_unavailable", error_type=type(exc).__name__)`: the class only, never `str(exc)`, no key, no id. The log context adds `request_id`, `tenant_id` and `user_hash`, as on every line.
   - `ApiError(429, "RATE_LIMITED", <fixed message>, True, {"Retry-After": ...})`.
2. `backend/src/errors.py:29-34`: last parameter `headers: dict[str, str] | None = None`, stored on the error.
3. `backend/src/api/chat.py:42`: pass `exc.headers`; `:65`: `dependencies=[Depends(limit_chat)]`; the import.
4. `backend/src/config.py`, after `:202`: `rate_limit_user_per_min: int = _env("RATE_LIMIT_USER_PER_MIN", default=6, gt=0)`, `rate_limit_tenant_per_min` with 120.
5. `.env.example`, after `:149`: both keys with 6 and 120.
6. `docker-compose.yml`, after `:60`: both keys with no value, as the other optional keys (`:17`), so `config.py` keeps the defaults.
7. `ur:38`: one line, `app.dependency_overrides[limit_chat] = lambda: None`, and the import. Without it all 3 tests of the file break: this app has no `app.state.valkey`, which gives 503, and `test_frozen_database` hangs.
8. `backend/tests/test_service_gate.py:60`: add `"integration/test_rate_limit.py": 4` (the number of tests in the new file).
9. `docs/repo-layout.md:12`: name `api/rate_limit.py`.
10. The new tests below.

`backend/src/main.py` needs no change, although the ticket names it: `ChatRoute` answers `ApiError` itself.

Checked, no change: `.env.integration`, `tests/ci`, `tests/compose/check_compose.sh`, `.github/workflows`, `test_lifespan.py`, `test_import_rules.py`, `docs/testing.md`. Nothing pins the OpenAPI document or a list of error codes. `test_settings.py:301-311,396-408` checks that each `.env.example` key is read, so steps 4 and 5 go together.

## Tests

No existing integration test goes red: tenants and users are new uuids in each test, and the most posts of one user is exactly 6 (`test_no_cache_write`, `tc:430`), which is still allowed. So the ticket's "raise the limit in their settings" has nothing to do. If a later test needs it: `values` in `set_env`, `tc:246-254`.

Reuse in the new integration file: `running` (`tc:297`, takes `env=`), `Model`, `frames`, `error_of`, `principal_of`, `counts`, the `seed` fixture, `world` and `valkey` (`tests/integration/conftest.py:80,84`). It needs its own `pytestmark` like `tc`.

Clock: `monkeypatch.setattr("src.api.rate_limit.time", lambda: now[0])`. It rebinds only this module's name; JWT checks, asyncio, ids and the server-side TTL keep real time. Do not patch `time.time`.

| Criterion | How |
|---|---|
| 1 | fixed clock; 6 posts give 200, then take `counts(conn)` and `len(model.requests)`; the 7th gives `error_of(r, 429)` and both values stay the same; `now[0] += 60` and a new post passes. Compare before and after, because equal questions hit the answer cache |
| 2 | `env={"RATE_LIMIT_TENANT_PER_MIN": "3"}`; second user as in `tc:727-728`; switch with `run.who[0]` (`tc:835`); `principal_of(world.b)` for the other tenant: status 200 only, it has no model consent. `world.b` has the same user id as `world.a`, so this also proves the tenant part of the user key |
| 3 | `env={"RATE_LIMIT_USER_PER_MIN": "1"}`, 3 posts: user key 3, tenant key 1; `valkey.scan_iter(match=f"fa:rl:{tenant}:*")` gives exactly the two names; `ttl` 1 to 120 |
| 4 | `check_rate_limit` with `build_valkey` on a closed port, as `tests/unit/test_answer_cache_valkey.py:63-92` (fresh `log`, `capture_logs`); assert the entry keys are only `event`, `log_level`, `error_type`. A client that raises `RuntimeError` with the key in its text (`:39-46`) proves the class-only rule |
| 5 | `running(..., env=cognito.ENV)` and `run.app.dependency_overrides.pop(get_principal)`; without `cognito.ENV` the answer is 503. Send valid JSON, else 422. Assert no new `fa:rl:*` key (scan before and after). Put the override back and post once: the key now appears, so the check is not vacuous |
| 6 | `build()` and `setenv(key, "0")`, as `backend/tests/test_settings.py:92-106` |

## Same-file risk

- E2-T12 and E2-T13 (`chat.py`, `docker-compose.yml`, `test_chat.py`) may not run beside this ticket (`execution.md:158`). E2-T16 waits for it.
- `config.py`, `.env.example`, `docker-compose.yml` and `test_service_gate.py` are shared files: small separate lines.

## Decisions

1. The limit goes in `dependencies=[...]` on the decorator. As the first line of the route it would not count 422 requests ("Every `POST` counts"); as a parameter it adds an unused argument.
2. "Every `POST` counts" means every request with a valid token and JSON that can be decoded. Broken JSON fails before any dependency and costs no model call.
3. `headers` on `ApiError`, not a subclass and not a handler in `main.py`: two files, one envelope.
4. `except Exception`, wider than the `ValkeyError` of the E2-T10 note: `answer_cache.py:122,155` and `turn_stream.py:62` do the same, and another class would give 503 where arch says allow.
5. No total time limit. The 50 ms is the client's limit per operation (E2-T10 decision). An own 50 ms timer would also cover the cold connect and could let requests through on a healthy Valkey, and the integration tests, which raise the client limits to 1 s (`tc:257-260`), would not raise it.
6. Read `app.state.valkey` and `app.state.settings`, as the ticket says, and override the dependency in the unit route tests. The other way, `app.state.chat.valkey`, needs no test edit only because the fake has no `incr` and the check then fails open by accident.

## Unverified

- fastapi 0.168.1 is not installed here: the order was read in 0.168.4 and in a summary of the 0.168.1 source. Criterion 5 proves the 401 part.
- No Valkey time was measured; the costs come from the client code.
- The user-before-tenant rule, counting repeats and limiting only this route are ASSUMPTIONS of the ticket. No demo value is needed.
