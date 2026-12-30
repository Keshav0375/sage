# E2-T11 fastapi 0.168.1 probe (run, not read)

Run in a copy `/private/tmp/claude-501/s/498598513722/scratchpad/e2t11/` (`C/`) of the worktree at `c6484e5`. `V/` = `C/backend/.venv/lib/python3.12/site-packages/`. Python 3.12.16, Poetry 2.1.2 (own venv `/private/tmp/claude-501/s/498598513722/scratchpad/poetry212`; the system Poetry is 2.5.1 and was not used), `POETRY_VIRTUALENVS_IN_PROJECT=true`. No `.env` copied, no key, no paid call. Integration tests (132) were not run.

## 1 and 3. What does the pin do to the suite?
answer: Nothing changes. Unit 911 passed, 1 failed before and after; ruff and mypy clean before and after. No test that passed before fails after. 0 new warnings from fastapi or starlette.

evidence: commands, all in `C/backend`:
```
poetry install --with dev
.venv/bin/pytest -m "not integration" -q -p no:cacheprovider -rfEs      # Makefile test-unit plus -p/-rfEs
.venv/bin/ruff check .
.venv/bin/mypy src/
```
| run | unit | ruff | mypy src/ |
|---|---|---|---|
| before (fastapi 0.136.1) | 911 passed, 1 failed, 132 deselected, 4 warnings | All checks passed | Success, 41 source files; note: unused section(s) `jose.*`, `pgvector.*`, `sse_starlette.*` |
| after `poetry install` (0.168.1) | same | same | same, note: unused `jose.*`, `pgvector.*` |
| after `poetry sync` (sse-starlette removed from venv) | 911 passed, 1 failed | same | Success |
| after `git init && git add -A` in the copy, with `.gitignore` | 912 passed, 132 deselected, 4 warnings | not rerun | not rerun |

- The one failure is the copy not being a git checkout: `tests/test_check_no_litellm.py::test_real_repo_is_clean`: `fatal: not a git repository (or any of the parent directories): .git` / `check_no_litellm: git grep failed (exit 128)`.
- The 4 warnings are the same before and after: `src/db/rls.py:76: RuntimeWarning: coroutine 'AsyncMockMixin._execute_mock_call' was never awaited` (3 lifespan/tracing tests and `unit/test_cell_directory.py::test_signature_checked[None]`).
- Not run: `ruff format --check`.

## 2. What does the relock change?
answer: One package changed version (fastapi 0.136.1 to 0.168.1), one was removed (sse-starlette 3.4.4), none was added. 97 to 96 packages. starlette did not move (1.11.2).

evidence: `backend/pyproject.toml` edit: line 9 `fastapi = ">=0.115.0"` to `fastapi = "0.168.1"`; removed line 17 `sse-starlette = ">=2.0.0"` and `"sse_starlette.*",` from the mypy override. Then `poetry lock` ("Resolving dependencies... Writing lock file"), `poetry install --with dev` ("0 installs, 1 update, 0 removals: Updating fastapi (0.136.1 -> 0.168.1)"), later `poetry sync --with dev` ("Removing sse-starlette (3.4.4)"). Plain `install` leaves sse-starlette in an existing venv. `poetry check --lock` passed (deprecation warnings on `[tool.poetry.*]` only).

Full lock diff (comparison of every `[[package]]` with `tomllib` plus `diff`):
- `fastapi`: `version` 0.136.1 to 0.168.1; `python-versions` `>=3.10` to `>=3.11`; files/hashes; dependencies added `anyio>=4.1.0`, `opentelemetry-api>=1.44.0`; `starlette` `>=0.46.0` to `>=1.6.0`; `typing-extensions` `>=4.8.0` to `>=4.13.0`; extras changed (new `opentelemetry` extra, `httpx2`, `fastapi-cli>=0.0.32`).
- `sse-starlette` 3.4.4 block deleted (lock old :2800-2821).
- `content-hash` `c00c61c6...` to `90acca47...`.
- No other entry differs.
Lock copies: `/private/tmp/claude-501/s/498598513722/scratchpad/poetry.lock.old`, `/private/tmp/claude-501/s/498598513722/scratchpad/poetry.lock.new`.

