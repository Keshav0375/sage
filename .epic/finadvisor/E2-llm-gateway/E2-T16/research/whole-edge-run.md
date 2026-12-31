# E2-T16 The three parts together: what goes red on the unit suite, and what makes it green

## Answer

- One `EdgeMiddleware` does all the jobs. ruff check, ruff format --check and mypy src/ are clean with it.
- Source edits, no test edit: **8 red**, exactly the list of `callers-tests-guards.md` section 2 (with
  `test_entrypoint.py:45` from section 1). The smallest test edits give **979 passed** (baseline 981, 2 deleted).
- **New, not predicted: `structlog.WriteLoggerFactory()` breaks 9 tests** (`ValueError: I/O operation on closed
  file`), also on the unedited source. Smallest fix: `cache_logger_on_first_use=False`. 979 passed, and the
  `edge.log` monkeypatch is then not needed.
- After a started response, today's app and the edge both send the terminating chunk. Today then closes the
  connection and logs 2 error lines; the edge keeps it open and logs 1.

## Evidence

Runs of 2026-12-31 on a copy of the whole worktree (not `backend/` only: several tests read repo-root files),
own throwaway `git init` for `check_no_litellm.sh`, clean environment, no network beyond 127.0.0.1, no Docker.
Python 3.12.16, fastapi 0.168.1, starlette 1.11.2, uvicorn 0.47.0, structlog 25.5.0. Imported source printed
once: `.../scratchpad/whole_edge/run-1798731378/repo/backend/src/__init__.py`. Raw output per stage:
`/private/tmp/claude-501/s/498598513722/scratchpad/whole_edge/run-1798731378/out/` (not durable). Scripts that
made the edits and runs (durable): `probe/whole/run_all.py`, `probe/whole/fix_run.py`.

### The edge (`probe/whole_edge.py.txt`)

