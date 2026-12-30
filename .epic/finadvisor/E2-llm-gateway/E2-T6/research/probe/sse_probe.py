"""Probe: httpx line splitting against splitting the bytes ourselves. Not product code."""

from __future__ import annotations

import asyncio
import json

import httpx

print("httpx", httpx.__version__)


class Chunks(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks

    async def __aiter__(self):
        for c in self.chunks:
            yield c


async def lines(chunks):
    r = httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=Chunks(chunks))
    return [line async for line in r.aiter_lines()]


async def raw(chunks):
    r = httpx.Response(200, stream=Chunks(chunks))
    return [c async for c in r.aiter_bytes()]


def split_bytes(chunks):
    """Candidate reader: split bytes on CR/LF only, decode each whole line."""
    buf, out = b"", []
    for c in chunks:
        parts = (buf + c).splitlines(keepends=True)
        buf = parts.pop() if parts and not parts[-1].endswith((b"\n", b"\r")) else b""
        out += [p.rstrip(b"\r\n") for p in parts]
    if buf:
        out.append(buf)
    return [line.decode("utf-8") for line in out if line]


async def main():
    for name, ch in [("U+2028", "\u2028"), ("U+2029", "\u2029"), ("U+0085", "\x85")]:
        payload = "data: " + json.dumps({"c": "a" + ch + "b"}, ensure_ascii=False) + "\n\n"
        got = await lines([payload.encode()])
        print(f"aiter_lines literal {name} in JSON string:", got)
        print(f"  split_bytes same input:", split_bytes([payload.encode()]))
    print("aiter_lines CRLF cut between CR and LF:", await lines([b"data: a\r", b"\ndata: b\r\n\r\n"]))
    e = "data: \u00e9\U0001f600\n".encode()
    print("aiter_lines utf-8 cut in char:", await lines([e[:7], e[7:10], e[10:]]))
    print("aiter_lines last line no newline:", await lines([b"data: x\n\ndata: [DONE]"]))
    print("aiter_lines invalid utf-8:", await lines([b"data: a\xffb\n"]))
    print("aiter_lines truncated utf-8 at EOF:", await lines([b"data: a\xc3"]))
    print("aiter_bytes keeps chunks:", await raw([b"ab", b"c", b"", b"de"]))
    sample = b"a\x0bb\x0cc\x1cd\x1de\x1ef\xc2\x85g\xe2\x80\xa8h\ni\rj\r\nk"
    print("bytes.splitlines:", sample.splitlines())
    print("str.splitlines  :", sample.decode().splitlines())
    print("== split_bytes at every byte offset, and byte by byte")
    body = (
        ": ping\r\n\r\ndata: {\"a\":\"\u00e9\u2028\U0001f600\"}\r\n\r\n"
        "data: {\"b\":1}\n\ndata: {\"c\":2}\r\rdata: [DONE]"
    ).encode()
    want = split_bytes([body])
    print("want:", want)
    bad = [i for i in range(len(body) + 1) if split_bytes([body[:i], body[i:]]) != want]
    print("offsets that differ:", bad, "of", len(body) + 1)
    print("byte by byte equal:", split_bytes([body[i : i + 1] for i in range(len(body))]) == want)
    try:
        split_bytes([b"data: a\xffb\n"])
    except UnicodeDecodeError as exc:
        print("split_bytes invalid utf-8:", type(exc).__name__, "is ValueError:", isinstance(exc, ValueError))
    r = httpx.Request("POST", "http://x/llm/answer", json={"b": 1, "a": 2})
    print("httpx json body order:", r.content)
    async with httpx.AsyncClient() as c:
        print("default Accept-Encoding:", c.build_request("POST", "http://x").headers.get("accept-encoding"))


asyncio.run(main())