## 4a. fastapi.sse in the installed 0.168.1
answer: `format_sse_event` is keyword-only and returns bytes; `KEEPALIVE_COMMENT = b": ping\n\n"`; the private name is `_PING_INTERVAL = 15.0`. A plain `async def` that returns `EventSourceResponse(generator)` with no `response_class` gets no built-in ping.

evidence:
- `V/fastapi/sse.py:165-207` `def format_sse_event(*, data_str: str | None = None, event: str | None = None, id: str | None = None, retry: int | None = None, comment: str | None = None) -> bytes:` (Annotated types shortened).
- `V/fastapi/sse.py:237` `KEEPALIVE_COMMENT = b": ping\n\n"`; `V/fastapi/sse.py:241` `_PING_INTERVAL: float = 15.0` ("Private but importable so tests can monkeypatch it.").
- `V/fastapi/sse.py:20,33` `class EventSourceResponse(StreamingResponse)`, `media_type = "text/event-stream"`.
- `V/fastapi/routing.py:90` imports `_PING_INTERVAL` by name; `:659` `with anyio.fail_after(_PING_INTERVAL):`, `:663` `await send_keepalive.send(KEEPALIVE_COMMENT)`.
- `V/fastapi/routing.py:439` `is_sse_stream = lenient_issubclass(actual_response_class, EventSourceResponse)`; `:579` `if is_sse_stream:`. The handler branch depends on the route's `response_class` only.
- `V/fastapi/routing.py:1171-1172` `route.is_sse_stream = is_generator and lenient_issubclass(response_class, EventSourceResponse)`.
- Measured with a silent source over 31 fake seconds (code in section 5, second file):

| route | `route.is_sse_stream` | result |
|---|---|---|
| async def returns `EventSourceResponse(gen)`, no `response_class` | False | no bytes (no ping) |
| async generator endpoint, `response_class=EventSourceResponse` | True | `[b": ping\n\n", b": ping\n\n"]` |
| async def returns a response, WITH `response_class=EventSourceResponse` | False | crashes: `ExceptionGroup('unhandled errors in a TaskGroup', [TypeError("'coroutine' object is not iterable")])` |

## 4b. Does FastAPI() have a telemetry parameter, and what does it record?
answer: Yes. All of `tracing`, `metrics`, `logs`, `operation_spans` default True. With only a global tracer provider, spans carry the exception class name and ERROR status, not the message or stack. With a global logger provider and `logs` on, a log record carries `exception.message` and `exception.stacktrace`.

evidence:
- `V/fastapi/applications.py:73-75` `telemetry: Annotated[TelemetryConfig | None, ...]`; `:81` `app = FastAPI(telemetry={"tracing": False})`.
- `V/fastapi/applications.py:1038-1049` defaults: `tracer_provider None, meter_provider None, logger_provider None, tracing True, metrics True, logs True, operation_spans True, auto_configure` = `FASTAPI_OTEL_AUTO_CONFIGURE == "true"`, `exclude None`.
- Accepted keys: `V/fastapi/telemetry/_api.py:42` `class TelemetryConfig(TypedDict, total=False)`, the same nine; `logs` doc: "Record validation failures and unhandled exceptions, including exception messages and stack traces. Defaults to `True`."
- `V/fastapi/telemetry/_asgi.py:187-211` `enabled()`: true only when a signal is on AND its provider is passed or globally configured.
- Spans: `V/fastapi/telemetry/_api.py:224-242` `record_exception=False, set_status_on_exception=False`, `span.set_attribute("error.type", _exception_type(exc))`.
- Logs: `V/fastapi/telemetry/_asgi.py:114-126` `request_telemetry.logger.emit(exception=exc, ... "http.server.request.exception" ...)`.
- Run (`/private/tmp/claude-501/s/498598513722/scratchpad/probe_tel.py`, `GET /boom` raising `ValueError("SECRET-MARKER")`, in-memory exporters; same with an `add_exception_handler(Exception, ...)` registered):

