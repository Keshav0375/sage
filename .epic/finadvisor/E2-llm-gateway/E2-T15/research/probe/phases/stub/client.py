"""Runs inside the stub container: calls Kong, reads raw bytes, compares with what the stub sent."""

from __future__ import annotations

import base64
import gzip
import hashlib
import http.client
import json
import sys
import time
import urllib.request

KEY = "demo-kong-llm-key"
MARK = "MARKER_PROMPT_7f3a"
EMBED = {"model": "text-embedding-3-small", "input": ["hello " + MARK], "dimensions": 1024}
CHAT = {"model": "gpt-x", "messages": [{"role": "user", "content": "hi " + MARK}]}
STREAM = dict(CHAT, stream=True, stream_options={"include_usage": True})
TRACEPARENT = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


def stub(method: str) -> list:
    request = urllib.request.Request("http://127.0.0.1:8080/__requests", method=method)
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:10]


def plain(data: bytes) -> bytes | None:
    if data[:2] != b"\x1f\x8b":
        return data
    try:
        return gzip.decompress(data)
    except (OSError, EOFError):
        return None


def call(case, route="answer", body=STREAM, headers=(), key=KEY, raw=None, chunked=False, abort=False):
    stub("DELETE")
    data = raw if raw is not None else json.dumps(body).encode()
    conn = http.client.HTTPConnection("kong", 8000, timeout=30)
    conn.putrequest("POST", "/llm/" + route, skip_accept_encoding=True)
    conn.putheader("Content-Type", "application/json")
    conn.putheader("X-Probe-Case", case)
    if key:
        conn.putheader("apikey", key)
    for name, value in headers:
        conn.putheader(name, value)
    if chunked:
        conn.putheader("Transfer-Encoding", "chunked")
    else:
        conn.putheader("Content-Length", str(len(data)))
    conn.endheaders()
    try:
        if chunked:
            for i in range(0, len(data), 65536):
                piece = data[i : i + 65536]
                conn.send(b"%x\r\n" % len(piece) + piece + b"\r\n")
            conn.send(b"0\r\n\r\n")
        else:
            conn.send(data)
    except OSError as error:
        print(case, "send stopped:", type(error).__name__)
    try:
        response = conn.getresponse()
        if abort:
            first = response.read1(100)
            conn.sock.shutdown(2)
            conn.close()
            print(f"CASE {case}: status={response.status} read {len(first)} bytes then closed")
            time.sleep(2.5)
            records = stub("GET")
            print(f"  stub finished={records[0].get('finished') if records else None}")
            return
        got, cut = b"", ""
        try:
            got = response.read()
        except (http.client.IncompleteRead, OSError) as error:
            got = getattr(error, "partial", b"")
            cut = " CUT:" + type(error).__name__
    except (http.client.HTTPException, OSError) as error:
        print(f"CASE {case}: no response {type(error).__name__}")
        return
    conn.close()
    time.sleep(0.15)
    records = stub("GET")
    line = (f"CASE {case}: status={response.status} CE={response.getheader('Content-Encoding')} "
            f"CL={response.getheader('Content-Length')} got={len(got)} sha={sha(got)}{cut} upstream_calls={len(records)}")
    if records:
        sent = base64.b64decode(records[0]["sent_b64"])
        seen = {k.lower(): v for k, v in records[0]["headers"]}
        left = [k for k, _ in records[0]["headers"] if k.lower().startswith(("x-fa", "x_fa"))]
        a, b = plain(got), plain(sent)
        line += (f"\n  stub_sent={len(sent)} sha={sha(sent)} bytes_equal={got == sent} decoded_equal={a is not None and a == b}"
                 f" json_ok={is_json(a)}\n  upstream_AE={seen.get('accept-encoding')!r} x_fa_left={left[:8]} n_left={len(left)}"
                 f" traceparent_upstream={seen.get('traceparent') is not None}")
    else:
        line += f"\n  body_head={got[:80]!r}"
    print(line)


def is_json(data: bytes | None) -> bool:
    if data is None:
        return False
    try:
        json.loads(data)
    except ValueError:
        return False
    return True


