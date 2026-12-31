# E2-T12 What the change needs and breaks: pipeline, chat route, settings, compose, T13 leftovers

Paths are relative to `context/.runtime/sde/worktrees/E2-T12/`. Read only; nothing was run.

## Answer
The two pipeline changes are enough. `Busy` ends as SSE `error{code:"BUSY",retryable:true}`, status `failed`, one settle. No existing test goes red. One nit: a Busy turn is saved with `model` = the answer model.

## Evidence

### 1. Busy path
- Raise point: `backend/src/chat_pipeline/pipeline.py:686-687`, inside `aclosing`. Before it: `turn.start("answering")` / `turn.model = settings.answer_model` (:680-681), after the answer top_up (:676).
- It passes `_answering`, `_stages`, then `_within_deadline` :403 `stages.result()`, and is caught at :359 `except Exception`. Only :360 decides the code:
  `code = exc.code if isinstance(exc, _TurnError) else "UNAVAILABLE"` -> `isinstance(exc, (_TurnError, Busy))`.
- `turn.fail` :280-282 ends open stages as `failed`, then `ErrorPayload(code=code, retryable=code in _RETRYABLE)`. `BUSY` is already in `_RETRYABLE` (:83).
- `sse_schema.py:82` `code: str` is free text. `docs/contracts/sse-events.json` needs no change.
- Events (from the code): checking start/done, searching start/done, reranking start/done, `meta`, deciding start/done, answering start, answering failed, `error`.
- Saved: `status = turn.status or ("interrupted" if released else "failed")` (:808) -> `failed`; `model` = answer model; `prompt_version` set (`store.py:362`); seq 0 `failed` (`store.py:330`). No cache put (:825).
- Settle once: `_run` :371-373, `# always, once, also with no reservation`.
- Route: `api/chat.py:74` returns the stream; the error is raised later in the turn task, so HTTP stays 200. No route change.

### 2. Fallback
- `DegradedEvent` (:695-699): `cache_key = None` for any reason, so no cache write. Add under :698 `turn.model = settings.degrade_model`. This saves luna, with `prompt_version` set.
- Cache key holds the answer model (:480) and a hit sets it (:557). Covered: `tests/chat_pipeline/test_cache_rules.py:46-48,76` (`answer_model_unavailable` -> no cache write).
- Ledger model comes from the body sent: `llm_gateway/transport.py:280` `model = str(body.get("model"))`. The fallback body must be built with `degrade_model`, and `request.model`/`role` must match (`gateway.py:61` raises ValueError otherwise).
- `answer_model_unavailable` then `retrieval_only`: status answering start, `degraded(answer_model_unavailable)`, status answering skipped (:711), status verifying skipped (:712), `degraded(retrieval_only)` (:791), `delta`+`citation` per source, `done(retrieval_only)` (:796). The gateway's own `degraded(retrieval_only)` is not forwarded (:697-698). `turn.model = None` (:713), status `complete`. Line 713 overrides the new line, so order is right.

### 3. Saved `model`
- `messages.model text` with no CHECK (`migrations/versions/0002_v3_schema.py:167`); written at `store.py:361`.
- GET routes do not select it: `src/conversations.py:52-53` `SELECT m.id, ... m.retrieval_degraded, m.steps, ...`.
- One reader: history, `store.py:62` `status = 'complete' AND model IS NOT NULL`. A luna answer joins history; Busy and retrieval-only do not.
- Nothing validates the value.

### 4. `test_busy.py::test_error_busy`
- `tests/unit/test_chat_route.py:35-41` `build_app(**deps)` already sets `app.state.chat`, `app.state.settings`, overrides `get_principal` and `limit_chat` (`# no app.state.valkey here`). `client_of` :44, `KEY` :32.
- `tests/chat_pipeline/support.py`: `build_deps(calls=..., gateway=...)` :405; `FakeGateway` :316; `FakeStore.saved` :170,196-198; `FakeBudget.settle` appends "settle" :401-402; `finish(deps)` :439.
- Least code: a `FakeGateway` subclass whose `stream` raises `Busy` before its first yield, `build_app`, POST, `await finish(app.state.chat)`, then assert `event: error`, `"code": "BUSY"` (space: `json.dumps`, `sse.py:29`), `"retryable": true`, `calls.count("settle") == 1`, `saved[0].status == "failed"`.
- `build_app` lives in a unit test module; import it from there or repeat its 6 lines.

### 5. Four new settings
| Place | Change |
|---|---|
| `backend/src/config.py` | 4 fields, `_env("LLM_MAX_INFLIGHT", default=100, gt=0)` etc., near :217-219 |
| `.env.example` | 4 lines near :149-152 (required by the project rule; `test_env_example_keys_are_read` :334-342 only fails on a key config does not read) |
| `docker-compose.yml` x-backend-env | 4 bare keys (`LLM_MAX_INFLIGHT:`) near :60-61 |
| `.env.integration` | none: optional keys with defaults (`SSE_PING_S` is not there) |
| `tests/conftest.py` TEST_ENV :21-40 | none: "for every required Settings key" |
| `test_settings.py` | add names to the `"0"` rejection list :93-101 and a defaults assert like :369-377 |
| `tests/compose`, `tests/ci` | no pin of these keys found (grep `x-backend-env\|BACKEND_ENV\|TURN_DEADLINE` in `tests/`: none) |

