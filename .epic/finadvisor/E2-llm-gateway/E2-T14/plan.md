# E2-T14 plan

Paths are relative to `context/.runtime/sde/worktrees/E2-T14/` (base `a58ae02`). `IT` = `backend/tests/integration/test_rate_limit.py` (new), `UT` = `backend/tests/unit/test_rate_limit.py` (new).

## Criteria
1. 7th request is 429, JSON, `Retry-After`, no row, no gateway call, next minute passes -> `IT::test_user_limit` (integration)
2. Tenant limit, other tenant passes -> `IT::test_tenant_limit_isolated` (integration)
3. Over-limit user does not raise the tenant counter; key names; TTL -> `IT::test_keys` (integration)
4. Valkey not reachable: allowed and logged -> `UT::test_fails_open` (unit)
5. No token: 401 and no `fa:rl:` key -> `IT::test_limit_after_auth` (integration)
6. Defaults 6 and 120, 0 fails at boot -> `backend/tests/test_settings.py::test_rate_limit_settings` (unit)

Ticket rule "`INCR` and `EXPIRE 120` in one `MULTI`" -> `UT::test_one_transaction` (unit). The TTL check is not enough: a pipeline without MULTI also sets the TTL.

## Edits (in order)

### Test-writer (5 files)

All tests that read time patch the module name only: `monkeypatch.setattr("src.api.rate_limit.time", lambda: now[0])`, with `now = [MINUTE * 60 + 15.7]` (`MINUTE` any fixed int). Never patch `time.time`.

1. New `UT` (no `integration` marker). Use `PRINCIPAL` (`tests.chat_pipeline.support`), `build_settings` (`tests.llm_gateway.support`), `build_valkey`.
   - `test_fails_open` (criterion 4): `monkeypatch.setattr(rate_limit, "log", structlog.get_logger())`; inside `structlog.testing.capture_logs()` call `check_rate_limit` twice: (a) real client, `valkey_url` on a closed port (`settings.model_copy(update={"valkey_url": SecretStr(...)})`, port helper as `tests/unit/test_answer_cache_valkey.py`); (b) a `_Raising` client whose `pipeline()` raises `RuntimeError(f"fa:rl:{PRINCIPAL.tenant_id}:{PRINCIPAL.user_id}")`. Both return `None`. Assert the whole list, so any extra key (a key name, an id, a message) goes red:
     `entries == [{"event": "rate_limit_unavailable", "log_level": "warning", "error_type": "ConnectionError"}, {"event": "rate_limit_unavailable", "log_level": "warning", "error_type": "RuntimeError"}]`
   - `test_one_transaction`: `monkeypatch.setattr(valkey.asyncio.client.Pipeline, "execute", fake)`, where `async def fake(pipe, raise_on_error=True)` records `(pipe.is_transaction, [args for args, _ in pipe.command_stack])` and returns `[1, True]`. Real client from `build_valkey`, fixed clock, one `check_rate_limit`. Assert exactly, user key first:
     `[(True, [("INCRBY", user_key, 1), ("EXPIRE", user_key, 120)]), (True, [("INCRBY", tenant_key, 1), ("EXPIRE", tenant_key, 120)])]`
2. New `IT`, 4 tests, `pytestmark` as `test_chat.py`. Import `Model, Seed, counts, error_of, frames, principal_of, running, seed` from `tests.integration.test_chat` (noqa as ruff asks for the fixture); `world`, `conn`, `valkey` come from conftest. All 4 use the fixed clock.
   - `test_user_limit` (1): 6 posts, each `frames()` ok. Take `counts(conn)`, `len(model.requests)`, `list(run.calls)`. 7th post with a **new question** (a repeated one hits the answer cache, so "no gateway call" would prove nothing): `error_of(r, 429)`, `code == "RATE_LIMITED"`, `retryable is True`, `r.headers["retry-after"] == "45"`; the three values are unchanged. `now[0] += 60`; a new post passes.
   - `test_tenant_limit_isolated` (2): `env={"RATE_LIMIT_TENANT_PER_MIN": "3"}`; insert a second user in `world.a` (`_row("users", world.a)` + `_insert`, as `test_foreign_resume_404`); switch with `run.who[0]`. A twice 200, B once 200, B again 429 `RATE_LIMITED`. `principal_of(world.b)` posts: status 200 only.
   - `test_keys` (3): `env={"RATE_LIMIT_USER_PER_MIN": "1"}`; 3 posts: 200, 429, 429. `{scan_iter(match=f"fa:rl:{tenant}:*")}` is exactly `fa:rl:{tenant}:{user}:{MINUTE}` and `fa:rl:{tenant}:{MINUTE}`; values `b"3"` and `b"1"`; each `ttl` in 1..120.
   - `test_limit_after_auth` (5): `env=cognito.ENV` (`tests.helpers.cognito`; without it the answer is 503); `run.app.dependency_overrides.pop(get_principal)`. Scan `fa:rl:*`, post valid JSON: `error_of(r, 401)`; a second scan has no new key. Then restore `dependency_overrides[get_principal] = lambda: run.who[0]` and `run.post("bad", extra="x")`: 422, and `valkey.get(user_key) == b"1"`. This proves the check is not vacuous and that a token with an invalid body is counted.
3. `backend/tests/test_settings.py`: module-level `test_rate_limit_settings(monkeypatch)` (6): defaults `(6, 120)`; `_env_example()` has `"6"` and `"120"`; for each of the two env keys `setenv(key, "0")`, `pytest.raises(ValidationError, match=key)`, then `delenv(key)`.
4. `backend/tests/unit/test_chat_route.py`: in `build_app`, `app.dependency_overrides[limit_chat] = lambda: None`, plus `from src.api.rate_limit import limit_chat`. Without it all 3 tests break (no `app.state.valkey`; `test_frozen_database` hangs).
5. `backend/tests/test_service_gate.py`, `ADDED_INTEGRATION`: `"integration/test_rate_limit.py": 4,` with the comment `# Request limits per user and tenant (E2-T14).`

