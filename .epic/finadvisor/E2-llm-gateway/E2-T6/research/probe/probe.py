"""How httpx/httpcore report the failures the LLM gateway must classify (E2-T6 research).

`python probe.py`                stub servers on 127.0.0.1:0, every mode, asyncio and uvloop
`python probe.py kong <url>`     bodies around the size cap against a running Kong
N (env) = trials per cell, default 20.
"""

from __future__ import annotations

import asyncio
import collections
import importlib.metadata as md
import json
import os
import platform
import socket
import struct
import sys
import threading
import time

import httpcore
import httpx

N = int(os.environ.get("N", "20"))
SIZES = (("2kB", 2048), ("1.5MB", 1_500_000), ("5MB", 5_000_000))
TIMEOUT = 2.0  # not the httpx default (5 s), so that a blocked write ends sooner
HEADERS = {"apikey": "demo-kong-llm-key", "Content-Type": "application/json"}

_413 = b'{"message":"Payload size limit exceeded"}'
R413 = (
    b"HTTP/1.1 413 Request Entity Too Large\r\nContent-Type: application/json\r\n"
    b"Content-Length: %d\r\nConnection: close\r\n\r\n%s" % (len(_413), _413)
)
OK = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}"
SSE = b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nTransfer-Encoding: chunked\r\n\r\n"
DATA = b'data: {"choices":[{"delta":{"content":"x"}}]}\n\n'


def chunk(data: bytes) -> bytes:
    return b"%x\r\n%s\r\n" % (len(data), data)


# ---- server side -------------------------------------------------------------------------


def read_head(c):
    buf = b""
    while b"\r\n\r\n" not in buf:
        d = c.recv(65536)
        if not d:
            raise ConnectionError("client left")
        buf += d
    head, rest = buf.split(b"\r\n\r\n", 1)
    length = 0
    for line in head.split(b"\r\n")[1:]:
        k, _, v = line.partition(b":")
        if k.lower() == b"content-length":
            length = int(v)
    return head, length, len(rest)


def read_body(c, length, got):
    while got < length:
        d = c.recv(65536)
        if not d:
            raise ConnectionError("client left")
        got += len(d)


def read_all(c):
    _, length, got = read_head(c)
    read_body(c, length, got)


def rst(c):
    c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    c.close()


class Server:
    def __init__(self, handler):
        self.handler = handler
        self.accepted = 0
        self.seen = None
        self.hold = threading.Event()
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(128)
        self.url = f"http://127.0.0.1:{self.sock.getsockname()[1]}/llm/answer"
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                c, _ = self.sock.accept()
            except OSError:
                return
            self.accepted += 1
            threading.Thread(target=self._run, args=(c,), daemon=True).start()

    def _run(self, c):
        c.settimeout(10)
        try:
            self.handler(c, self)
        except OSError:
            pass  # the client may leave first
        finally:
            c.close()

    def close(self):
        self.hold.set()
        self.sock.close()


def a_413_close(c, s):
    read_head(c)
    c.sendall(R413)


def b_413_open(c, s):
    read_head(c)
    c.sendall(R413)
    s.hold.wait(60)


def b2_413_linger(c, s):
    """What nginx lingering_close does: answer, half close, read and drop the rest."""
    read_head(c)
    c.sendall(R413)
    c.shutdown(socket.SHUT_WR)
    c.settimeout(5)
    while c.recv(65536):
        pass


def c_413_rst(c, s):
    read_head(c)
    c.sendall(R413)
    rst(c)


def d_413_after_body(c, s):
    read_all(c)
    c.sendall(R413)


def e1_close_on_accept(c, s):
    return


def e2_close_after_request(c, s):
    read_all(c)


def g_headers_then_fin(c, s):
    read_all(c)
    c.sendall(SSE)
    time.sleep(0.05)


def g_headers_then_rst(c, s):
    read_all(c)
    c.sendall(SSE)
    time.sleep(0.05)
    rst(c)


def h_mid_stream_fin(c, s):
    read_all(c)
    c.sendall(SSE + chunk(DATA))
    time.sleep(0.05)


def h_mid_stream_rst(c, s):
    read_all(c)
    c.sendall(SSE + chunk(DATA))
    time.sleep(0.05)
    rst(c)


