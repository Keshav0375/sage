# E2-T14 What the chat rate limit breaks, and what new tests reuse

Paths are under `context/.runtime/sde/worktrees/E2-T14/`. `tc` = `backend/tests/integration/test_chat.py`, `ur` = `backend/tests/unit/test_chat_route.py`. No test was run; counts come from reading.

## Answer
- **Integration: no existing test goes red at 6/min.** The most is exactly 6 (`test_no_cache_write`). No limit needs raising.
- **Unit: all 3 tests in `ur` break.** `build_app` sets `app.state.chat` and `app.state.settings` but not `app.state.valkey`. `test_http_errors` and `test_stream_headers` get 503. `test_frozen_database` **hangs** (see below).
- **Smallest unit fix:** make the limit its own dependency function and add one line after `ur:38`: `app.dependency_overrides[<dependency>] = lambda: None`. No FakeValkey change, no settings change.
- **One count pin changes:** `backend/tests/test_service_gate.py:60`, add `"integration/test_rate_limit.py": 4`.

## Evidence

### Every test that posts to /v1/chat
Ids: `world` (`tests/integration/conftest.py:80`) seeds a new database per test (`test_v3_schema.py:356`), with tenant and user ids from `uuid4` (`test_v3_schema.py:490`, `:395`). Unit tests use the fixed `PRINCIPAL` (`chat_pipeline/support.py:42`) but an in-memory fake, rebuilt per test.
Flush: nothing flushes Valkey (grep `flush` in `tests/integration`: none; only two targeted `delete`s, `tc:418`, `tc:983`). With fresh tenant ids, `fa:rl:` keys cannot add up across integration tests.

| Test | file:line | Posts, one user | Ids | Red at 6 |
|---|---|---|---|---|
| test_failure_replay_resume | tc:381 | 4 | fresh | no |
| test_no_cache_write | tc:430 | **6** (at the edge) | fresh | no |
| test_cache_key_and_sources | tc:493 | 3 | fresh | no |
| test_db_down | tc:552 | 1 | fresh | no |
| test_citation_version_on_as_of | tc:571 | 2 | fresh | no |
| test_no_exception_text | tc:600 | 3 | fresh | no |
| test_citation_fields_from_store | tc:657 | 1 | fresh | no |
| test_new_conversation | tc:690 | 2 | fresh | no |
| test_foreign_conversation_404 | tc:720 | 3 | fresh | no |
| test_meta_conversation_id | tc:743 | 2 | fresh | no |
| test_cache_hit_replay | tc:767 | 2 | fresh | no |
| test_valkey_stopped | tc:793 | 1 (plus 2 resumes, not limited) | fresh | no (fails open) |
| test_foreign_resume_404 | tc:821 | 1 | fresh | no |
| test_shutdown_waits_for_turns | tc:855 | 3 (three apps, same user) | fresh | no |
| test_seq0_expires_at | tc:922 | 1 | fresh | no |
| test_turn_completed_outbox | tc:939 | 2 | fresh | no |
| test_meta_message_id | tc:970 | 3 | fresh | no |
| test_history_rows | tc:994 | 5 | fresh | no |
| test_concurrent_same_key | tc:1037 | 3 | fresh | no |
| test_http_errors | ur:55 | about 10 reach dependencies | fixed, fake store | **yes**: 503 today; 429 if a counting fake is added |
| test_frozen_database | ur:114 | 1 | fixed | **hangs** |
| test_stream_headers | ur:163 | 1 | fixed | **yes**, 503 |

No other test posts to `/v1/chat` (grep `v1/chat` over `backend/tests` and `tests/`; the other hits are OpenAI `/v1/chat/completions`).

