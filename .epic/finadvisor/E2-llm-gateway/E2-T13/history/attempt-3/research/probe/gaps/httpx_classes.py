"""Which httpx 0.28.1 class each transport failure raises, and whether the server got the request."""

from __future__ import annotations

import asyncio
import socket
import struct

import httpx

PORT = 18433
hits: list[str] = []


async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        head = await reader.readuntil(b"\r\n\r\n")
        path = head.split(b" ")[1].decode()
        hits.append(path)
        if path == "/early_close":  # close while the client still sends its body
            writer.close()
            return
        length = 0
        for row in head.split(b"\r\n"):
            if row.lower().startswith(b"content-length:"):
                length = int(row.split(b":")[1])
        await reader.readexactly(length)
        if path == "/close":
            pass
        elif path == "/rst":
            sock = writer.get_extra_info("socket")
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            writer.transport.abort()
            return
        elif path == "/cut":
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 500\r\n\r\n{\"a\":")
        elif path == "/cutchunk":
            writer.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n")
        elif path == "/badgzip":
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 4\r\n\r\nxxxx"
            )
        elif path == "/hang":
            await asyncio.sleep(3)
        await writer.drain()
    except Exception as exc:  # the probe server must never die
        print("server", type(exc).__name__)
    finally:
        writer.close()


async def case(name: str, call) -> None:  # type: ignore[no-untyped-def]
    before = len(hits)
    try:
        result = await call()
        outcome = f"no error: {result}"
    except BaseException as exc:
        outcome = f"{type(exc).__module__}.{type(exc).__name__}"
    await asyncio.sleep(0.1)
    print(f"{name:14} -> {outcome} | server_got_request={len(hits) > before}")


async def main() -> None:
    server = await asyncio.start_server(serve, "127.0.0.1", PORT)
    base = f"http://127.0.0.1:{PORT}"
    body = {"a": "x"}

    async with httpx.AsyncClient(trust_env=False) as http:
        async def post(path: str, **kw):  # type: ignore[no-untyped-def]
            return (await http.post(base + path, json=kw.pop("json", body), **kw)).status_code

        async def stream(path: str) -> int:
            async with http.stream("POST", base + path, json=body) as response:
                print("               headers received, status", response.status_code)
                async for _ in response.aiter_bytes():
                    pass
                return response.status_code

        await case("refused", lambda: http.post("http://127.0.0.1:18439/", json=body))
        await case("connect_slow", lambda: http.post("http://10.255.255.1/", json=body, timeout=0.5))
        await case("close", lambda: post("/close"))
        await case("rst", lambda: post("/rst"))
        await case("cut_post", lambda: post("/cut"))
        await case("cut_stream", lambda: stream("/cutchunk"))
        await case("bad_gzip", lambda: post("/badgzip"))
        await case("read_timeout", lambda: post("/hang", timeout=0.5))
        await case("early_close", lambda: post("/early_close", json={"a": "x" * 1_000_000}))
        await case("bad_header", lambda: post("/ok", headers={"apikey": "a\nb"}))
        await case("bad_url", lambda: http.post("http://[::bad", json=body))

    one = httpx.AsyncClient(trust_env=False, limits=httpx.Limits(max_connections=1))
    async with one:
        first = asyncio.create_task(one.post(base + "/hang", json=body, timeout=2))
        await asyncio.sleep(0.2)
        await case(
            "pool_timeout",
            lambda: one.post(base + "/hang", json=body, timeout=httpx.Timeout(2, pool=0.2)),
        )
        first.cancel()

    try:
        await asyncio.wait(set(), timeout=1)
        print("asyncio.wait(set()) -> returns")
    except ValueError:
        print("asyncio.wait(set()) -> ValueError")
    server.close()


asyncio.run(main())
