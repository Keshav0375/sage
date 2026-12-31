"""E2-T16 body limit probe. Run with cwd = a copy of backend/; argv[1] = output file."""

from __future__ import annotations

import asyncio
import functools
import json
import logging
import os
import re
import signal
import sys
import uuid

signal.alarm(600)  # hard time limit of the whole run
sys.path.insert(0, os.getcwd())
from tests.conftest import TEST_ENV  # noqa: E402

os.environ.update(TEST_ENV)

import fastapi  # noqa: E402
import h11  # noqa: E402
import httptools  # noqa: E402
import httpx  # noqa: E402
import starlette  # noqa: E402
import structlog  # noqa: E402
import uvicorn  # noqa: E402
from body_limit_sketch import BodyLimitMiddleware  # noqa: E402
from starlette.middleware import Middleware  # noqa: E402
from starlette.middleware.body_limit import (  # noqa: E402
    RequestBodyLimitMiddleware,
    _RequestBodyTooLarge,
)

import src.api.chat as chat_mod  # noqa: E402
import src.main as main  # noqa: E402
from src.api.envelope import error_response  # noqa: E402
from src.api.rate_limit import limit_chat  # noqa: E402
from src.auth.principal import get_principal  # noqa: E402
from src.observability.logging import bind_request_context  # noqa: E402
from tests.chat_pipeline.support import (  # noqa: E402
    PRINCIPAL,
    FakeGateway,
    build_deps,
    finish,
)

LIMIT = 16_384
REC: dict = {}
RESULTS: dict[tuple[str, str], dict[str, list[str]]] = {}
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def reset() -> None:
    REC.clear()
    REC.update(app=0, inner=[], calls=[], route=[], logs=[], max_chunk=0)


def capture(_logger: object, _method: str, event: dict) -> dict:
    REC.get("logs", []).append(event.get("event"))
    raise structlog.DropEvent