### The mocked unit app
- `ur:34-39` sets `chat`, `settings` and the `get_principal` override. It does not set `valkey`.
- A dependency reading `request.app.state.valkey` raises `AttributeError`, which `chat.py:45-49` turns into 503.
- `ur:143` then waits on `asyncio.wait_for(stuck.hanging.wait(), 5)` (`ur:133`) under `FakeClock`, which freezes `loop.time` (`helpers/fake_clock.py:13-16`). `open_turn` is never reached and the 5 s timer never fires.
- If instead `app.state.valkey = app.state.chat.valkey` is used: `FakeValkey.pipeline()` takes no `transaction` argument and `FakePipeline` has no `incr` (`chat_pipeline/fakes.py:61`, `:84-113`). Both would need adding, **and** `test_http_errors` would still go red: the 7th counted post is in the header loop (`ur:84-86`). The override avoids all of this.
- Why header errors count: FastAPI 0.168.1 `solve_dependencies` runs sub-dependencies before it validates headers and body ([utils.py](https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/fastapi/dependencies/utils.py)). Malformed JSON raises before dependencies, so it is not counted ([routing.py](https://raw.githubusercontent.com/fastapi/fastapi/0.168.1/fastapi/routing.py)). Read through a summarising fetch.
- valkey 6.2.0 (`poetry.lock:2983`): `pipeline(transaction=True)` is the default (installed `valkey/asyncio/client.py:419-420`), so the plain call is already MULTI.

### Smallest place to raise the limit (only if wanted)
`tc:247-254`, the `values` dict of `set_env`: one entry `"RATE_LIMIT_USER_PER_MIN": "..."`. Not needed today.

### Guards
| Guard | file:line | Now | New |
|---|---|---|---|
| Integration count per file | `tests/test_service_gate.py:39-61` | `test_chat.py: 19`, no rate-limit file | add `"integration/test_rate_limit.py": 4` (the 4 tests the ticket names; match the real number) |
| `.env.example` keys are read | `tests/test_settings.py:301-311`, `:396-408` | pass | pass if `Settings` fields and both env keys land together |
| Positive-int list | `tests/test_settings.py:92-101` | 5 keys | no change needed; ticket wants new `test_rate_limit_settings` |
| Required / secret keys | `tests/test_settings.py:15-25` | | no change (defaults exist) |
| Kong-only keys | `tests/test_settings.py:28-34` | `KONG_LLM_RATE_LIMIT_PER_MINUTE` | no change (unrelated) |
| Settings fields | `src/config.py:197-204` | no `rate_limit_*` | two `_env(..., default=6/120, gt=0)` |
| `.env.example` | `:144-149` | ends at `TURN_DEADLINE_S=60` | add `=6`, `=120` |
| Compose env | `docker-compose.yml:58-60` | pass-through keys | add the two bare keys |
| compose check | `tests/compose/check_compose.sh:84,98` | pins only `OPENAI_API_KEY`, `EMBED_MODEL` | no change |
| `.env.integration` | | loads with defaults (`test_service_gate.py:404`) | no change |
| CI workflow | `.github/workflows/ci-backend.yml:197` | `VALKEY_URL` set | no change; `tests/ci` pins no settings env (grep: none) |
| OpenAPI | grep `openapi` in tests and `docs/contracts`: none | only `sse-events.json` | no change |
| Error code list | grep found no pinned list; 429 is pre-stream | | no change |
| Import rules | `tests/unit/test_import_rules.py:39` | only `main.py` and `src/api/*` import `src.api` | no change for `src/api/rate_limit.py` |
| Lifespan test | `tests/test_lifespan.py:26-37` | 2 Valkey clients | no change (reuse `app.state.valkey`) |
| Docs (no test) | `docs/repo-layout.md:11-12` | rows for `errors.py`, `api/chat.py` | add `api/rate_limit.py`; `docs/testing.md` no change |

### Fixtures and helpers per criterion
Common: `running()` `tc:297`, `Running.post` `tc:227`, `seed` `tc:203`, `error_of` (status, JSON type, 4 error keys) `tc:144`, `valkey` real client `integration/conftest.py:84`, `world` `:80`, `conn`.

| Criterion | Exists | Missing |
|---|---|---|
| test_user_limit | `counts(conn)["turn_events"]` `tc:340`; gateway counter `Model.requests` `tc:92-101` or `run.calls` `tc:225`; `error_of(r, 429)` | fixed clock; `Retry-After` assert |
| test_tenant_limit_isolated | second user: `_row("users", world.a)` + `_insert` `tc:727-728`; `principal_of(world.a, other["id"])` `tc:210`; other tenant `principal_of(world.b)`; switch with `run.who[0]` `tc:835`; limit via `running(..., env={"RATE_LIMIT_TENANT_PER_MIN": "3"})` | nothing. `world.b` has the **same user id** as `world.a` (`test_v3_schema.py:505-506`), which also checks that the user key holds the tenant. B has no egress ack (`tc:199`), so assert only status 200 |
| test_keys | `valkey.scan_iter` pattern `tc:365-366`; `.ttl`/`.get` on the same client | a `fa:rl:` scan line |
| test_fails_open (unit) | `_closed_port` `test_service_gate.py:90`; `_settings(monkeypatch, url)`, `capture_logs` + fresh module logger, closed port and silent server `unit/test_answer_cache_valkey.py:24,63-110` | the test |
| test_limit_after_auth | `cognito.ENV`, `build_auth` setup `integration/test_principal.py:59-76`; `get_principal` raises `AuthenticationError` with no bearer before any JWKS fetch (`principal.py:114-118`) | `running()` always overrides `get_principal` (`tc:268`): pass `env=cognito.ENV` and `run.app.dependency_overrides.pop(get_principal)` |
| test_rate_limit_settings | `build()` `test_settings.py:37`, `_env_example()` `:177` | the test |

### Time
- Existing patterns: `FakeClock` patches `loop.time`; `ids.time.time_ns` (`unit/test_ids.py:25`); injected `clock=` in `PrincipalCache`, `ReadinessCache`, JWT (`principal.py:56`, `probes.py:42`, `jwt.py:48`).
- Chat path clocks: `time.time_ns` (`ids.py:29`), `perf_counter` (`main.py:221`), `loop.time` (`turn_stream.py:90`), `datetime.now` (`budget.py:40`). Nothing in `backend/src` calls `time.time`.
- Patching only the new module's clock breaks nothing. Valkey TTL is server time, so the 1-120 s check is unaffected.

## For the plan
- `src/api/rate_limit.py`: `check_rate_limit(client, settings, principal)` as the ticket says, plus a thin dependency that reads `request.app.state` and depends on `get_principal`. Attach it to `chat` only (`chat.py:65-71`).
- `chat.py:41-42`: `ChatRoute` handles `ApiError` itself and passes **no headers** to `error_response`, so a `main.py` handler alone never sends `Retry-After`. Carry the header on the error and pass it here (`error_response` already takes headers, `main.py:182`).
- Tests: `ur:38` override (one line); `test_service_gate.py:60`; optionally `"api.rate_limit"` in `capture_logs` `tc:371-372`.
- Fixed clock: `monkeypatch.setattr("src.api.rate_limit.time", SimpleNamespace(time=lambda: now[0]))`. Patching `...time.time` would patch the global `time` module.
- Trap: `set_env` raises Valkey timeouts to 1 s for integration (`tc:258-260`, the 50 ms is too short on CI). A separate `asyncio.timeout(0.05)` in the new module would not be raised, so `test_user_limit` could flake by failing open. The client's own 50 ms socket and connect timeouts (`cache/valkey.py:11,14`) already give the bound.

## Decisions
- Unit fix is a dependency override, not a fuller fake.

## Unverified
- No test was run. The unit break and hang are from reading.
- The local venvs found hold FastAPI 0.136.1, but the lock says 0.168.1; dependency order was checked against the 0.168.1 source only through a summarising fetch.
- The coverage gate was not checked for per-module floors.
