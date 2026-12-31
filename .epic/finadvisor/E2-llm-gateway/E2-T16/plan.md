# E2-T16 plan

Code: `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T16/` (`dff6d7f`). `B/` = `backend/`. `R/` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T16/research/`. Line numbers are of that commit.

## Criteria
1. Forged headers reach neither a route nor `/llm/*` -> `B/tests/unit/test_edge.py::test_forged_headers` (unit)
2. 16,385 bytes, declared and chunked: 413, no gateway call; 16,384 not refused -> `B/tests/unit/test_edge.py::test_body_limit` (unit)
3. Fuse: 4th chat 429 with `Retry-After`, other groups, `/healthz`, next minute pass -> `B/tests/unit/test_edge.py::test_fuse` (unit)
4. UUID `X-Request-Id` echoed, bad one replaced and not logged -> `B/tests/unit/test_edge.py::test_request_id` (unit)
5. `: ping` through the full app before the stream ends -> `B/tests/unit/test_edge.py::test_ping_arrives` (unit)
6. `run_api` passes `timeout_keep_alive=305`, `workers=API_WORKERS` -> `B/tests/test_entrypoint.py::test_api_keep_alive_and_workers` (unit)
7. No `BaseHTTPMiddleware` / old names in `B/src`; `backend-gate` passes -> no pytest: a static grep (command 6 below) proves the first; only GitHub runs `backend-gate`, so it is read on the PR checks.
8. Old middleware tests gone, context binding works -> `B/tests/test_logging.py::test_contextvars_binding` (unit, exists, unchanged)
9. Defaults 600, 600, 1200, 16384, 1; 0 fails at boot -> `B/tests/test_settings.py::test_edge_settings` (unit)

Changed-line gate (90%), no criterion -> `test_edge.py::test_disconnect_while_body_is_read`, `::test_failure_after_response_start` (unit).

## Edits (in order)

### test-writer (tests first; all unit, no `integration` marker)

1. `B/tests/unit/test_edge.py` (new). Reuse `build_app`, `client_of` (`tests.unit.test_chat_route`), `build_deps`, `FakeGateway`, `PRINCIPAL`, `finish`, `spin` (`tests.chat_pipeline.support`), `build_settings`, `gateway_over`, `sse_reply` (`tests.llm_gateway.support`). Set env with `monkeypatch.setenv` BEFORE `build_app`. Every chat POST needs `Idempotency-Key` (a new one per call).
   - `test_forged_headers` (c1): add `GET /echo` returning `dict(request.headers)`. Send, mixed case, `X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User`, `TraceParent`, `X-FA-Tenant-Hash`, `X-FA-Not-Listed` (a second `X-FA-*` name that no code lists, so a strip of exact names goes red), plus `X_User_Id` (the `_` fold), each with a value holding `forged`, and one control header. None of the seven arrives, the control does. Then `POST /v1/chat` with the same headers on `build_app(gateway=gateway_over(build_settings(), handler))`; `handler` records each request and returns `sse_reply(...)`. Captured list not empty; `forged` in no captured header value or body; `x-fa-request-id` equals the response's `X-Request-Id`.
   - `test_body_limit` (c2): `build_app(calls=calls)`; raw `b'{"message":"' + b"a" * (n - 14) + b'"}'` (exactly n bytes; the message stays under the pipeline's cap, so only the edge can refuse), `content-type: application/json`. Declared: `content=bytes`. Chunked: `content=` an async generator that yields `raw[i:i + 4096]` for `i in range(0, n, 4096)` (5 parts for 16385, 4 for 16384, each far under the limit), because a limit applied per chunk must go red (a one-part body passes such a bug); 200 for 16384 also proves that the replay joins the parts. Assert the sent request has no `content-length`. n=16385 both ways: 413, `INPUT_TOO_LONG`, `retryable` false, `request_id` set, `calls == []`. n=16384 both ways: 200.
   - `test_fuse` (c3): env `RATE_LIMIT_FUSE_CHAT_PER_MIN=6`, `_RESUME_PER_MIN=1`, `_OTHER_PER_MIN=2`, `API_WORKERS=2`. `clock = [6015.7]`; `monkeypatch.setattr("src.api.edge.monotonic", lambda: clock[0])` (never patch `time.monotonic`). In order: 5 x `/healthz` 200; 3 chats 200; 4th 429 `RATE_LIMITED`, `retryable` true, `Retry-After` `"45"`; events GET of a uuid not 429, second 429 (own group, floor of 1); `GET /v1/nothing` not 429 (so `/healthz` was not counted), second 429; pop the `get_principal` override, chat still 429 (before the token check), restore it; `clock[0] += 60`, chat 200.
   - `test_request_id` (c4): `configure_logging(json_output=True)` and `capsys`, as `B/tests/test_logging.py:40-48`. A lower- and an upper-case UUID come back as sent. Bad values, each with its own marker or its own UUID: `"MARKER" * 100`, `"MARKER-not-a-uuid"`, `"{<uuid>}"`, `"urn:uuid:<uuid>"`, `"<uuid>\x01"`: the returned id is another canonical UUID, the marker or uuid text is not in the output (check the uuid itself, JSON escapes `\x01`), `http_request` is. If httpx refuses the control character, drive the app with raw ASGI as in the ping test. The header is also on 413 (16,385-byte chat), 429 (`_OTHER_PER_MIN=1`, second `/v1/nothing`) and 500 (added `GET /boom` raising).
   - `test_ping_arrives` (c5): copy `R/probe/whole_ping_test.py.txt` as written (raw ASGI, `FakeClock`, `FakeGateway(pause_at=0)`; `httpx.ASGITransport` cannot prove it).
   - `test_disconnect_while_body_is_read`: bare `EdgeMiddleware(stub)`; scope `type=http`, `method=POST`, `path=/v1/chat`, `headers=[]`, `app=SimpleNamespace(state=SimpleNamespace(settings=build_settings()))`; `receive` gives a body part with `more_body=True`, then `http.disconnect`. Nothing sent, stub not called.
   - `test_failure_after_response_start`: bare `EdgeMiddleware(stub)`, path `/stream`; stub sends start 200, one body with `more_body=True`, raises `RuntimeError`. The await does not raise; last message is `{"type": "http.response.body", "body": b"", "more_body": False}`; `capture_logs` events are `["http_request", "unhandled_error"]`.
2. `B/tests/test_entrypoint.py`: at `:45` add `"timeout_keep_alive": 305` to the dict (red today without it). Add `test_api_keep_alive_and_workers`: `API_WORKERS=3`, patch `uvicorn.run` as at `:43`, assert `workers == 3`, `timeout_keep_alive == 305` (c6).
3. `B/tests/test_settings.py`: `test_edge_settings`, same shape as `test_rate_limit_settings` (`:198-208`): `rate_limit_fuse_chat_per_min` 600, `rate_limit_fuse_resume_per_min` 600, `rate_limit_fuse_other_per_min` 1200, `request_max_bytes` 16384, `api_workers` 1; the same five values in `_env_example()`; `"0"` raises `ValidationError` naming each key (c9).
4. `B/tests/test_logging.py`: delete `:130-145` (both `test_request_context_middleware_*`) (c8).
5. `B/tests/unit/test_cell_directory.py:103,110` and `B/tests/unit/test_cognito_jwt.py:425,429`: replace `"req-9"` with a module constant holding a canonical UUID. Reason: a non-UUID id is now replaced. Leave `test_cognito_jwt.py:492` as is; edit 7 keeps it green.
6. `B/tests/unit/test_chat_route.py`: after `:62` add `app.state.settings = app.state.chat.settings.model_copy(update={"request_max_bytes": 32768})`. Reason: the 16,384-byte message is a 16,398-byte body; the edge must let it pass so the pipeline (`deps.settings`, still 16384) tests the message size.

Then `ruff format` the touched tests (the `:45` line is over 100 characters).

### editor

7. `B/src/observability/logging.py`, ONE item, both lines together: `:30` `logger_factory=structlog.WriteLoggerFactory()` and `:31` `cache_logger_on_first_use=False`. Reason: this ticket allows 2 worker processes and `PrintLogger` glues their JSON lines (measured); the factory alone turns 9 unit tests red (a cached logger holds a closed `capsys` file). In the same file delete `RequestContextMiddleware` (`:40-48`) and the imports `uuid`, `BaseHTTPMiddleware`, `RequestResponseEndpoint`, `Request`, `Response`. Keep `bind_request_context` (c7, c8).
8. `B/src/config.py`, after `:205`, all `int = _env(KEY, default=..., gt=0)`: `rate_limit_fuse_chat_per_min` (`RATE_LIMIT_FUSE_CHAT_PER_MIN`, 600), `rate_limit_fuse_resume_per_min` (`..._RESUME_...`, 600), `rate_limit_fuse_other_per_min` (`..._OTHER_...`, 1200), `request_max_bytes` (`REQUEST_MAX_BYTES`, 16384), `api_workers` (`API_WORKERS`, 1). Comments: fuse = per task and minute, ESTIMATE, each process takes its share; `request_max_bytes` = largest `/v1` body AND the question cap, so raising it raises that cap (the OR-word search fails with `stack depth limit exceeded` from about 14,600 words); `api_workers` = the deploy sets the vCPU count. No `le=` (c9).
9. `B/src/api/edge.py` (new): start from `R/probe/whole_edge.py.txt` (ruff, format, mypy clean), public name `class EdgeMiddleware` with `__init__(self, app: ASGIApp)`. Keep its order: non-http passes; strip headers in place; request id and `bind_request_context`; wrapped `send`; for `/v1/` only, settings from `scope["app"].state.settings`, fuse, then body limit; app; `except Exception` without re-raise. Add one "why" comment at the body read: it is counted before the app is called, because inside the app `ChatRoute` would turn a refusal into 422 or 503. No comment may name `BaseHTTPMiddleware` (c1-c5, c7).
10. `B/src/main.py`: import `from src.api.edge import EdgeMiddleware`; replace `:161-162` with `app.add_middleware(EdgeMiddleware)`; delete `request_logging_middleware` (`:217-249`); `:35` imports only `configure_logging`; drop `time`, `Callable`, `Coroutine`, `Any`, `Response`. Keep `unhandled_exception_handler` (errors outside the edge's `try`) (c7).
11. `B/src/auth/principal.py:126-127`: the comment is now wrong. New: caller named by tenant and hash, never a raw user id (arch 09 9.2); the edge adds `request.state.log_ids` to its request and error lines. Code unchanged.
12. `B/src/chat_pipeline/pipeline.py`: delete `MAX_MESSAGE_BYTES` (`:75`); `:291` compares with `deps.settings.request_max_bytes`. One source for the cap (only reader of the constant).
13. `B/src/entrypoint.py`: `:70` `uvicorn.run(..., workers=settings.api_workers, timeout_keep_alive=305)` with a comment "above the ALB idle timeout of 300 s"; `:35` help `"serve the HTTP API (API_WORKERS uvicorn processes)"` (c6).
14. `.env.example`, after `:152`: the five keys with their defaults and a short comment each (the `REQUEST_MAX_BYTES` one says it is the question cap too) (c9).
15. `docker-compose.yml` `x-backend-env`, after `RATE_LIMIT_TENANT_PER_MIN:` (`:62`): five bare `KEY:` lines.
16. `README.md:142`: `# serve the API: 0.0.0.0, API_WORKERS uvicorn processes (default 1)`.
17. `docs/repo-layout.md`, after `:13`: row for `backend/src/api/edge.py` (api edge: forged headers, request id, body limit, fuse, access log; E2-T16).

## Also touched
Edits 14-17. No change: `.env.integration`, `B/tests/conftest.py`, `test_service_gate.py`, `tests/ci`, `check_compose.sh`, workflows, Dockerfile, Makefile, `docker-compose.override.yml`, `poetry.lock`, migrations (all five keys have defaults). Same-file risk: E2-T12 and E2-T13 also edit `config.py` and compose; the execution plan keeps them apart.

## Commands to prove it
Each runs as `python3 /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T16 -- <cmd>`; on exit 3 run the same command again.

Unit (no service):
1. `sh -c 'cd backend && poetry install --with dev'`
2. `sh -c 'cd backend && poetry run pytest tests/unit/test_edge.py tests/test_entrypoint.py tests/test_logging.py tests/test_settings.py tests/unit/test_chat_route.py tests/unit/test_cell_directory.py tests/unit/test_cognito_jwt.py tests/unit/test_import_rules.py -q'`
3. `make test-unit` (research: 981 before, 979 with source edits, before the new tests)
4. `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`
5. `python3 -m unittest discover -s tests/ci -p "test_*.py"`
6. `sh -c '! git grep --untracked -nE "BaseHTTPMiddleware|RequestContextMiddleware|request_logging_middleware" -- backend/src && ! git grep --untracked -n MAX_MESSAGE_BYTES -- backend'`
7. `sh -c 'cd backend && set -a && . ../.env.integration && set +a && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py && cd .. && bash scripts/check_no_litellm.sh'`
8. After the commit: `sh -c 'cd backend && poetry run pytest -m "not integration" --cov --cov-fail-under=0 --cov-report=xml -q && poetry run diff-cover coverage.xml --compare-branch=origin/master --fail-under=90'`

Integration (needs Docker; none is new, this is regression only):
- `... run E2-T16 --slot integration -- make test-integration`
- `... run E2-T16 --slot compose -- bash tests/compose/check_compose.sh` (compose env changed)

If local Docker answers, take the result from these; else take it from the PR checks (`backend-gate`, `compose-gate`). Do not restart, quit or reset Docker, and stop no process this ticket did not start. (`docker info` answered within 8 s during planning.) After the PR, wait for every gate (D14).

## Out of scope
Access log field whitelist and client IP (E7-T18); ALB rules and WAF (E7); per-user and per-tenant limits (E2-T14); Kong routes (E2-T5); arch text edits; an upper bound on `REQUEST_MAX_BYTES`; the endless worker restart when every worker refuses to boot.

## Decisions
Research decisions 1-10 are planned as written; the code read for this plan contradicts none.
- ASSUMPTION: `test_fuse` sets env variables instead of research's `model_copy`, so the key names are tested too.
- ASSUMPTION: `_RESUME` and `_OTHER` are set low in `test_fuse`, so the group split, the floor of 1 and the uncounted `/healthz` can each fail.
- Plan-check smaller notes (attempt 1, row 12): the `/llm` half of `test_forged_headers` stays as a regression guard, since criterion 1 asks for it though the edge cannot turn it red (`transport.py:62` builds those headers from ids); no change for mixed case, since ASGI header names are lower case, so there is no gap.
- Effects to expect: the longest message over HTTP is now 16,370 bytes; the fixed 500 gains `X-Request-Id`.
- Executor follow-ups: arch `08#83` row 4 should say the api counts the bytes; E7 deploy must not rely on the process exiting when `API_WORKERS > 1`.

### PR text
`ship.py` writes a fixed PR body, so the executor puts this in the commit message and posts it with `gh pr comment <url> --repo Keshav0375/FinAdvisor --body "..."` once the PR exists:

> Body limit: the api counts the bytes in its own ASGI middleware (`backend/src/api/edge.py`). Starlette `max_body_size` was measured (starlette 1.11.2, fastapi 0.168.1) and not used: with a declared `Content-Length` it answers plain text "Content Too Large", and a chunked body over the limit becomes 422 `INVALID_REQUEST` in `ChatRoute`. Neither is our error shape. Our count returns 413 `INPUT_TOO_LONG` with `request_id` in both cases.
