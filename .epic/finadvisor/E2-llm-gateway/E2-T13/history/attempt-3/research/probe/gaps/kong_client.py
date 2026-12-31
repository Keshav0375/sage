"""What the api would see from Kong 3.9.5: status, headers and body of each failure."""

from __future__ import annotations

import sys
import time

import httpx

URL = "http://127.0.0.1:18431/llm"
ROUTES = {
    "aux": {"model": "gpt-6-luna", "messages": [{"role": "user", "content": "x"}]},
    "embeddings": {"model": "text-embedding-3-small", "input": "x"},
}


def call(route: str, mode: str, key: str = "probe-key") -> int | None:
    start = time.monotonic()
    try:
        response = httpx.post(
            f"{URL}/{route}",
            json={**ROUTES.get(route, {}), "user": mode},
            headers={"apikey": key},
            timeout=15,
            trust_env=False,
        )
    except httpx.HTTPError as exc:
        print(f"{route:10} {mode:6} -> {type(exc).__name__} after {time.monotonic() - start:.1f}s")
        return None
    print(
        f"{route:10} {mode:6} -> {response.status_code} after {time.monotonic() - start:.1f}s\n"
        f"    headers={dict(response.headers)}\n    body={response.text[:140]!r}"
    )
    return response.status_code


which = sys.argv[1]
if which == "main":
    for route in ROUTES:
        for mode in ("ok", "429", "500", "502", "503", "504", "close", "cut", "hang"):
            call(route, mode)
    call("aux", "bad_key", key="nope")
    call("nope", "no_route")
elif which == "ratelimit":
    for _ in range(40):
        response = httpx.post(
            f"{URL}/aux", json=ROUTES["aux"], headers={"apikey": "probe-key"}, trust_env=False
        )
        if response.status_code == 429:
            print(f"aux kong_429 -> headers={dict(response.headers)} body={response.text[:140]!r}")
            break
else:
    for route in ROUTES:
        call(route, which)