def i_clean_end_no_finish(c, s):
    read_all(c)
    c.sendall(SSE + chunk(DATA) + chunk(DATA) + b"0\r\n\r\n")
    time.sleep(0.05)


def serve_one(c):
    read_all(c)
    c.sendall(OK)


def j1_idle_closed(c, s):
    serve_one(c)
    time.sleep(0.05)


def j2_closed_no_wait(c, s):
    serve_one(c)


def j3_closes_on_reuse_unread(c, s):
    serve_one(c)
    read_head(c)


def j4_closes_on_reuse_after_body(c, s):
    serve_one(c)
    read_all(c)


# ---- client side -------------------------------------------------------------------------


def chain(e):
    names = []
    e = e.__cause__ or e.__context__
    while e is not None and len(names) < 5:
        name = type(e).__name__
        if not names or names[-1] != name:
            names.append(name)
        e = e.__cause__ or e.__context__
    return "<".join(names)


async def one(client, url, content):
    write_failed = []

    async def trace(name, info):
        if name.startswith("http11.send_request") and name.endswith(".failed"):
            write_failed.append(f"{name.split('.')[1]}:{type(info['exception']).__name__}")

    try:
        async with client.stream(
            "POST", url, content=content, headers=HEADERS, extensions={"trace": trace}
        ) as r:
            got = 0
            try:
                if r.status_code != 200:
                    data = await r.aread()
                    note = f"status={r.status_code} aread=ok({len(data)}B)"
                else:
                    async for b in r.aiter_bytes():
                        got += len(b)
                    note = f"status=200 clean end ({got}B)"
            except Exception as e:
                note = f"status={r.status_code} got={got}B then {type(e).__name__}({chain(e)})"
    except Exception as e:
        note = f"no response: {type(e).__name__}({chain(e)})"
    if write_failed:
        note += " [trace " + ",".join(write_failed) + "]"
    return note


def new_client(**kw):
    kw.setdefault("timeout", TIMEOUT)
    kw.setdefault("trust_env", False)
    return httpx.AsyncClient(**kw)


def show(loop_name, mode, size_name, tally):
    for outcome, count in tally.most_common():
        print(f"{loop_name:7} {mode:30} {size_name:6} {count:3}/{N}  {outcome}", flush=True)


async def run_mode(loop_name, handler):
    for size_name, size in SIZES:
        body = b"x" * size
        srv = Server(handler)
        tally = collections.Counter()
        for _ in range(N):
            async with new_client() as client:
                tally[await one(client, srv.url, body)] += 1
        show(loop_name, handler.__name__, size_name, tally)
        srv.close()


async def run_refused(loop_name):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{s.getsockname()[1]}/llm/answer"
    s.close()
    for size_name, size in SIZES:
        tally = collections.Counter()
        for _ in range(N):
            async with new_client() as client:
                tally[await one(client, url, b"x" * size)] += 1
        show(loop_name, "f_refused", size_name, tally)


async def run_stale(loop_name, handler, wait):
    for size_name, size in SIZES:
        body = b"x" * size
        tally = collections.Counter()
        for _ in range(N):
            srv = Server(handler)
            async with new_client() as client:
                first = await one(client, srv.url, body)
                if wait:
                    await asyncio.sleep(wait)
                second = await one(client, srv.url, body)
            first = "ok" if first.startswith("status=200 clean") else first
            tally[f"1st {first} | 2nd {second} | server accepts={srv.accepted}"] += 1
            srv.close()
        show(loop_name, f"{handler.__name__}(wait={wait})", size_name, tally)


async def matrix(loop_name):
    for handler in (
        a_413_close,
        b_413_open,
        b2_413_linger,
        c_413_rst,
        d_413_after_body,
        e1_close_on_accept,
        e2_close_after_request,
        g_headers_then_fin,
        g_headers_then_rst,
        h_mid_stream_fin,
        h_mid_stream_rst,
        i_clean_end_no_finish,
    ):
        await run_mode(loop_name, handler)
    await run_refused(loop_name)
    await run_stale(loop_name, j1_idle_closed, 0.3)
    await run_stale(loop_name, j2_closed_no_wait, 0)
    await run_stale(loop_name, j3_closes_on_reuse_unread, 0)
    await run_stale(loop_name, j4_closes_on_reuse_after_body, 0)