def main(group: str) -> None:
    ids = [("X-FA-Request-Id", "req-1"), ("x-fa-prompt-version", "v3"), ("X-Fa-TENANT-Hash", "abc123"),
           ("X-FA-Trace-Sample", "1"), ("X-FA-Other", "zzz"), ("x-fA-mIxEd", "1"), ("traceparent", TRACEPARENT)]
    if group == "rate":
        call("429-first", body=CHAT)
        call("429-second", body=CHAT)
        call("429-emb-1", route="embeddings", body=EMBED)
        call("429-emb-2", route="embeddings", body=EMBED)
        return
    print("## refusals")
    call("401-nokey", key=None)
    call("401-emb", route="embeddings", body=EMBED, key=None)
    big = json.dumps(dict(CHAT, pad="a" * 1100000)).encode()
    bigemb = json.dumps(dict(EMBED, input=["a" * 1100000])).encode()
    call("413-cl-chat", raw=big)
    call("413-chunked-chat", raw=big, chunked=True)
    call("413-cl-emb", route="embeddings", raw=bigemb)
    call("413-chunked-emb", route="embeddings", raw=bigemb, chunked=True)
    call("413-cl-nokey", raw=big, key=None)
    call("413-chunked-nokey", raw=big, chunked=True, key=None)
    call("chunked-under-cap", body=CHAT, chunked=True)
    call("400-other-model", route="embeddings", body=dict(EMBED, model="other-model"))
    call("400-badjson-emb", route="embeddings", raw=b'{"model": ' + MARK.encode())
    call("400-badjson-chat", raw=b'{"model": ' + MARK.encode())
    call("502-close", body=CHAT, headers=[("X-Stub-Mode", "close")])
    call("502-close-emb", route="embeddings", body=EMBED, headers=[("X-Stub-Mode", "close")])
    call("500-upstream", body=CHAT, headers=[("X-Stub-Mode", "err500")])
    call("500-upstream-emb", route="embeddings", body=EMBED, headers=[("X-Stub-Mode", "err500")])

    print("## headers")
    for route, body in (("answer", STREAM), ("embeddings", EMBED)):
        call(f"hdr-{route}", route=route, body=body, headers=ids)
        many = [(f"X-Pad-{i}", "1") for i in range(150)]
        call(f"hdr-many-{route}", route=route, body=body, headers=many + ids)
        call(f"hdr-many-pdkdefault-{route}", route=route, body=body, headers=many + ids + [("X-Probe", "pdkdefault")])
        huge = [(f"p{i}", "1") for i in range(1200)]
        call(f"hdr-1200-{route}", route=route, body=body, headers=huge + ids)
        call(f"hdr-odd-{route}", route=route, body=body,
             headers=[("X_FA_Under", "u"), ("X-FA-Un_der", "u"), ("X-FA-a.b", "d"), ("X-FA-Request-Id", "one"),
                      ("X-FA-Request-Id", "two"), ("X-FA-Trace-Sample", "0"), ("X-FA-Trace-Sample", "0")])
        call(f"sample0-{route}", route=route, body=body, headers=[("X-FA-Trace-Sample", "0")])
    for name, value in (("upper", TRACEPARENT.upper()), ("zero-trace", "00-" + "0" * 32 + "-00f067aa0ba902b7-01"),
                        ("v01", "01" + TRACEPARENT[2:]), ("short", "00-abc-def-01")):
        call(f"tp-{name}", body=CHAT, headers=[("traceparent", value)])

    print("## streams")
    for mode in ("", "split", "crlf,split", "nonl,split", "null-usage,split", "slow-first", "gzip-always"):
        call(f"sse-{mode or 'plain'}", headers=[("X-Stub-Mode", mode)])
    call("sse-degrade", route="degrade")
    call("json-chat", body=CHAT, route="aux")
    call("json-chat-gzipalways", body=CHAT, route="aux", headers=[("X-Stub-Mode", "gzip-always")])
    call("abort", headers=[("X-Stub-Mode", "slow")], abort=True)
    call("abort-before-reply", headers=[("X-Stub-Mode", "slow-first")], abort=True)

    print("## gzip matrix (embeddings)")
    for caller, ae in (("none", []), ("identity", [("Accept-Encoding", "identity")]), ("gzip", [("Accept-Encoding", "gzip")])):
        for variant, route, probe in (("b", "embeddings", ""), ("a1", "embeddings", "identity"),
                                      ("a2", "embeddings-id", "identity"), ("rtid-noplugin-override", "embeddings-id", "")):
            for upstream, mode in (("obeys", "full64"), ("forced-gzip", "full64,gzip-always")):
                headers = ae + [("X-Stub-Mode", mode), ("X-Probe", probe)]
                call(f"gz-{variant}-{caller}-{upstream}", route=route, body=EMBED, headers=headers)
    call("mem-full64", route="embeddings", body=EMBED, headers=[("X-Stub-Mode", "full64"), ("X-Probe", "full-decode")])
    call("never-gzip-emb", route="embeddings", body=EMBED, headers=[("X-Stub-Mode", "full64,never-gzip")])

    print("## lua errors")
    call("boom-bf", headers=[("X-Probe", "boom-bf")])
    call("boom-bf-emb", route="embeddings", body=EMBED, headers=[("X-Probe", "boom-bf")])
    call("boom-access", body=CHAT, headers=[("X-Probe", "boom-access"), ("X-Probe-Secret", "MARKER_HDR_55aa")])


main(sys.argv[1])
