"""Exception after the response started, over a real uvicorn socket on 127.0.0.1.

Run with the cwd = a copy of backend/. Uvicorn keeps its default log config, as in `run_api`.
"""

from __future__ import annotations

import asyncio
import os
import sys

from tests.conftest import TEST_ENV

os.environ.update(TEST_ENV)

import uvicorn
from fastapi.responses import StreamingResponse

import src
from src.config import Settings
from src.main import create_app
from src.observability.logging import configure_logging


def mark(text: str) -> None:
    sys.stderr.flush()
    print(text, flush=True)


async def read_for(reader: asyncio.StreamReader, seconds: float) -> tuple[bytes, bool]:
    got = b""
    loop = asyncio.get_running_loop()
    end = loop.time() + seconds
    while (left := end - loop.time()) > 0:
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


async def main() -> None:
    mark(f"probe: src from {src.__file__}")
    configure_logging(json_output=True)
    app = create_app()
    app.state.settings = Settings()  # type: ignore[call-arg]

    async def gen():  # type: ignore[no-untyped-def]
        yield b"data: first\n\n"
        raise RuntimeError("SECRET-EXC-TEXT")

    async def late() -> StreamingResponse:
        return StreamingResponse(gen(), media_type="text/event-stream")

    async def late_length() -> StreamingResponse:
        return StreamingResponse(gen(), headers={"content-length": "100"})

    app.get("/v1/late")(late)
    app.get("/v1/late-length")(late_length)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, lifespan="off"))
    task = asyncio.create_task(server.serve())
    while not server.started:
        await asyncio.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]

    for path in ("/v1/late", "/v1/late-length"):
        mark(f"=== BEGIN {path}")
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(f"GET {path} HTTP/1.1\r\nHost: t\r\n\r\n".encode())
        got, eof = await read_for(reader, 1.5)
        await asyncio.sleep(0.2)
        mark(f"=== RAW {path}: {got!r}")
        mark(f"=== {path}: server closed the connection: {eof}")
        last = got.endswith(b"0\r\n\r\n")
        mark(f"=== {path}: ends with terminating chunk: {last}")
        second = b""
        if not eof:
            writer.write(b"GET /healthz HTTP/1.1\r\nHost: t\r\n\r\n")
            second, _ = await read_for(reader, 1.0)
        status = second.split(b"\r\n")[0]
        mark(f"=== {path}: second request on the same connection: {status!r}")
        writer.close()
        mark(f"=== END {path}")

    server.should_exit = True
    await asyncio.wait_for(task, 5)


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), 30))
