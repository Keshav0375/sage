"""E2-T16 research probe: today's middleware against a prototype plain ASGI edge, on real create_app().

Run from a copy of backend/ with PYTHONPATH=. ; no network beyond 127.0.0.1, no real key.
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import os
import re
import sys
import time
import uuid
from types import SimpleNamespace
from typing import Any

from tests.conftest import TEST_ENV

os.environ.update(TEST_ENV)

import fastapi
import httpx
import starlette
import structlog
import uvicorn
from fastapi import Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware import Middleware

import src.api.chat as chat_api
from src.api.rate_limit import limit_chat
from src.auth.principal import Auth, Principal, PrincipalCache
from src.chat_pipeline.sse import SseEvent
from src.config import Settings
from src.llm_gateway.transport import KongTransport
from src.main import create_app
from src.observability.logging import bind_request_context, configure_logging


class Tee(io.StringIO):
    def write(self, s: str) -> int:
        sys.__stdout__.write(s)
        sys.__stdout__.flush()
        return super().write(s)


OUT = Tee()
configure_logging(json_output=True)
structlog.configure(logger_factory=structlog.PrintLoggerFactory(file=OUT))
logging.basicConfig(stream=OUT, format="STDLIB %(name)s %(levelname)s %(message)s", level=logging.WARNING)
log = structlog.get_logger()


def p(*a: Any) -> None:
    print(*a, file=OUT, flush=True)


# ---------------------------------------------------------------- prototype edge middleware
monotonic = time.monotonic
DROP = {b"x-user-id", b"x-tenant-id", b"x-forwarded-user", b"traceparent"}
RESUME = re.compile(r"/v1/chat/[^/]+/events")


def dropped(name: bytes) -> bool:
    n = name.lower().replace(b"_", b"-")
    return n in DROP or n.startswith(b"x-fa-")


def request_id_of(raw: str) -> str:
    try:
        if str(uuid.UUID(raw)) == raw.lower():
            return raw
    except ValueError:
        pass
    return str(uuid.uuid4())


def envelope(status: int, code: str, rid: str, retryable: bool, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": code, "request_id": rid, "retryable": retryable}},
        headers=headers,
    )


class Edge:
    def __init__(self, app: Any, reraise: bool = False, copy_scope: bool = False) -> None:
        self.app = app
        self.reraise = reraise
        self.copy_scope = copy_scope
        self.counts: dict[str, int] = {}
        self.minute = -1
        p("probe: Edge.__init__ id", id(self), "app.state has settings:", hasattr(getattr(app, "state", None), "settings"))

    def fuse(self, scope: Any) -> int | None:
        path, method = scope["path"], scope["method"]
        if not path.startswith("/v1/"):
            return None
        settings = scope["app"].state.settings
        if method == "POST" and path == "/v1/chat":
            group, per_task = "chat", settings.fuse_chat
        elif method == "GET" and RESUME.fullmatch(path):
            group, per_task = "resume", settings.fuse_resume
        else:
            group, per_task = "other", settings.fuse_other
        now = int(monotonic())
        if now // 60 != self.minute:
            self.minute, self.counts = now // 60, {}
        self.counts[group] = self.counts.get(group, 0) + 1
        p("probe: fuse", method, path, "->", group, self.counts[group])
        if self.counts[group] > max(1, per_task // settings.api_workers):
            return 60 - now % 60
        return None

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = time.perf_counter()
        left = dict(structlog.contextvars.get_contextvars())
        headers = [(k, v) for k, v in scope["headers"] if not dropped(k)]
        original = scope
        if self.copy_scope:
            scope = {**scope, "headers": headers}
        else:
            scope["headers"] = headers
        raw = next((v for k, v in headers if k == b"x-request-id"), b"").decode("latin-1")
        rid = request_id_of(raw)
        bind_request_context(request_id=rid)
        if left:
            p("probe: contextvars present at entry, before clear:", sorted(left))
        started = False

        def ids() -> dict[str, str]:
            return original.get("state", {}).get("log_ids", {})

        def ms() -> float:
            return round((time.perf_counter() - start) * 1000, 1)

        async def send_wrapped(message: Any) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                message = {**message, "headers": [*message.get("headers", []), (b"x-request-id", rid.encode())]}
                log.info("http_request", method=scope["method"], path=scope["path"], status=message["status"], duration_ms=ms(), **ids())
            await send(message)

        try:
            retry = self.fuse(scope)
            if retry is not None:
                await envelope(429, "RATE_LIMITED", rid, True, {"Retry-After": str(retry)})(scope, receive, send_wrapped)
                return
            receive_app = receive
            if scope["path"].startswith("/v1/") and scope["method"] == "POST":
                limit = scope["app"].state.settings.request_max_bytes
                body, more = b"", True
                length = next((v for k, v in headers if k == b"content-length"), None)
                too_big = length is not None and int(length) > limit
                while more and not too_big:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    body += message.get("body", b"")
                    more = message.get("more_body", False)
                    too_big = len(body) > limit
                if too_big:
                    await envelope(413, "INPUT_TOO_LONG", rid, False)(scope, receive, send_wrapped)
                    return
                sent = False

                async def replay() -> Any:
                    nonlocal sent
                    if not sent:
                        sent = True
                        return {"type": "http.request", "body": body, "more_body": False}
                    return await receive()

                receive_app = replay
            await self.app(scope, receive_app, send_wrapped)
            log.info("probe_after_app", duration_ms=ms(), contextvars=sorted(structlog.contextvars.get_contextvars()), log_ids_in_state=sorted(ids()))
        except Exception:
            log.error("unhandled_error", method=scope["method"], path=scope["path"], duration_ms=ms(), exc_info=not True, response_started=started, **ids())
            if not started:
                body_500 = {"error": "InternalServerError", "detail": "An unexpected error occurred."}
                await send({"type": "http.response.start", "status": 500, "headers": [(b"content-type", b"application/json"), (b"x-request-id", rid.encode())]})
                await send({"type": "http.response.body", "body": json.dumps(body_500).encode()})
            if self.reraise:
                raise


# ---------------------------------------------------------------- app under test
TENANT, USER = uuid.uuid4(), uuid.uuid4()
SEEN: dict[str, Any] = {}
RELEASE: asyncio.Event
LLM_SENT: list[dict[str, str]] = []


def rid_now() -> Any:
    return structlog.contextvars.get_contextvars().get("request_id")


async def fake_answer(deps: Any, principal: Any, body: Any, key: str) -> Any:
    SEEN["route_rid"] = rid_now()

    async def turn() -> None:
        SEEN["turn_rid"] = rid_now()
        await RELEASE.wait()
        SEEN["turn_done"] = True

    SEEN["turn"] = asyncio.create_task(turn())

    async def events() -> Any:
        SEEN["events_rid"] = rid_now()
        await RELEASE.wait()
        yield SseEvent(1, "done", {})

    return events()


chat_api.answer = fake_answer


class Verifier:
    async def verify(self, token: str) -> Any:
        return SimpleNamespace(tenant_id=TENANT, sub="sub-1")


class Ledger:
    async def append(self, **kw: Any) -> None:
        return None


def build(after: bool, **edge_kw: Any) -> Any:
    app = create_app()
    if after:
        app.user_middleware = [Middleware(Edge, **edge_kw)]
    cache = PrincipalCache(600, 10)
    cache.put(Principal(TENANT, USER, "sub-1", "advisor", 1, ("US",), "cell-a"))
    app.state.auth = Auth(Verifier(), cache, "cell-a")
    base = Settings()  # type: ignore[call-arg]
    app.state.real_settings = base
    app.state.settings = SimpleNamespace(api_workers=2, fuse_chat=1000, fuse_resume=1000, fuse_other=1000, request_max_bytes=16384)
    app.state.chat = SimpleNamespace(settings=SimpleNamespace(sse_ping_s=0.4))
    app.dependency_overrides[limit_chat] = lambda: None

    async def boom() -> None:
        raise RuntimeError("SECRET-EXC-TEXT")

    async def late() -> StreamingResponse:
        async def gen() -> Any:
            yield b"data: first\n\n"
            raise RuntimeError("SECRET-EXC-TEXT")

        return StreamingResponse(gen(), media_type="text/event-stream")

    async def echo(request: Request) -> dict[str, Any]:
        SEEN["echo_headers"] = [(k.decode(), v.decode("latin-1")) for k, v in request.headers.raw]
        async def child() -> Any:
            return rid_now()
        SEEN["route_rid"], SEEN["child_rid"] = rid_now(), await asyncio.create_task(child())
        client = httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda r: (LLM_SENT.append(dict(r.headers)), httpx.Response(200, json={"usage": {"prompt_tokens": 1}}))[1]
            )
        )
        async with client:
            transport = KongTransport(base, client, Ledger())  # type: ignore[arg-type]
            await transport.post_json("embeddings", {"model": base.embed_model if hasattr(base, "embed_model") else "m", "input": ["x"]}, 5)
        return {"n": len(SEEN["echo_headers"])}

    app.get("/boom")(boom)
    app.get("/v1/boom")(boom)
    app.get("/v1/late")(late)
    app.get("/v1/echo")(echo)
    return app


# ---------------------------------------------------------------- server and raw client
class Server:
    def __init__(self, app: Any) -> None:
        self.server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, lifespan="off", log_config=None, timeout_keep_alive=305))

    async def __aenter__(self) -> Server:
        self.task = asyncio.create_task(self.server.serve())
        while not self.server.started:
            await asyncio.sleep(0.01)
        self.port = self.server.servers[0].sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *a: Any) -> None:
        self.server.should_exit = True
        self.server.force_exit = True
        await asyncio.wait_for(self.task, 5)


def build_request(method: str, path: str, headers: list[tuple[str, bytes]], body: bytes, chunked: bool, close: bool) -> bytes:
    lines = [f"{method} {path} HTTP/1.1".encode(), b"Host: t"]
    lines += [k.encode() + b": " + v for k, v in headers]
    if close:
        lines.append(b"Connection: close")
    if chunked:
        lines.append(b"Transfer-Encoding: chunked")
        body = b"".join(b"%x\r\n%s\r\n" % (len(body[i : i + 4096]), body[i : i + 4096]) for i in range(0, len(body), 4096)) + b"0\r\n\r\n"
    elif body:
        lines.append(b"Content-Length: %d" % len(body))
    return b"\r\n".join(lines) + b"\r\n\r\n" + body


async def read_for(reader: asyncio.StreamReader, seconds: float) -> tuple[bytes, bool]:
    got, end = b"", time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        try:
            chunk = await asyncio.wait_for(reader.read(65536), left)
        except TimeoutError:
            return got, False
        except ConnectionError:
            return got, True
        if not chunk:
            return got, True
        got += chunk
    return got, False


async def call(port: int, method: str, path: str, headers: list[tuple[str, bytes]] | None = None, body: bytes = b"", chunked: bool = False, seconds: float = 2.0) -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(build_request(method, path, headers or [], body, chunked, True))
    try:
        await writer.drain()
    except ConnectionError:
        pass
    got, _ = await read_for(reader, seconds)
    writer.close()
    return got


def head(resp: bytes) -> str:
    h = resp.split(b"\r\n\r\n")[0].decode("latin-1").split("\r\n")
    keep = [x for x in h[1:] if x.lower().startswith(("x-request-id", "retry-after", "location", "allow"))]
    return (h[0] if h else "<no response>") + " | " + " ; ".join(keep)


AUTH = [("Authorization", b"Bearer t"), ("Idempotency-Key", b"k1"), ("Content-Type", b"application/json")]
MSG = json.dumps({"message": "hello"}).encode()


def big(n: int) -> bytes:
    return b'{"message": "' + b"a" * (n - 15) + b'"}'


def lines_since(mark: int) -> list[str]:
    return OUT.getvalue()[mark:].splitlines()


def chain(app: Any) -> list[str]:
    node, names = app.middleware_stack, []
    while node is not None and len(names) < 12:
        names.append(type(node).__name__)
        node = getattr(node, "app", None)
    return names


async def status_cases(after: bool) -> None:
    global RELEASE
    RELEASE = asyncio.Event()
    app = build(after)
    name = "AFTER(edge)" if after else "TODAY"
    async with Server(app) as s:
        p(f"\n########## {name}")
        p("user_middleware (outer first):", [m.cls.__name__ for m in app.user_middleware])
        r = await call(s.port, "GET", "/healthz", [("X-Request-Id", b"what.is.my.fee")])
        p("200:", head(r))
        p("stack outer->inner:", chain(app))
        mark = len(OUT.getvalue())
        r = await call(s.port, "GET", "/v1/boom")
        p("500:", head(r), "| body:", r.split(b"\r\n\r\n", 1)[-1][:160])
        await asyncio.sleep(0.2)
        errs = [l for l in lines_since(mark) if '"level": "error"' in l or l.startswith("STDLIB uvicorn.error ERROR")]
        p(f"{name} error log lines for one /v1/boom:", len(errs), [l[:60] for l in errs])
        mark = len(OUT.getvalue())
        r = await call(s.port, "GET", "/v1/late")
        p("late failure:", head(r), "| ends with terminating chunk:", r.endswith(b"0\r\n\r\n"), "| raw tail:", r[-60:])
        await asyncio.sleep(0.2)
        errs = [l for l in lines_since(mark) if '"level": "error"' in l or l.startswith("STDLIB uvicorn.error ERROR")]
        p(f"{name} error log lines for one failure after start:", len(errs), [l[:90] for l in errs])

        p(f"--- {name} stream: ping, disconnect, turn survives, duration")
        mark = len(OUT.getvalue())
        reader, writer = await asyncio.open_connection("127.0.0.1", s.port)
        rid = str(uuid.uuid4()).encode()
        writer.write(build_request("POST", "/v1/chat", [*AUTH, ("X-Request-Id", rid)], MSG, False, False))
        got, eof = await read_for(reader, 1.5)
        p("status:", head(got), "| pings before stream end:", got.count(b": ping"), "| eof:", eof)
        p("log lines while stream open:", [l[:220] for l in lines_since(mark) if "http_request" in l or "probe_after" in l])
        p("server tasks before disconnect:", len(s.server.server_state.tasks))
        writer.close()
        await asyncio.sleep(1.0)
        p("server tasks 1 s after disconnect:", len(s.server.server_state.tasks), "| turn done:", SEEN["turn"].done())
        p("rid sent/route/turn/events:", rid.decode(), SEEN.get("route_rid"), SEEN.get("turn_rid"), SEEN.get("events_rid"))
        p("after disconnect log lines:", [l[:260] for l in lines_since(mark) if "http_request" in l or "probe_after" in l or "error" in l])
        RELEASE.set()
        await asyncio.sleep(0.1)
        p("turn finished after release:", SEEN.get("turn_done"))


async def edge_cases() -> None:
    global RELEASE
    RELEASE = asyncio.Event()
    RELEASE.set()
    app = build(True)
    async with Server(app) as s:
        p("\n########## headers and /llm")
        forged = [
            ("X-User-Id", b"forged-user"), ("x-tenant-id", b"forged-tenant-1"), ("X-TENANT-ID", b"forged-tenant-2"),
            ("X-Forwarded-User", b"forged-fwd"), ("X-FA-Tenant-Hash", b"forged-hash"), ("x-Fa-Trace-Sample", b"forged-sample"),
            ("traceparent", b"00-forged-tp"), ("x_user_id", b"forged-underscore"), ("X-Extra", b"forged-kept-control"),
        ]  # fmt: skip
        rid = str(uuid.uuid4()).upper()
        r = await call(s.port, "GET", "/v1/echo", [*forged, ("X-Request-Id", rid.encode())])
        p("echo:", head(r))
        p("route saw headers:", SEEN.get("echo_headers"))
        p("route rid / child task rid:", SEEN.get("route_rid"), SEEN.get("child_rid"))
        p("/llm request headers:", LLM_SENT[-1:] )
        p("any 'forged' in /llm headers:", any("forged" in v for h in LLM_SENT for v in h.values()))
        p("uppercase uuid echoed unchanged:", rid.encode() in r)

        p("\n########## request id")
        mark = len(OUT.getvalue())
        u = str(uuid.uuid4())
        bads = {
            "long": b"BADMARK" + b"a" * 600, "non_uuid": b"BADMARK.my.fee", "ctl01": b"BADMARK\x01x",
            "tab": b"BADMARK\tx", "ff_uuid": u.replace("-", "")[:31].encode() + b"\x0c", "nul": b"BADMARK\x00x",
            "esc_uuid": u[:-1].encode() + b"\x1b", "braced": ("{" + u + "}").encode(),
        }  # fmt: skip
        for label, value in bads.items():
            r = await call(s.port, "GET", "/v1/echo", [("X-Request-Id", value)])
            p(label, "->", head(r)[:120], "| value echoed:", value.strip() in r)
        r = await call(s.port, "GET", "/v1/echo", [("X-Request-Id", b"BADMARK-1"), ("X-Request-Id", u.encode())])
        p("repeated(bad first) ->", head(r))
        p("BADMARK in any log line:", any("BADMARK" in l for l in lines_since(mark) if not l.startswith("probe")))
        for c in (u, u.upper(), u.replace("-", ""), "{" + u + "}", "urn:uuid:" + u, u.replace("-", "")[:31] + "\x0c", " " + u.replace("-", "")[1:], u.replace("-", "")[:10] + "_" + u.replace("-", "")[11:]):
            try:
                ok: Any = str(uuid.UUID(c))
            except ValueError:
                ok = "ValueError"
            p("uuid.UUID(", repr(c), ") ->", ok, "| canonical check keeps it:", request_id_of(c) == c)

        p("\n########## keep-alive context leak (two requests, one connection)")
        mark = len(OUT.getvalue())
        reader, writer = await asyncio.open_connection("127.0.0.1", s.port)
        writer.write(build_request("POST", "/v1/chat", AUTH, MSG, False, False))
        await read_for(reader, 1.0)
        writer.write(build_request("GET", "/healthz", [], b"", False, True))
        await read_for(reader, 1.0)
        writer.close()
        p([l[:250] for l in lines_since(mark) if "http_request" in l or "contextvars present" in l])

        p("\n########## body limit")
        for n, chunked in ((16384, False), (16385, False), (16384, True), (16385, True), (200000, True)):
            r = await call(s.port, "POST", "/v1/chat", AUTH, big(n), chunked)
            p(f"bytes={n} chunked={chunked}:", head(r))

        p("\n########## fuse: per task 6, workers 2, fixed clock")
        global monotonic
        clock = [600.0 + 15]
        monotonic = lambda: clock[0]
        app.state.settings = SimpleNamespace(api_workers=2, fuse_chat=6, fuse_resume=6, fuse_other=6, request_max_bytes=16384)
        edge = app.middleware_stack
        while type(edge).__name__ != "Edge":
            edge = edge.app
        edge.counts, edge.minute = {}, -1
        for i in range(1, 4):
            p("chat", i, head(await call(s.port, "POST", "/v1/chat", AUTH, MSG)))
        p("chat 4", head(await call(s.port, "POST", "/v1/chat", AUTH, MSG)))
        p("chat 5, no token", head(await call(s.port, "POST", "/v1/chat", [], MSG)))
        p("resume", head(await call(s.port, "GET", f"/v1/chat/{uuid.uuid4()}/events", [])))
        p("other", head(await call(s.port, "GET", "/v1/echo")))
        for _ in range(5):
            r = await call(s.port, "GET", "/healthz")
        p("healthz x5 last", head(r))
        for method, path in (("POST", "/v1/chat/"), ("HEAD", f"/v1/chat/{uuid.uuid4()}/events"), ("OPTIONS", "/v1/chat"), ("GET", f"/v1/chat/{uuid.uuid4()}/events/"), ("POST", "/v1/%63hat"), ("POST", "//v1/chat"), ("GET", "/v1"), ("GET", "/v1/chat")):
            p("match", method, path, head(await call(s.port, method, path, [], seconds=0.7)))
        clock[0] += 60
        p("next minute chat", head(await call(s.port, "POST", "/v1/chat", AUTH, MSG)))
        monotonic = time.monotonic

        p("\n########## second app has its own counters")
        app2 = build(True)
        async with Server(app2) as s2:
            await call(s2.port, "GET", "/v1/echo")
            e2 = app2.middleware_stack
            while type(e2).__name__ != "Edge":
                e2 = e2.app
            p("app1 counts:", edge.counts, "| app2 counts:", e2.counts, "| same object:", edge is e2)


async def variants() -> None:
    p("\n########## variant: edge re-raises")
    app = build(True, reraise=True)
    async with Server(app) as s:
        for path in ("/v1/boom", "/v1/late"):
            mark = len(OUT.getvalue())
            r = await call(s.port, "GET", path)
            await asyncio.sleep(0.2)
            errs = [l for l in lines_since(mark) if '"level": "error"' in l or l.startswith("STDLIB uvicorn.error ERROR")]
            p(path, head(r), "| error lines:", len(errs), [l[:100] for l in errs], "| SECRET in output:", any("SECRET-EXC-TEXT" in l for l in lines_since(mark)))

    p("\n########## variant: scope copy vs in place, driver with no scope['state'] (httpx.ASGITransport)")
    for copy in (True, False):
        app = build(True, copy_scope=copy)

        @app.get("/v1/who")
        async def who(request: Request) -> dict[str, bool]:
            request.state.log_ids = {"tenant_id": "T-from-route"}
            return {"ok": True}

        mark = len(OUT.getvalue())
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
            await c.get("/v1/who")
        p("copy_scope =", copy, [l for l in lines_since(mark) if "http_request" in l])


async def main() -> None:
    p("versions:", fastapi.__version__, starlette.__version__, uvicorn.__version__)
    try:
        import httptools  # noqa: F401

        p("http impl: httptools installed")
    except ImportError:
        p("http impl: h11")
    for step in (lambda: status_cases(False), lambda: status_cases(True), edge_cases, variants):
        try:
            await asyncio.wait_for(step(), 90)
        except Exception as exc:
            import traceback

            p("PROBE STEP FAILED", type(exc).__name__, exc)
            p(traceback.format_exc())


if __name__ == "__main__":
    asyncio.run(main())
