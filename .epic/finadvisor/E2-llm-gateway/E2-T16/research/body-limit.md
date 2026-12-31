# E2-T16 Which 16,384-byte body limit works for /v1/* on fastapi 0.168.1, starlette 1.11.2, uvicorn 0.47.0?

## Answer

**(c), our own byte count in plain ASGI middleware. It counts before the app is called.** (a) and (b) do
not give our envelope: a declared over-limit length gets `413 text/plain "Content Too Large"`, and a
chunked over-limit body gets `422 INVALID_REQUEST`. D10's first choice, (b), fails, so D10's fallback
applies.

(a) `FastAPI(max_body_size=...)` exists on 0.168.1. It is the same Starlette class underneath, so (a) and (b)
behaved the same in every case.

## Evidence

Run 2026-12-31 on python 3.12.16, fastapi 0.168.1, starlette 1.11.2, uvicorn 0.47.0, h11 0.16.0,
httptools 0.7.1, httpx 0.28.1 (`probe/raw-output.txt:1`). `uvicorn http=auto` picked `HttpToolsProtocol`
(`:2`). It used the real `create_app()`, `/v1/chat` and `ChatRoute`, with the overrides of
`test_chat_route.py`, fake `ChatDeps`, `httpx.ASGITransport`, and real uvicorn sockets with a raw client.
Each case ran on two stacks: **today** (the two `BaseHTTPMiddleware` kept) and **target** (both removed,
a plain ASGI request-id stand-in). Sockets ran with both `httptools` and `h11`.

### Results (both stacks, both parsers unless said)

`ENV413` = `413 {"error":{"code":"INPUT_TOO_LONG","message":"The request is too large.","request_id":"<uuid>","retryable":false}}`
`ENV422` = `422 {"error":{"code":"INVALID_REQUEST","message":"The request is not valid.","request_id":"<uuid>","retryable":false}}`
`PLAIN413` = `413 text/plain "Content Too Large"`

| Case | (a) FastAPI max_body_size | (b) add_middleware(RequestBodyLimit) | (c) own count | raw lines |
|---|---|---|---|---|
| Declared 16,385 (socket and ASGI) | PLAIN413 (route made 422, replaced) | PLAIN413 (same) | **ENV413** | 103-113, 224-230 |
| Chunked 16,385, no Content-Length (socket and ASGI) | **ENV422** | **ENV422** | **ENV413** | 19-29, 152-158 |
| Content-Length too small (100, 16,385 sent), socket, httptools | **uvicorn** acts: `400 text/plain "Invalid HTTP request received."`, closes | same | same | 186-197 |
| Same, socket, h11 | app sees 100 bytes: ENV422 | same | same | 188-198 |
| Same, ASGI only (no server, app gets all bytes) | ENV422 | ENV422 | ENV413 | 75-85 |
| Content-Length too large, over limit (20,000; 40 bytes sent) | PLAIN413 at once | PLAIN413 at once | **ENV413** at once | 61-71, 168-174 |
| Content-Length too large, under limit (16,000; 40 bytes) | no response in 2 s; after client EOF the server closes, no response | same | same (baseline too) | 177-184 |
| Exactly 16,384 declared | 200 SSE, turn opened | 200 SSE | 200 SSE | 89-99, 214-220 |
| Exactly 16,384 chunked | 200 SSE | 200 SSE | 200 SSE | 5-15, 142-148 |
| Non-numeric Content-Length, socket | **uvicorn** acts: 400, app not called | same | same | 162-165 |
| Non-numeric, ASGI only: 40 bytes / 16,385 bytes | 200 / ENV422 | 200 / ENV422 | 200 / ENV413 | 33-57 |
| Chunked that never ends (over limit) | ENV422 | ENV422 | **ENV413** while still unterminated (baseline: no response) | 244-251 |
| 10 MB declared | PLAIN413, 0 bytes read by app | same | ENV413, 0 bytes read | 204-210 |
| 413 then `GET /healthz` on the same connection | 413 then 200 | 413 then 200 | 413 then 200 | 273-279 |

**(b) inside `ChatRoute`, as asked.**
- Chunked: `body_limit.py:112` raises `_RequestBodyTooLarge` (an `HTTPException`) from `receive`.
  `fastapi/routing.py:512-514` re-raises it, and `ChatRoute.guarded` (`backend/src/api/chat.py:44-45`) turns
  it into ENV422.
- Declared: the route also produces 422 (`inner_sent=[422]`), then `body_limit.py:118-121` throws that away
  and sends plain text.

**No `ChatRoute` change can save (a) or (b).** Variants a2/b2 made `guarded` re-raise the error and added a
413 handler with our envelope. Chunked then gave ENV413, but declared over-limit stayed PLAIN413 while the
route had sent 413 inside (`raw-output.txt:106-107,110-111`).

**Existing test.** Baseline `test_chat_route.py`: 3 passed. With (c) added: `test_http_errors` fails at
line 73, `assert 413 == 200` (`probe/pytest-chat-route.txt`). The `fits` body
`{"message": "é"*8192}` is 16,398 bytes. (a) and (b) refuse it too (`raw-output.txt:117-127`).

### The winner

The sketch that was run is `probe/body_limit_sketch.py:11-43` (33 lines).