One class, wired by `app.add_middleware(EdgeMiddleware)`: in-place header strip, strict UUID id, bind, wrapped
send, fuse, body limit, fixed 500 with `X-Request-Id`, `unhandled_error` with `exc_info=True` and `log_ids`,
`http_request`. A grep of the copy's `src` for `BaseHTTPMiddleware|RequestContextMiddleware|
request_logging_middleware|MAX_MESSAGE_BYTES|workers=1|app.middleware(` finds nothing. The five settings exist
(`RATE_LIMIT_FUSE_{CHAT,RESUME,OTHER}_PER_MIN`, `REQUEST_MAX_BYTES`, `API_WORKERS`).

Source edit state: ruff check `All checks passed!`; format `175 files already formatted`; mypy
`Success: no issues found in 53 source files`.

### Unit suite (`pytest -m "not integration" -q`, as `make test-unit`)

| State of the copy | Factory, cache | Result |
|---|---|---|
| baseline | Print, on | 981 passed |
| baseline | Write, on | **9 failed**, 972 passed |
| src edits, no test edit | Print, on | **8 failed**, 973 passed |
| src edits, no test edit | Write, on | **16 failed**, 965 passed |
| src + test edits | Print, on | 979 passed |
| src + test edits | Write, on | **9 failed**, 970 passed |
| src + test edits | Write, **off** | 979 passed |
| same, `edge.log` patch removed | Write, **off** | 979 passed |
| src + test edits | Write with a stdout proxy, on | 979 passed |

No skip in any run. 155 deselected: the `integration` tests (need Postgres, Valkey, Kafka, Kong or Docker) were
not run: all of `tests/integration/`, `tests/test_probes_integration.py`, and the marked tests in
`tests/test_migrations.py` and `tests/helpers/test_race_harness.py`.

### Red after the src edits, no test edit (Print)

| Test | Assert line and error | Section 2 |
|---|---|---|
| `test_entrypoint.py::test_api_serves_on_all_interfaces_with_one_process` | `:45` kwargs now hold `timeout_keep_alive: 305` | listed (section 1) |
| `test_logging.py::test_request_context_middleware_sets_request_id` | `:135` `== "custom-req-id"`, got a uuid | listed |
| `unit/test_cell_directory.py::test_cached_principal_of_another_cell_gets_421` | `:106` `request_id` uuid != `req-9` | listed |
| `unit/test_chat_route.py::test_http_errors` | `:73` `assert 413 == 200` | listed |
| `unit/test_cognito_jwt.py::test_missing_or_bad_credentials_are_401` x3 | `:440` `request_id` uuid != `req-9` | listed |
| `unit/test_cognito_jwt.py::test_logs_name_the_caller_by_tenant_and_user_hash_only` | `:492` `not enough values to unpack (expected 5, got 2)` | listed |

Nothing listed stayed green, and nothing else went red.

### Smallest test edits (all green with Print, or with Write and the cache off)

1. `tests/test_entrypoint.py:45`: add `"timeout_keep_alive": 305` to the expected kwargs (then `ruff format`).
2. `tests/test_logging.py:130-145`: delete both middleware tests (only the first is red; the ticket removes both).
3. `tests/unit/test_cell_directory.py:103,110`: `"req-9"` becomes `RID = "00000000-0000-4000-8000-000000000009"`.
4. `tests/unit/test_cognito_jwt.py:425,429`: the same `RID`.
5. `tests/unit/test_cognito_jwt.py`: `from src.api import edge`, and after `:482`
   `monkeypatch.setattr(edge, "log", structlog.get_logger())` (keep the `main` one). Needed only while loggers
   are cached.
6. `tests/unit/test_chat_route.py`, after `:62`:
   `app.state.settings = app.state.chat.settings.model_copy(update={"request_max_bytes": 32768})`.

After `ruff format .` on these: ruff check, format check and mypy are clean.

### `test_logs_name_the_caller_by_tenant_and_user_hash_only` (cache on)

| | full run | alone |
|---|---|---|
| no `edge.log` patch | **red** (Print and Write) | green (Print and Write) |
| with the patch | green | green (run with Print) |

### PrintLoggerFactory against WriteLoggerFactory

Red with `Write` and the cache on, green with `Print` (same edit state):
- `test_entrypoint.py`: `test_migrate_upgrades_to_head_with_the_repo_alembic_ini`,
  `test_invalid_config_logs_field_names_and_types_but_never_values`,
  `test_migrate_turns_on_the_unversioned_schema_check`,
  `test_migrate_refuses_a_schema_sql_database_with_one_clear_line`,
  `test_migrate_failure_is_nonzero_and_hides_the_password`,
  `test_migrate_failure_never_logs_the_statement_or_the_driver_message`,
  `test_migrate_failure_logs_the_revision_line[error0-None-3]` and `[error1-42P07-5]`:
  `ValueError: I/O operation on closed file.`
- `unit/test_chat_route.py::test_frozen_database`: `:149` via `:49`, `assert 500 == 503` (the cached `chat.log`
  writes to a closed capture file inside `ChatRoute`'s handler). It stays green while `test_http_errors` is red
  at `:73`, because that run never reaches the log line that caches the logger.

Cause: `WriteLogger` keeps `sys.stdout` as it is when the logger is made (`structlog/_output.py:160`), and a
cached logger made under `capsys` keeps the closed capture file. `PrintLogger` uses the `stdout` imported at
module load (`:17,56`).

Fixes measured, both 979 passed:

| Fix | Change | Note |
|---|---|---|
| **A (smallest)** | `cache_logger_on_first_use=False` in `configure_logging` | one word; `capture_logs` then works unpatched; each log call assembles the logger again (`_config.py:237-240,385-389`), cost not measured |
| B | `WriteLoggerFactory(file=cast(TextIO, _Stdout()))`, `_Stdout` looks up `sys.stdout` at each write | about 12 lines, keeps the cache; ruff E501 on my docstring only (101 > 100), format and mypy clean |

`WriteLogger.msg` is one `write(message + "\n")` then `flush()` (`_output.py:216-218`), against `print()` in
`PrintLogger` (`:110`). The glued-line measurement is in `order-sse-workers.md`; it was not repeated here.

### `: ping` test (`probe/whole_ping_test.py.txt`, 57 lines)

Raw ASGI driver on the full `create_app()`, `FakeClock`, `FakeGateway(pause_at=0)`: `1 passed in 0.22s`; ruff
check and format clean. With a buffering middleware added in front (`probe/whole/test_whole_ping_buffered.py`):

```
tests/unit/test_whole_ping.py:48: in test_ping_arrives
    assert b": ping\n\n" in received()
E   AssertionError: assert b': ping\n\n' in b''
1 failed in 0.25s
```

### Exception after the response started, real uvicorn socket (`probe/whole/socket_probe.py`)

HTTP/1.1 keep-alive request, uvicorn default log config, `lifespan="off"`.

`/v1/late` (chunked stream that raises after one chunk):

| | Today | Edge |
|---|---|---|
| end of the raw bytes | `d\r\ndata: first\n\n\r\n0\r\n\r\n` | `d\r\ndata: first\n\n\r\n0\r\n\r\n` |
| server closes the connection | **yes** | **no**; a second `GET /healthz` on it got `HTTP/1.1 200 OK` |
| error records | **2**: `unhandled_error` with `"detail": "SECRET-EXC-TEXT"`, and `ERROR: Exception in ASGI application` | **1**: `unhandled_error` |
| `request_id` in the error line | no | yes |

So today also ends the body properly (Starlette `middleware/base.py:251` sends the empty last chunk). The
edge's one line still holds the exception text, inside the traceback (`exc_info=True`, "as today").

`/v1/late-length` (a stream with `content-length: 100` that raises after 12 bytes):

| | Today | Edge |
|---|---|---|
| raw bytes | headers, `data: first\n\n`, then close | the same |
| error records | 2 | **3**: edge, `main.unhandled_exception_handler`, uvicorn |

There the edge's empty last body raises `RuntimeError: Response content shorter than Content-Length`
(`httptools_impl.py:551`) out of the `except` block.

## For the plan

- Take `probe/whole_edge.py.txt` as `backend/src/api/edge.py` and `probe/whole_ping_test.py.txt` as
  `test_edge.py::test_ping_arrives`.
- Source edits run here: `main.py` (import, `add_middleware`, drop `request_logging_middleware`, `time`,
  `Callable`, `Coroutine`, `Any`, `Response`), `observability/logging.py`, `entrypoint.py` (help text,
  `workers`, `timeout_keep_alive`), `config.py`, `chat_pipeline/pipeline.py:75,291`, `.env.example`,
  `docker-compose.yml`, new `api/edge.py`. `README.md:142` and `docs/repo-layout.md` were not touched.
- The `WriteLoggerFactory` change **must** come with `cache_logger_on_first_use=False` (or fix B). Without one,
  9 tests are red.
- With fix A, drop test edit 5.
- Trap, not reached by the app: a response with `Content-Length` that fails mid-body gives 3 error lines. A grep
  of `backend/src` finds no `content-length`. No code for it.

## Decisions

- Recommend fix A: one word, no new class, and it removes the `capture_logs` order trap. Take B only if the
  per-call logger cost matters; it was not measured.
- Kept today's 429 text of `api/rate_limit.py` ("Too many requests. Try again later.") for the fuse.
- ASSUMPTION: copying the whole worktree counts as the "copy of the backend".

## Unverified

- Integration tests, Docker image, Linux, `check_compose.sh`, `tests/ci` and coverage were not run.
- The five other `test_edge.py` criteria and `test_edge_settings` were not written; only the ping test.
- `API_WORKERS=2` with fix A or B was not run with real processes (by the source both write once per line).
- Integration tests under the edge: a grep of `tests/integration` finds no `X-Request-Id`, `req-N` or 16384
  pin, but they were not run.