# ---- library facts -----------------------------------------------------------------------


def err(e):
    return (
        f"{type(e).__name__} TransportError={isinstance(e, httpx.TransportError)}"
        f" RequestError={isinstance(e, httpx.RequestError)} HTTPError={isinstance(e, httpx.HTTPError)}"
    )


async def facts():
    print("--- facts")
    c = httpx.AsyncClient()
    t = c.timeout
    print(f"default timeout connect={t.connect} read={t.read} write={t.write} pool={t.pool}")
    print(f"follow_redirects={c.follow_redirects} trust_env={c.trust_env}")
    print(f"default client _transport._pool._retries={c._transport._pool._retries}")
    print(f"AsyncHTTPTransport() _pool._retries={httpx.AsyncHTTPTransport()._pool._retries}")
    await c.aclose()
    for name in (
        "ConnectError ConnectTimeout ReadError ReadTimeout WriteError WriteTimeout PoolTimeout "
        "RemoteProtocolError LocalProtocolError ProxyError UnsupportedProtocol DecodingError "
        "TooManyRedirects HTTPStatusError StreamClosed StreamConsumed ResponseNotRead InvalidURL"
    ).split():
        cls = getattr(httpx, name)
        print(f"mro {name}: {' < '.join(k.__name__ for k in cls.__mro__[1:-2])}")

    def hold_stream(conn, s):
        read_all(conn)
        conn.sendall(SSE + chunk(DATA))
        conn.settimeout(3)
        try:
            s.seen = "server read EOF" if conn.recv(1) == b"" else "server read data"
        except TimeoutError:
            s.seen = "still open after 3 s"
        except OSError as e:
            s.seen = f"server got {type(e).__name__}"

    srv = Server(hold_stream)
    async with new_client(limits=httpx.Limits(max_connections=1), timeout=1.0) as client:
        async with client.stream("POST", srv.url, content=b"{}"):
            try:
                await client.post(srv.url, content=b"{}")
            except Exception as e:
                print("pool exhausted:", err(e))
    srv.close()

    srv = Server(hold_stream)
    async with new_client() as client:
        async with client.stream("POST", srv.url, content=b"{}") as r:
            async for _ in r.aiter_bytes():
                break
        await asyncio.sleep(0.3)
        print(
            f"early exit from client.stream: is_closed={r.is_closed} {srv.seen};"
            f" pooled connections={len(client._transport._pool.connections)}"
        )
        try:
            await r.aread()
        except Exception as e:
            print("aread after partial read and exit:", err(e))
        async with client.stream("POST", srv.url, content=b"{}") as r2:
            pass
        try:
            await r2.aread()
        except Exception as e:
            print("aread after exit, nothing read:", err(e))
    srv.close()

    payload = 'data: {"t":"\u00e9\u2028b\u0085c\u2029d"}\n\n'.encode()

    def split_bytes(conn, s):
        read_all(conn)
        conn.sendall(SSE)
        for i in range(len(payload)):
            conn.sendall(chunk(payload[i : i + 1]))
            time.sleep(0.002)
        conn.sendall(b"0\r\n\r\n")
        time.sleep(0.05)

    srv = Server(split_bytes)
    async with new_client() as client:
        async with client.stream("POST", srv.url, content=b"{}") as r:
            print("aiter_lines:", [ascii(x) for x in [line async for line in r.aiter_lines()]])
        await asyncio.sleep(0.3)
        async with client.stream("POST", srv.url, content=b"{}") as r:
            pieces = [b async for b in r.aiter_bytes()]
            lines = b"".join(pieces).split(b"\n")
            print(f"aiter_bytes: {len(pieces)} pieces; split on \\n:", [ascii(x.decode()) for x in lines])
    srv.close()

    def redirect(conn, s):
        read_all(conn)
        conn.sendall(b"HTTP/1.1 307 Temporary Redirect\r\nLocation: /other\r\nContent-Length: 0\r\n\r\n")

    srv = Server(redirect)
    async with new_client() as client:
        r = await client.post(srv.url, content=b"{}")
        print(f"307 reply: status={r.status_code} history={len(r.history)} server accepts={srv.accepted}")
    srv.close()

    def gzip_junk(conn, s):
        read_all(conn)
        conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 4\r\n\r\nnope")

    srv = Server(gzip_junk)
    async with new_client() as client:
        try:
            await client.post(srv.url, content=b"{}")
        except Exception as e:
            print("bad gzip body:", err(e))
        for bad in ("demo-secret\n", "demo-secret "):
            try:
                await client.post(srv.url, content=b"{}", headers={"apikey": bad})
                print(f"header {bad!r}: accepted")
            except Exception as e:
                print(f"header {bad!r}: {err(e)} str={str(e)!r}")
    srv.close()

    got = []

    def proxy(conn, s):
        head, length, have = read_head(conn)
        read_body(conn, length, have)
        got.append(head)
        conn.sendall(OK)

    srv = Server(proxy)
    names = ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy", "NO_PROXY", "no_proxy")
    saved = {k: os.environ.pop(k) for k in names if k in os.environ}
    os.environ["HTTP_PROXY"] = srv.url.removesuffix("/llm/answer")
    target = "http://kong.invalid:8000/llm/answer"
    for label, kwargs, no_proxy in (
        ("default client", {}, None),
        ("trust_env=False", {"trust_env": False}, None),
        ("default client, NO_PROXY=kong.invalid", {}, "kong.invalid"),
    ):
        if no_proxy:
            os.environ["NO_PROXY"] = no_proxy
        got.clear()
        async with httpx.AsyncClient(timeout=TIMEOUT, **kwargs) as client:
            try:
                await client.post(target, content=b"{}", headers={"apikey": "demo-kong-llm-key"})
            except Exception as e:
                print(f"proxy, {label}: {type(e).__name__}; proxy got {len(got)} requests")
            else:
                first = got[0].split(b"\r\n")[0]
                print(f"proxy, {label}: proxy got {first!r}, apikey in it: {b'demo-kong-llm-key' in got[0]}")
        os.environ.pop("NO_PROXY", None)
    os.environ.pop("HTTP_PROXY")
    os.environ.update(saved)
    srv.close()