```python
class BodyLimitMiddleware:
    """A /v1 body over the limit is refused before the app runs (arch 08 8.3 row 4)."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/v1/"):
            await self.app(scope, receive, send)
            return
        try:
            declared = int(Headers(scope=scope).get("content-length", "0"))
        except ValueError:
            declared = 0  # the count below decides
        body = bytearray()
        more = declared <= self.max_bytes
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False) and len(body) <= self.max_bytes
        if max(declared, len(body)) > self.max_bytes:
            response = error_response(413, "INPUT_TOO_LONG", "The request is too large.", False)
            await response(scope, receive, send)
            return
        pending: list[Message] = [{"type": "http.request", "body": bytes(body), "more_body": False}]

        async def replay() -> Message:
            return pending.pop() if pending else await receive()

        await self.app(scope, replay, send)
```

- **Who builds the 413:** `error_response` in `backend/src/api/envelope.py:9`. `request_id` comes from the
  structlog context (`envelope.py:19`).
- **Count before the app, not while it reads.** Once the app is reading, a refusal has to travel through
  `receive`. `ChatRoute` catches an `HTTPException` there (422), and FastAPI turns any other exception into
  a 400 `HTTPException` (`fastapi/routing.py:515-523`), so also 422 (from source; only the `HTTPException`
  path was run).
  - Memory is bounded at the limit plus one receive chunk. Chunks of up to **262,144 bytes** were observed
    (`raw-output.txt:132-140,211-212`), so plan for about 280 KB per request, not 16 KB.
  - A chunked body that never ends is refused as soon as it passes the limit.
  - A disconnect during the read returns without calling the app.
  - `replay` hands later `receive()` calls to the server, so `http.disconnect` still arrives
    (`raw-output.txt:3`: `after close=['http.request', 'http.disconnect']`).
- **GET and SSE are not blocked.** `GET /v1/chat/{id}/events` reached `resume` (404 from the fake store,
  `:253-261`). `status,meta` arrived while the gateway was paused, and the rest after it resumed (`:263-271`).
- **Route and gateway are not reached on 413.** Every (c) 413 row has `route=[] deps=[] principal=False
  inner_sent=[]`: no `answer()`, no `open_turn`, no gateway, no token check (for example
  `raw-output.txt:229-230`).

## For the plan

- `backend/src/api/edge.py` (new): the class above, or the same logic inside the one edge middleware.
  `backend/src/main.py`: wire it with `max_bytes` from `REQUEST_MAX_BYTES`. The sketch takes it as a
  constructor argument.
- **Order constraint** (order itself belongs to another part): the limit must run inside the step that
  binds `request_id`, or the 413 carries `request_id: null` (from source, `envelope.py:19`).
- **Trap for job 6 (logging).** On a disconnect during the read, the inner app returns with no response
  start. Today's stack then logged `unhandled_error` (`raw-output.txt:239`), and the target stack logged
  nothing (`:240`). The new `http_request` and 500 wrapper must accept "returned, nothing sent".
- **`backend/tests/unit/test_chat_route.py:72` must change.** For example `"\u00e9" * 8185` (a 16,384-byte
  body with httpx 0.28.1's compact UTF-8 JSON: 2 x 8185 + 14; computed, not run).
- **`pipeline.py:291` (message over 16,384 bytes) loses its only test.** With the default limit, the largest
  compact-JSON message that passes is 16,370 bytes, so HTTP cannot reach that check. Keep it
  (`REQUEST_MAX_BYTES` can be raised) and cover it by calling `answer()` directly. Line 69 of the route test
  would now be refused by the middleware, with the same status and code.
- `test_edge.py::test_body_limit`:
  - Build raw bytes, `b'{"message":"' + b"a" * (n - 14) + b'"}'`. Do not use `json=` for the boundary.
  - An async generator as `content=` gives a chunked request with no `Content-Length` through
    `ASGITransport`.
  - Assert `open_turn` and `gateway` are absent from the calls.
- The limit applies to the whole JSON body, not to the message. A client that escapes non-ASCII
  (`\u00e9`, 6 bytes) reaches it with a much shorter question.
- PR text (job 3): "Starlette `max_body_size` does not work with our envelope; the middleware counts the bytes."
- The `text/plain` 400 for a bad `Content-Length` comes from uvicorn before the app. The app cannot put it in
  our envelope.

## Decisions

- D10: use its fallback (own count). Its premise "FastAPI 0.136.1 does not expose `max_body_size`" is out of
  date: the parameter exists on 0.168.1 and still does not fit. Record this in
  `E2-llm-gateway/decision.md`.
- Arch 08 8.3 row 4 and 11-tech-stack say "Starlette `max_body_size`" and mark FastAPI support UNCONFIRMED.
  This result answers it: no, for our error shape. The arch text should follow.
- ASSUMPTION: the 413 message is "The request is too large." The arch fixes the code, not the text.

## Unverified

- A body that stays under the limit and never completes: waited 2 s only. That there is no server-side read
  timeout, and that the ALB idle timeout ends it in AWS, were not observed. Baseline behaves the same.
- That the Docker image's uvicorn picks `httptools` (observed in the local venv only). With `h11`, the
  too-small length gives ENV422 instead of uvicorn's 400.
- How uvicorn bounds memory while it discards an unread body after a 413 (10 MB was accepted and the
  connection stayed usable).
- `Expect: 100-continue`, HTTP/2, and `/v1` path variants (`//v1/chat`) were not run.
- The sketch ran inside `create_app()` as written above; lint, format and mypy were not run on it.

Probe files: `probe/probe.py`, `probe/body_limit_sketch.py`, `probe/raw-output.txt`,
`probe/pytest-chat-route.txt`. The other files in `probe/` belong to other parts.