class Capture(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        REC.get("logs", []).append(record.getMessage()[:60])


structlog.configure(processors=[capture], cache_logger_on_first_use=False)

_answer, _resume = chat_mod.answer, chat_mod.resume


async def answer(*a, **k):
    REC["route"].append("answer")
    return await _answer(*a, **k)


async def resume(*a, **k):
    REC["route"].append("resume")
    return await _resume(*a, **k)


chat_mod.answer, chat_mod.resume = answer, resume


class Spy:
    """Outside the whole app: did the server call the app, and how big were the chunks."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        REC["app"] += 1

        async def spied():
            message = await receive()
            REC["max_chunk"] = max(REC["max_chunk"], len(message.get("body", b"")))
            return message

        await self.app(scope, spied, send)


class InnerSpy:
    """Innermost user middleware: what the routing layer sent."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def spied(message):
            if message["type"] == "http.response.start":
                REC["inner"].append(message["status"])
            await send(message)

        await self.app(scope, receive, spied)


class ReqId:
    """Stand-in for the request id of the new edge middleware."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            bind_request_context(request_id=str(uuid.uuid4()))
        await self.app(scope, receive, send)


async def envelope_413(request, exc):
    return error_response(413, "INPUT_TOO_LONG", "The request is too large.", False)


def build(variant: str, stack: str):
    if variant.startswith("a"):
        real = main.FastAPI
        main.FastAPI = functools.partial(real, max_body_size=LIMIT)
        app = main.create_app()
        main.FastAPI = real
        assert app.max_body_size == LIMIT
    else:
        app = main.create_app()
    if variant.startswith("b"):
        app.add_middleware(RequestBodyLimitMiddleware, max_body_size=LIMIT)  # D10 form
    if stack == "target":  # no BaseHTTPMiddleware, as the ticket ends
        keep = [m for m in app.user_middleware if m.cls is RequestBodyLimitMiddleware]
        app.user_middleware = [Middleware(ReqId), *keep]
    if variant == "c":
        app.user_middleware.append(Middleware(BodyLimitMiddleware, max_bytes=LIMIT))
    app.user_middleware.append(Middleware(InnerSpy))
    if variant.endswith("2"):
        app.add_exception_handler(413, envelope_413)
    fresh(app)
    app.dependency_overrides[get_principal] = lambda: (REC["calls"].append("principal"), PRINCIPAL)[1]
    app.dependency_overrides[limit_chat] = lambda: None
    return app


def fresh(app, **over) -> None:
    calls: list[str] = []
    app.state.chat = build_deps(calls=calls, **over)
    app.state.settings = app.state.chat.settings
    REC["deps_calls"] = calls


def body_of(n: int) -> bytes:
    body = b'{"message":"' + b"a" * (n - 14) + b'"}'
    assert len(body) == n
    return body


def short_body(text: str) -> str:
    if "event: " in text:
        return "SSE " + ",".join(dict.fromkeys(re.findall(r"event: (\w+)", text)))
    return UUID_RE.sub("<uuid>", text.strip())[:170]


def note(variant: str, case: str, where: str, seen: str, extra: str = "") -> None:
    deps = [c for c in REC.get("deps_calls", []) if c in ("open_turn", "gateway")]
    line = (
        f"{seen} || app_called={REC['app']} route={REC['route']} deps={deps}"
        f" principal={'principal' in REC['calls']} inner_sent={REC['inner']}"
        f" logs={sorted(set(map(str, REC['logs'])))}{extra}"
    )
    RESULTS.setdefault((case, variant), {}).setdefault(line, []).append(where)


async def asgi_cases(variant: str, stack: str) -> None:
    async def chunks(data: bytes):
        for i in range(0, len(data), 4096):
            yield data[i : i + 4096]

    small = body_of(40)
    cases = {
        "declared_16385": dict(content=body_of(16385)),
        "chunked_16385": dict(content=16385),
        "declared_16384": dict(content=body_of(16384)),
        "chunked_16384": dict(content=16384),
        "cl_too_small": dict(content=body_of(16385), cl="100"),
        "cl_too_large_small_body": dict(content=small, cl="20000"),
        "cl_nonnumeric_small": dict(content=small, cl="abc"),
        "cl_nonnumeric_16385": dict(content=body_of(16385), cl="abc"),
        "msg_16384_bytes_of_e_acute": dict(json={"message": "\u00e9" * 8192}),
    }
    for case, spec in cases.items():
        reset()
        app = build(variant, stack)
        headers = {"Idempotency-Key": "k1", "content-type": "application/json"}
        if "cl" in spec:
            headers["content-length"] = spec["cl"]
        kwargs: dict = {}
        if "json" in spec:
            kwargs["json"] = spec["json"]
        elif isinstance(spec["content"], int):
            kwargs["content"] = chunks(body_of(spec["content"]))
        else:
            kwargs["content"] = spec["content"]
        transport = httpx.ASGITransport(app=Spy(app), raise_app_exceptions=False)
        try:
            async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
                request = client.build_request("POST", "/v1/chat", headers=headers, **kwargs)
                sent = request.headers.get("content-length")
                r = await asyncio.wait_for(client.send(request), 10)
                await asyncio.wait_for(finish(app.state.chat), 10)
            ctype = r.headers.get("content-type", "").split(";")[0]
            seen = f"{r.status_code} {ctype} {short_body(r.text)}"
            extra = f" sent_cl={sent}" if case.startswith("msg_") else ""
        except Exception as exc:
            seen, extra = f"CLIENT {type(exc).__name__}: {exc}"[:150], ""
        note(variant, "asgi:" + case, stack, seen, extra)


def head(method: str = "POST", path: str = "/v1/chat", *extra: str) -> bytes:
    lines = [f"{method} {path} HTTP/1.1", "Host: t", "Content-Type: application/json"]
    lines += ["Idempotency-Key: k1", *extra, "", ""]
    return "\r\n".join(lines).encode()


def chunked(data: bytes, size: int = 4096, end: bool = True) -> list[bytes]:
    out = []
    for i in range(0, len(data), size):
        part = data[i : i + size]
        out.append(f"{len(part):x}\r\n".encode() + part + b"\r\n")
    return out + ([b"0\r\n\r\n"] if end else [])


class Wire:
    async def open(self, port: int) -> Wire:
        self.reader, self.writer = await asyncio.open_connection("127.0.0.1", port)
        self.got = bytearray()
        self.closed = ""
        self.task = asyncio.create_task(self._read())
        return self

    async def _read(self) -> None:
        try:
            while data := await self.reader.read(65536):
                self.got += data
            self.closed = "eof"
        except ConnectionError as exc:
            self.closed = type(exc).__name__

    async def send(self, parts: list[bytes]) -> str:
        sent = 0
        try:
            for part in parts:
                self.writer.write(part)
                await asyncio.wait_for(self.writer.drain(), 3)
                sent += len(part)
        except (ConnectionError, TimeoutError) as exc:
            return f"send_error={type(exc).__name__} after {sent}B"
        return ""

    async def idle(self, quiet: float = 0.5) -> None:
        size = -1
        while size != len(self.got) and not self.task.done():
            size = len(self.got)
            await asyncio.wait({self.task}, timeout=quiet)

    def summary(self) -> str:
        text = self.got.decode("latin-1")
        out = []
        for part in re.split(r"(?=HTTP/1\.1 \d{3})", text):
            if not part:
                continue
            top, _, body = part.partition("\r\n\r\n")
            ctype = re.search(r"(?i)content-type: ([^\r;]+)", top)
            conn = " conn:close" if re.search(r"(?i)connection: close", top) else ""
            out.append(f"{top[9:12]} {ctype.group(1) if ctype else '-'}{conn} {short_body(body)}")
        state = f"closed_by_server={self.closed}" if self.closed else "conn_open"
        return (" ++ ".join(out) or "NO RESPONSE") + f" [{state}]"

    def close(self) -> None:
        self.task.cancel()
        self.writer.close()


async def serve(app, impl: str):
    config = uvicorn.Config(
        app, host="127.0.0.1", port=0, lifespan="off", http=impl, log_level="warning"
    )
    logging.getLogger("uvicorn.error").addHandler(Capture())
    logging.getLogger("uvicorn.error").propagate = False
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    for _ in range(200):
        if server.started:
            break
        await asyncio.sleep(0.02)
    return server, task, server.servers[0].sockets[0].getsockname()[1]


async def stop(server, task) -> None:
    server.should_exit = True
    server.force_exit = True
    await asyncio.wait_for(task, 5)


async def socket_cases(variant: str, stack: str, impl: str) -> None:
    where = f"{stack}/{impl}"
    reset()
    app = build(variant, stack)
    server, task, port = await serve(Spy(app), impl)

    def cl(n: object) -> str:
        return f"Content-Length: {n}"

    te = "Transfer-Encoding: chunked"
    big = 10_000_000
    cases: dict[str, list[bytes]] = {
        "declared_16385": [head("POST", "/v1/chat", cl(16385)), body_of(16385)],
        "chunked_16385": [head("POST", "/v1/chat", te), *chunked(body_of(16385))],
        "declared_16384": [head("POST", "/v1/chat", cl(16384)), body_of(16384)],
        "chunked_16384": [head("POST", "/v1/chat", te), *chunked(body_of(16384))],
        "cl_too_small": [head("POST", "/v1/chat", cl(100)), body_of(16385)],
        "cl_too_large_over_limit": [head("POST", "/v1/chat", cl(20000)), body_of(40)],
        "cl_nonnumeric": [head("POST", "/v1/chat", cl("abc")), body_of(40)],
        "endless_chunked": [head("POST", "/v1/chat", te), *chunked(b"a" * 40_960, 1024, False)],
        "declared_10MB": [head("POST", "/v1/chat", cl(big)), body_of(big)],
        "chunked_10MB": [head("POST", "/v1/chat", te), *chunked(body_of(big), 65536)],
        "then_healthz_same_conn": [
            head("POST", "/v1/chat", cl(16385)),
            body_of(16385),
            b"GET /healthz HTTP/1.1\r\nHost: t\r\n\r\n",
        ],
        "get_events": [head("GET", f"/v1/chat/{uuid.uuid4()}/events")],
    }
    for case, parts in cases.items():
        reset()
        fresh(app)
        wire = await Wire().open(port)
        error = await wire.send(parts)
        await wire.idle()
        await asyncio.wait_for(finish(app.state.chat), 10)
        extra = f" {error}" if error else ""
        if case.endswith("10MB"):
            extra += f" max_receive_chunk={REC['max_chunk']}"
        note(variant, "sock:" + case, where, wire.summary(), extra)
        wire.close()
        await asyncio.sleep(0.05)

    # Too large Content-Length under the limit, small body: wait, then the client gives up.
    reset()
    fresh(app)
    wire = await Wire().open(port)
    await wire.send([head("POST", "/v1/chat", cl(16000)), body_of(40)])
    await asyncio.sleep(2)
    before = wire.summary()
    wire.writer.write_eof()
    await wire.idle()
    note(variant, "sock:cl_too_large_under_limit", where, f"after 2s: {before} | after client EOF: {wire.summary()}")
    wire.close()

    # Client leaves in the middle of the body.
    reset()
    fresh(app)
    wire = await Wire().open(port)
    await wire.send([head("POST", "/v1/chat", cl(1000)), body_of(1000)[:100]])
    await asyncio.sleep(0.2)
    wire.close()
    await asyncio.sleep(0.5)
    note(variant, "sock:disconnect_mid_body", where, "(client closed)")

    # The stream is not held back: the first frames arrive while the gateway is paused.
    reset()
    gateway = FakeGateway(pause_at=1)
    fresh(app, gateway=gateway)
    wire = await Wire().open(port)
    await wire.send([head("POST", "/v1/chat", cl(40)), body_of(40)])
    await wire.idle()
    first = wire.summary()
    gateway.resume.set()
    await wire.idle()
    await asyncio.wait_for(finish(app.state.chat), 10)
    note(variant, "sock:sse_paused_then_resumed", where, f"while paused: {first} | at end: {wire.summary()}")
    wire.close()
    await stop(server, task)


async def replay_forwards_disconnect() -> str:
    seen: list[str] = []

    async def toy(scope, receive, send):
        seen.append((await receive())["type"])
        seen.append((await receive())["type"])

    reset()
    server, task, port = await serve(BodyLimitMiddleware(toy, LIMIT), "httptools")
    wire = await Wire().open(port)
    await wire.send([head("POST", "/v1/x", "Content-Length: 40"), body_of(40)])
    await asyncio.sleep(0.3)
    before = list(seen)
    wire.close()
    await asyncio.sleep(0.5)
    await stop(server, task)
    return f"c: toy app receive() before client close={before}, after close={seen}"


async def run() -> list[str]:
    out = [
        f"versions python={sys.version.split()[0]} fastapi={fastapi.__version__}"
        f" starlette={starlette.__version__} uvicorn={uvicorn.__version__}"
        f" h11={h11.__version__} httptools={httptools.__version__} httpx={httpx.__version__}",
        f"uvicorn http=auto picks: {uvicorn.Config(None).http!r} ->"
        f" {uvicorn.importer.import_from_string('uvicorn.protocols.http.auto:AutoHTTPProtocol').__name__}",
    ]
    for variant in ("none", "a", "a2", "b", "b2", "c"):
        original = chat_mod.WrongCellError
        if variant.endswith("2"):
            # guarded() re-raises what is in this tuple: the best case for (a)/(b) after a fix
            chat_mod.WrongCellError = _RequestBodyTooLarge
        for stack in ("today", "target"):
            await asgi_cases(variant, stack)
            if not variant.endswith("2"):
                for impl in ("httptools", "h11"):
                    await socket_cases(variant, stack, impl)
        chat_mod.WrongCellError = original
    out.append(await replay_forwards_disconnect())
    return out


def report(out: list[str]) -> None:
    last = ""
    for (case, variant), lines in sorted(RESULTS.items(), key=lambda kv: kv[0]):
        if case != last:
            out.append(f"\n## {case}")
            last = case
        for line, wheres in lines.items():
            out.append(f"[{variant}] ({','.join(wheres)}) {line}")
    with open(sys.argv[1], "w") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    out: list[str] = []
    try:
        out = asyncio.run(run())
    finally:
        report(out)
    print(json.dumps({"written": sys.argv[1], "rows": len(RESULTS)}))
