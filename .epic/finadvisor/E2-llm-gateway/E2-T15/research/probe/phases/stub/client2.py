"""Second group: header limits and aborts. Runs inside the stub container, reusing client.py."""

from __future__ import annotations

import json
import socket
import time

src = open("/stub/client.py").read().replace("\nmain(sys.argv[1])\n", "\n")
exec(src)  # call(), stub(), CHAT, STREAM, EMBED, TRACEPARENT

ids = [("X-FA-Request-Id", "req-1"), ("x-fa-prompt-version", "static_policy_v1"), ("X-Fa-TENANT-Hash", "abc123"),
       ("X-FA-Trace-Sample", "1"), ("X-FA-Other", "zzz"), ("x-fA-mIxEd", "1"), ("X_FA_Under", "u"),
       ("x-fa_half", "h"), ("traceparent", TRACEPARENT)]

print("## header counts (pad headers first, the X-FA headers last)")
for route, body in (("answer", CHAT), ("embeddings", EMBED)):
    for count in (100, 500, 900, 980, 990, 1000, 1100):
        call(f"pad{count}-{route}", route=route, body=body, headers=[(f"p{i}", "1") for i in range(count)] + ids)
    pad = [(f"p{i}", "1") for i in range(150)]
    call(f"pdkdefault150-{route}", route=route, body=body, headers=pad + ids + [("X-Probe", "pdkdefault")])
    call(f"under-{route}", route=route, body=body, headers=ids)

print("## client gone before the reply headers")
for route in ("answer", "embeddings"):
    stub("DELETE")
    body = json.dumps(STREAM if route == "answer" else EMBED).encode()
    sock = socket.create_connection(("kong", 8000))
    head = (f"POST /llm/{route} HTTP/1.1\r\nHost: kong\r\nContent-Type: application/json\r\napikey: {KEY}\r\n"
            f"X-Probe-Case: early-abort-{route}\r\nX-Stub-Mode: slow-first\r\nContent-Length: {len(body)}\r\n\r\n")
    sock.sendall(head.encode() + body)
    time.sleep(0.2 if route == "answer" else 0.0)
    sock.close()
    time.sleep(2.5)
    print(f"CASE early-abort-{route}: upstream_calls={len(stub('GET'))}")

print("## 413 chunked chat (guard)")
call("guard-413-chunked", raw=json.dumps(dict(CHAT, pad="a" * 1100000)).encode(), chunked=True)