### Editor (7 files)

6. `backend/src/config.py`, after `turn_deadline_s` (line 202), with a one-line "why" comment (arch 06 6.1, requests per minute): `rate_limit_user_per_min: int = _env("RATE_LIMIT_USER_PER_MIN", default=6, gt=0)` and `rate_limit_tenant_per_min: int = _env("RATE_LIMIT_TENANT_PER_MIN", default=120, gt=0)`. (6)
7. `backend/src/errors.py`, `ApiError.__init__`: last parameter `headers: dict[str, str] | None = None`, stored as `self.headers`. Positional callers do not change. (1)
8. New `backend/src/api/rate_limit.py` (1-5), with `from time import time`, `log = structlog.get_logger()`:

```python
async def _count(client: Valkey, key: str) -> int:
    async with client.pipeline() as pipe:  # transaction=True: MULTI
        pipe.incr(key)
        pipe.expire(key, 120)
        return int((await pipe.execute())[0])


async def check_rate_limit(client: Valkey, settings: Settings, principal: Principal) -> None:
    now = int(time())
    minute, tenant = now // 60, principal.tenant_id
    try:
        # `or`: a user over the limit is not counted on the tenant key.
        over = (
            await _count(client, f"fa:rl:{tenant}:{principal.user_id}:{minute}")
            > settings.rate_limit_user_per_min
            or await _count(client, f"fa:rl:{tenant}:{minute}") > settings.rate_limit_tenant_per_min
        )
    except Exception as exc:  # fail open (arch 06 6.1); the class only, E8 alarms on this line
        log.warning("rate_limit_unavailable", error_type=type(exc).__name__)
        return
    if over:  # outside the try, or the refusal would be swallowed
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Too many requests. Try again later.",
            True,
            {"Retry-After": str(60 - now % 60)},
        )


async def limit_chat(request: Request, principal: Principal = Depends(get_principal)) -> None:
    await check_rate_limit(request.app.state.valkey, request.app.state.settings, principal)
```

9. `backend/src/api/chat.py`: import `limit_chat`; in `ChatRoute`, `return error_response(exc.status, exc.code, exc.message, exc.retryable, exc.headers)`; on `POST /chat` only, `@router.post("/chat", operation_id="chat", dependencies=[Depends(limit_chat)])`. `chat_events` does not change. (1, 5)

## Also touched
10. `.env.example`, after `TURN_DEADLINE_S=60`: a comment line, `RATE_LIMIT_USER_PER_MIN=6`, `RATE_LIMIT_TENANT_PER_MIN=120`.
11. `docker-compose.yml`, `x-backend-env`, after `TURN_DEADLINE_S:`: `RATE_LIMIT_USER_PER_MIN:` and `RATE_LIMIT_TENANT_PER_MIN:` with no value.
12. `docs/repo-layout.md`, the `api/chat.py` row or a new row: `backend/src/api/rate_limit.py`, request limits per user and tenant on `POST /v1/chat` (E2-T14).

These are the ten items of research.md "Files to change" (its item 10, "the new tests", is three files), so 12 files. `main.py`, `.env.integration`, `conftest.py`, workflows, `tests/ci` and `docs/testing.md` do not change.

## Commands to prove it

From `/Users/keshav/Projects/sage`; `W='python3 -I factory/sde/scripts/worktree.py run E2-T14'`. Bash `timeout: 600000`; on exit 3 (`PENDING`) run the same command again.

```
$W -- sh -c 'cd backend && poetry install --with dev'
# new and edited unit tests
$W -- sh -c 'cd backend && poetry run pytest tests/unit/test_rate_limit.py tests/unit/test_chat_route.py tests/test_settings.py tests/test_service_gate.py -q'
# new integration tests, plus the chat tests that now run through the limit
$W --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_rate_limit.py tests/integration/test_chat.py'
# full suite
$W -- make test-unit
$W --slot integration -- make test-integration
# static
$W -- sh -c 'cd backend && poetry run ruff check .'
$W -- sh -c 'cd backend && poetry run ruff format --check .'
$W -- sh -c 'cd backend && poetry run mypy src/'
$W -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
$W -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
$W -- bash scripts/check_no_litellm.sh
# compose file changed
$W --slot compose -- bash tests/compose/check_compose.sh
```

## Out of scope
Fuse before the token check (E2-T16), WAF, `BUSY` (E2-T12), tenant budgets (E2-T13), UI message (E3-T9), metrics and alarms (E8), limits on other routes, raising the limit in `test_chat.py` (no test there posts more than 6 times as one user).

## Decisions
- research.md Decisions 1-6 stand: decorator dependency; every POST with a valid token and decodable JSON counts; `headers` on `ApiError`, no new class or envelope; `except Exception`; no total time limit; `app.state.valkey`, overridden in the unit route tests.
- Ticket names `main.py`: no change, `ChatRoute` answers `ApiError` itself.
- Ticket writes `KEY=6` for `x-backend-env`: keys with no value, as the other optional keys, so `config.py` holds the defaults.
- No timeout case of its own: a timeout is a `ValkeyError` subclass on the same branch as the refused port, and the 50 ms limit is `build_valkey`'s, already tested (`test_silent_server_is_a_miss`).
- `test_one_transaction` fakes `Pipeline.execute` (the client's edge, no server). It depends on valkey 6.2.0 internals `is_transaction` and `command_stack`.
