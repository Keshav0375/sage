"""E2-T16 research probe 2: what the edge does after the response started, and a client that leaves
in the middle of a body the edge is reading. Imports order_probe's parts without running its main."""

from __future__ import annotations

import asyncio
import sys

import order_probe as o
from starlette.middleware import Middleware


class Finish(o.Edge):
    """On a failure after the response started: log once, then end the body."""

    async def __call__(self, scope, receive, send):  # type: ignore[no-untyped-def]
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracked(message):  # type: ignore[no-untyped-def]
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, tracked)
        except Exception:
            o.log.error("unhandled_error", path=scope["path"], response_started=started)
            if started:
                await send({"type": "http.response.body", "body": b"", "more_body": False})


def errors(mark: int) -> list[str]:
    return [x[:120] for x in o.lines_since(mark) if '"level": "error"' in x or x.startswith("STDLIB uvicorn.error ERROR")]


async def main() -> None:
    o.RELEASE = asyncio.Event()
    app = o.build(False)
    app.user_middleware = [Middleware(Finish)]
    async with o.Server(app) as s:
        mark = len(o.OUT.getvalue())
        r = await o.call(s.port, "GET", "/v1/late")
        await asyncio.sleep(0.2)
        o.p("FINISH /v1/late: ends with terminating chunk:", r.endswith(b"0\r\n\r\n"), "| error lines:", len(errors(mark)), errors(mark))

    app = o.build(True)
    async with o.Server(app) as s:
        mark = len(o.OUT.getvalue())
        reader, writer = await asyncio.open_connection("127.0.0.1", s.port)
        head = b"POST /v1/chat HTTP/1.1\r\nHost: t\r\nAuthorization: Bearer t\r\nContent-Type: application/json\r\nContent-Length: 500\r\n\r\n"
        writer.write(head + b'{"mess')
        await writer.drain()
        await asyncio.sleep(0.5)
        o.p("half body: tasks while open:", len(s.server.server_state.tasks))
        writer.close()
        await asyncio.sleep(0.8)
        o.p("half body: tasks after close:", len(s.server.server_state.tasks), "| error lines:", errors(mark))
        o.p("half body: log lines:", [x[:160] for x in o.lines_since(mark) if "event" in x and "half body" not in x])


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), 30))
    sys.exit(0)