Pinning tests (quoted):
- `test_settings.py:342` `assert [key for key in unread if not key.endswith("_HOST_PORT")] == []`
- `test_settings.py:436` `assert set(example) - read - ports - KONG_ONLY_KEYS == set()`; :439-441 builds Settings from every `.env.example` value, so the 4 values must pass `gt=0`.
No test enforces that compose lists every Settings key (grep `docker-compose` in `backend/tests`, `tests/`: none does).

### 6. Docs and import rules
- `docs/repo-layout.md:21` lists the gateway modules one by one: add `breaker.py`, `shed.py` (E2-T12). No test reads it (grep `repo-layout` in `*.py`: none).
- `docs/testing.md:48` covers cassettes only; no change needed. `README.md:91-92` ("no api route calls it yet") is stale already, not this ticket.
- `tests/unit/test_import_rules.py:38-49`: `llm_gateway` must not import `src.chat_pipeline`, nor `retrieval` except `interfaces`/`types`; nothing imports `src.api`.
- `tests/test_import_boundary.py:17` `assert users == {"src/config.py", "src/llm_gateway/transport.py"}`: the string `kong_llm_base_url` must not appear in `breaker.py`/`shed.py`, not even in a comment.
- No module-list pin found (grep `gateway\.py|meter\.py|transport\.py` in docs, tests, scripts: none beyond repo-layout).

### 7. T13 leftovers
a. Why green: the test inserts `'2026-11-30 23:30:00-02'` (`tests/integration/test_llm_ledger.py:98`); without `AT TIME ZONE 'UTC'` (`0007_llm_ledger_columns.py:24`) `date_trunc` uses the session zone. Nothing sets one: `migrations/env.py:33` `connect_args={"timeout": ...}` only; grep of installed asyncpg (lock 0.31.0) `connect_utils.py`, `coreproto.pyx`, `connection.py` for `TimeZone|PGTZ` finds only `client_encoding`; compose and CI set no `TZ`/`PGTZ`. So the session takes the server default, expected UTC.
   Smallest change, after `database = new_database()` (:92):
   `_run_async(_execute(database, f"ALTER DATABASE \"{database}\" SET timezone = 'America/New_York'"))`
   `_execute` allows it (`tests/test_migrations.py:58` `isolation_level="AUTOCOMMIT"`, admin URL). The later alembic process opens a new session. 01:30 UTC 1 Dec is 20:30 30 Nov in New York, so without the cast `month` = 2026-11-01: red. `_execute` must be imported there if not already (the file already calls it at :95). The throwaway database keeps the setting from leaking. No new test function, so `test_service_gate.py:56` (`test_llm_ledger.py: 2`) stays.
b. `config.py:192` `_env("EMBED_DIM", default=1024, gt=0)` -> add `le=1024`. Reason: `0002_v3_schema.py:113` `embedding halfvec(1024),`; `test_v3_schema.py:654` pins it. No test sets a larger value (grep `embed_dim|EMBED_DIM`: only reads; `.env.example:116` is 1024; `docs/spikes/S-V1.md:12` says it stays 1024). Note: `halfvec(1024)` means smaller values also cannot be stored; the item asks only for the upper bound. Add one reject test (`EMBED_DIM=1025`).
c. Refuse cases: `tests/unit/test_cognito_jwt.py:363-379` (`test_bad_auth_settings_are_refused`, http and file). Accept case, next to it:
```python
def test_https_jwks_url_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "https://jwks.example.com/keys"
    monkeypatch.setenv("COGNITO_JWKS_URL", url)
    assert settings().jwks_url == url
```
Validator: `config.py:299-304` (`_http_url`); `jwks_url` :372.

## For the plan
- Files: `pipeline.py` (:360, :698-699, import), `config.py` (4 fields, `le=1024`), `.env.example`, `docker-compose.yml`, `docs/repo-layout.md`, `test_settings.py`, `tests/chat_pipeline/test_busy.py` (new), `test_llm_ledger.py`, `test_cognito_jwt.py`; gateway files belong to another part.
- `Busy` home: `src/errors.py` (`class Busy(FinAdvisorError): code = "BUSY"`, next to the others) or `llm_gateway`; both are importable by the pipeline.
- `config.py`, `.env.example`, `docker-compose.yml`, `test_settings.py` are shared files.
- Existing tests that go red: none. No test asserts the saved model after a fallback or a `code` list; `test_cache_rules.py:46` and `test_retrieval_only.py:82` `(saved.status, saved.model) == ("complete", None)` keep their expectation; defaults mean settings pins stay satisfied once `.env.example` keys exist in config.
- Traps:
  - Shed/queue must happen in `LLMGateway.stream` before `KongTransport.stream`, so nothing is filed as possibly billed for a turn that was never sent.
  - A repeat POST with the same Idempotency-Key replays the saved failed turn (`pipeline.py:305-306`, `if not opened.new: return await resume(...)`), though the error says `retryable`. Existing behaviour for every retryable code; a client retries with a new key.

## Decisions
- Leave `turn.model` = answer model on a Busy turn: status `failed` keeps it out of history and no GET returns it. Resetting it is not needed.
- No `.env.integration` or TEST_ENV entry.

## Unverified
- Nothing was run. The test database's default zone is expected to be UTC, not queried; the plan should run 7a red once with the cast removed, then restore the file.
- The event list in 1 is derived from the code; rerank stages depend on the fakes.