| setup | spans | logs |
|---|---|---|
| global tracer provider, telemetry default | `fastapi.dependencies`; `fastapi.endpoint` (`error.type: ValueError`, ERROR); `GET /boom` (status 500, `error.type: ValueError`, ERROR). No events, marker not in any span | none |
| plus global logger provider | same | `http.server.request.exception`, `exception.type: ValueError`, `exception.message: SECRET-MARKER`, stacktrace contains the marker, `http.route: /boom` |
| all four set False (both providers set) | none | none |

## 5. Does the SSE and fake-clock design work on it?
answer: Yes, all three tests pass: exactly two pings in 31 s of silence, `asyncio.timeout(60)` not fired at 59 s and fired at 61 s, and on disconnect the response task ends without error while the `create_task` turn keeps running and sees `request_id` = `rid-123`.

evidence: `.venv/bin/pytest -v -s -p no:cacheprovider tests/test_probe_sse.py` (http_request log lines left out):
```
tests/test_probe_sse.py::test_two_pings_in_31s
chunks after 31 s: [b': ping\n\n', b': ping\n\n']
PASSED
tests/test_probe_sse.py::test_timeout_60 PASSED
tests/test_probe_sse.py::test_disconnect_keeps_turn
response done: True turn done: False ctx: rid-123
PASSED
============================== 3 passed in 0.18s ===============================
```
Limits of the run: `create_app()` middleware and routes, but the lifespan was not run; ASGI driver only (no uvicorn, no socket); the file was run in `tests/` so the autouse `settings_env` applied. The probe files now sit in `/private/tmp/claude-501/s/498598513722/scratchpad/` (moved out of `C/backend/tests/`).

`tests/test_probe_sse.py` (119 lines):
```python
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
import structlog
from fastapi.sse import KEEPALIVE_COMMENT, EventSourceResponse

from src.main import create_app


class FakeClock:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        loop = asyncio.get_running_loop()
        self.now = loop.time()
        monkeypatch.setattr(loop, "time", lambda: self.now)

    async def advance(self, seconds: float, step: float = 0.5) -> None:
        for _ in range(round(seconds / step)):
            self.now += step
            for _ in range(10):
                await asyncio.sleep(0)


async def with_pings(source: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    pending = asyncio.ensure_future(anext(source))
    try:
        while True:
            timer = asyncio.ensure_future(asyncio.sleep(15))
            await asyncio.wait({pending, timer}, return_when=asyncio.FIRST_COMPLETED)
            timer.cancel()
            if pending.done():
                yield pending.result()
                pending = asyncio.ensure_future(anext(source))
            else:
                yield KEEPALIVE_COMMENT
    finally:
        pending.cancel()


async def start(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    state: dict[str, Any] = {"queue": asyncio.Queue(), "release": asyncio.Event()}

    async def turn() -> None:
        state["ctx"] = structlog.contextvars.get_contextvars().get("request_id")
        try:
            async with asyncio.timeout(60):
                await state["release"].wait()
            state["end"] = "released"
        except TimeoutError:
            state["end"] = "timeout"

    async def source() -> AsyncIterator[bytes]:
        while True:
            yield await state["queue"].get()

    async def route() -> EventSourceResponse:
        state["turn"] = asyncio.create_task(turn())
        return EventSourceResponse(with_pings(source()))

    app = create_app()
    app.post("/probe")(route)
    clock = FakeClock(monkeypatch)
    gone, out, body = asyncio.Event(), [], [b""]

    async def receive() -> dict[str, Any]:
        if body:
            return {"type": "http.request", "body": body.pop(), "more_body": False}
        await gone.wait()
        return {"type": "http.disconnect"}

    async def send(message: Any) -> None:
        out.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"}, "http_version": "1.1",
        "method": "POST", "scheme": "http", "path": "/probe", "raw_path": b"/probe",
        "query_string": b"", "root_path": "", "headers": [(b"x-request-id", b"rid-123")],
        "client": ("t", 1), "server": ("t", 80),
    }  # fmt: skip
    state.update(task=asyncio.create_task(app(scope, receive, send)), clock=clock, gone=gone)
    state["chunks"] = lambda: [m["body"] for m in out if m.get("body")]
    await clock.advance(0.5)
    assert out[0]["status"] == 200
    return state


async def test_two_pings_in_31s(monkeypatch: pytest.MonkeyPatch) -> None:
    s = await start(monkeypatch)
    await s["clock"].advance(30.5)  # 31 s since the start
    print("chunks after 31 s:", s["chunks"]())
    assert s["chunks"]() == [KEEPALIVE_COMMENT] * 2
    s["gone"].set()
    await s["clock"].advance(1)


async def test_timeout_60(monkeypatch: pytest.MonkeyPatch) -> None:
    s = await start(monkeypatch)
    await s["clock"].advance(58.5)
    assert "end" not in s
    await s["clock"].advance(2)  # 61 s since the start
    assert s["end"] == "timeout"
    s["gone"].set()
    await s["clock"].advance(1)


async def test_disconnect_keeps_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    s = await start(monkeypatch)
    s["gone"].set()
    await s["clock"].advance(1)
    print("response done:", s["task"].done(), "turn done:", s["turn"].done(), "ctx:", s["ctx"])
    assert s["task"].done() and s["task"].exception() is None
    assert not s["turn"].done()
    assert s["ctx"] == "rid-123"
    s["release"].set()
    await s["clock"].advance(1)
    assert s["end"] == "released"
```

