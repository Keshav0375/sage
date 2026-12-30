"""Probe only: one call through Kong, then count what the stub got (all requests share its list)."""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request


def call(method: str, url: str, data: bytes | None = None) -> tuple[int, bytes]:
    request = urllib.request.Request(
        url, data=data, method=method, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


route = sys.argv[1]
if route == "embeddings":
    body = {"model": "text-embedding-3-small", "input": "x"}
else:
    body = {"model": "m", "messages": [{"role": "user", "content": "x"}]}
call("DELETE", "http://127.0.0.1:8080/__requests")
status, _ = call("POST", f"http://kong:8000/llm/{route}", json.dumps(body).encode())
count = len(json.loads(call("GET", "http://127.0.0.1:8080/__requests")[1]))
print(f"  /llm/{route:<11} status={status} stub_requests={count}")