# ---- real Kong ----------------------------------------------------------------------------


def padded(size):
    head = b'{"model":"gpt-probe","x":"'
    return head + b"a" * (size - len(head) - 2) + b'"}'


async def kong(loop_name, url):
    for size in (2048, 1_048_576, 1_048_577, 1_500_000, 5_000_000):
        body = padded(size)
        for variant in ("content-length", "chunked"):
            tally = collections.Counter()
            for _ in range(N):
                if variant == "chunked":

                    async def pieces(data=body):
                        for start in range(0, len(data), 65536):
                            yield data[start : start + 65536]

                    content = pieces()
                else:
                    content = body
                async with new_client(timeout=10.0) as client:
                    tally[await one(client, url, content)] += 1
            show(loop_name, f"kong {variant}", str(size), tally)
    async with new_client(timeout=10.0) as client:
        r = await client.post(url, content=padded(1_048_577), headers=HEADERS)
        print("413 reply headers:", dict(r.headers), "body:", r.content[:200])


def main():
    print(
        "versions: "
        + " ".join(f"{p}={md.version(p)}" for p in ("httpx", "httpcore", "h11", "anyio"))
        + f" python={platform.python_version()} platform={sys.platform} {platform.release()}"
    )
    print("httpcore at", os.path.dirname(sys.modules["httpcore"].__file__))
    loops = [("asyncio", asyncio.new_event_loop)]
    try:
        import uvloop

        loops.append(("uvloop", uvloop.new_event_loop))
        print("uvloop", md.version("uvloop"))
    except ImportError:
        print("uvloop not installed")
    mode = sys.argv[1] if len(sys.argv) > 1 else "stub"
    if mode == "stub":
        asyncio.run(facts())
    for loop_name, factory in loops:
        with asyncio.Runner(loop_factory=factory) as runner:
            runner.run(kong(loop_name, sys.argv[2]) if mode == "kong" else matrix(loop_name))
    print("done", json.dumps({"N": N, "mode": mode}))


if __name__ == "__main__":
    main()