`tests/test_probe_builtin_ping.py` (the three routes of 4a; `3 passed`, plus `RuntimeWarning: coroutine 'test_builtin_ping.<locals>.returned' was never awaited` from the crashing case):
```python
import asyncio

import pytest
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse

from tests.test_probe_sse import FakeClock


@pytest.mark.parametrize("kind", ["returned", "generator_rc", "coroutine_rc"])
async def test_builtin_ping(monkeypatch: pytest.MonkeyPatch, kind: str) -> None:
    async def silent():
        await asyncio.Event().wait()
        yield b"x"

    async def returned():
        return EventSourceResponse(silent())

    app = FastAPI()
    if kind == "generator_rc":
        app.post("/p", response_class=EventSourceResponse)(silent)
    else:
        kw = {"response_class": EventSourceResponse} if kind == "coroutine_rc" else {}
        app.post("/p", **kw)(returned)
    clock, out, body = FakeClock(monkeypatch), [], [b""]

    async def receive():
        if body:
            return {"type": "http.request", "body": body.pop(), "more_body": False}
        await asyncio.Event().wait()

    async def send(m):
        out.append(m)

    scope = {"type": "http", "asgi": {"spec_version": "2.3"}, "method": "POST", "path": "/p",
             "query_string": b"", "headers": [], "root_path": ""}
    task = asyncio.create_task(app(scope, receive, send))
    await clock.advance(31)
    route = app.router.routes[-1]
    print(kind, "is_sse_stream", route.is_sse_stream, "task_done", task.done(),
          "exc", repr(task.exception()) if task.done() else None,
          "bodies", [m.get("body") for m in out if m.get("body")])
    task.cancel()
```

## Worktree
`git -C context/.runtime/sde/worktrees/E2-T11 status --short`: empty before and after.

## Not found
- A fastapi or starlette warning after the bump: searched the pytest warnings summary of the unit run.
- A test that changes result with the bump: compared the unit, ruff and mypy logs (`/private/tmp/claude-501/s/498598513722/scratchpad/unit-before.log`, `unit-after.log`).
- Not checked: integration tests, `ruff format --check`, Docker image build, whether the app's Langfuse setup configures a global OTel provider.
