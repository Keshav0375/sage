"""HTTP/1.1 cases over a raw socket, so Content-Length, chunk size and Expect are exact.

One line per case: route=status/upstream_calls[/bytes_at_stub]. Usage: client.py <variant label>
"""

from __future__ import annotations

import base64
import json
import socket
import sys
import time
import urllib.request

KONG = ("e2t5-size-kong", 8000)
STUB = "http://openai-stub:8080/__requests"
ROUTES = ["answer", "degrade", "aux", "offline", "embeddings"]
CAP = 1_048_576
LABEL = sys.argv[1]


def body(route: str, size: int, model: str = "", stream: bool = False) -> bytes:
    if route == "embeddings":
        obj = {"model": model or "text-embedding-3-small", "input": ["PAD"], "dimensions": 1024}
    else:
        obj = {"model": model or "gpt-6.1-terra", "messages": [{"role": "user", "content": "PAD"}]}
        if stream:
            obj["stream"] = True
    raw = json.dumps(obj, separators=(",", ":")).encode()
    out = raw.replace(b"PAD", b"a" * (size - len(raw) + 3))
    assert len(out) == size, (len(out), size)
    return out


def send(route, data, chunk=0, expect=False, key=True):
    """Returns (status, seconds between first and last data: line, response head+body)."""
    head = [f"POST /llm/{route} HTTP/1.1", "Host: kong", "Content-Type: application/json",
            "Connection: close"]
    if key:
        head.append("apikey: demo-kong-llm-key")
    if expect:
        head.append("Expect: 100-continue")
    head.append("Transfer-Encoding: chunked" if chunk else f"Content-Length: {len(data)}")
    if chunk:
        parts = [b"%x\r\n%s\r\n" % (len(data[i:i + chunk]), data[i:i + chunk])
                 for i in range(0, len(data), chunk)]
        data = b"".join(parts) + b"0\r\n\r\n"
    sock = socket.create_connection(KONG, timeout=30)
    got = b""
    try:
        sock.sendall(("\r\n".join(head) + "\r\n\r\n").encode())
        send_body = True
        if expect:
            sock.settimeout(3)
            try:
                got = sock.recv(65536)
            except TimeoutError:
                pass
            sock.settimeout(30)
            if got.startswith(b"HTTP/1.1 100"):
                got = got.split(b"\r\n\r\n", 1)[1]
            elif got:
                send_body = False  # final status before the body
        if send_body:
            sock.sendall(data)
    except OSError:
        pass  # the server answered and closed while we were still sending
    stamps = []
    seen = 0
    try:
        while True:
            piece = sock.recv(65536)
            if not piece:
                break
            got += piece
            count = got.count(b"data: ")
            if count > seen:
                stamps.append(time.monotonic())
                seen = count
    except OSError:
        pass
    sock.close()
    status = int(got.split(b" ", 2)[1]) if got.startswith(b"HTTP/") else 0
    spread = stamps[-1] - stamps[0] if stamps else 0.0
    return status, spread, got


def stub(method="GET"):
    with urllib.request.urlopen(urllib.request.Request(STUB, method=method), timeout=30) as r:
        return json.load(r)


for _ in range(120):  # wait for Kong
    try:
        if send("answer", body("answer", 200), key=False)[0] == 401:
            break
    except OSError:
        pass
    time.sleep(0.5)

SHOWN = set()


def case(name, size, routes=ROUTES, model="", stream=False, **kw):
    cells = []
    for route in routes:
        stub("DELETE")
        status, spread, got = send(route, body(route, size, model, stream), **kw)
        time.sleep(0.2)
        records = stub()
        cell = f"{route}={status}/{len(records)}"
        if records:
            cell += f"/{len(base64.b64decode(records[-1]['body_b64']))}"
        if stream:
            cell += f"/spread={spread:.2f}s"
        cells.append(cell)
        if status in (400, 411, 413, 417, 500) and (name, status) not in SHOWN:
            SHOWN.add((name, status))
            print(f"{LABEL} | {name} reply body: {got.split(chr(13).encode() + b'\n' + chr(13).encode() + b'\n', 1)[-1][:160]!r}")
    print(f"{LABEL} | {name} ({size} B) | " + " ".join(cells), flush=True)


BAD = "gpt-wrong-model"
case("small CL", 200)
case("small chunked", 200, chunk=64)
case("cap CL", CAP)
case("cap+1 CL", CAP + 1)
case("cap+1 CL Expect:100", CAP + 1, expect=True)
case("cap chunked 64k", CAP, chunk=65536)
case("cap+1 chunked 64k", CAP + 1, chunk=65536)
case("cap chunked 64B-chunks", CAP, chunk=64)
case("cap+1 chunked 64B-chunks", CAP + 1, chunk=64)
case("5MB CL", 5_000_000)
case("5MB chunked", 5_000_000, chunk=65536)
case("cap+1 CL no apikey", CAP + 1, key=False)
case("cap CL other model", CAP, model=BAD)
case("cap chunked 64B other model", CAP, model=BAD, chunk=64)
case("cap chunked 16B other model", CAP, model=BAD, chunk=16)
case("cap CL stream", CAP, routes=ROUTES[:4], stream=True)
case("cap chunked stream", CAP, routes=ROUTES[:4], stream=True, chunk=65536)
