# E2-T6 How httpx/httpcore fail against Kong: the 413 and the one-retry rule

`SP` = `/Users/keshav/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/lib/python3.12/site-packages`.
Versions (printed by the probe, equal to `backend/poetry.lock`): httpx 0.28.1, httpcore 1.0.9, h11 0.16.0, anyio 4.16.0,
uvloop 0.22.1.

## Answer

1. **httpx can lose a 413. It then raises `httpx.ReadError`**, or `WriteTimeout` if the server neither reads nor closes.
   `WriteError` never reached the caller in any cell: httpcore swallows it and goes on to read.
2. **Real Kong 3.9.5 did not lose it.** Every over-cap call gave a readable 413: 20/20 for 1,048,577 B, 1.5 MB and 5 MB,
   with Content-Length and chunked, on asyncio and uvloop, from the macOS host and from a Linux container.
3. The reason is that nginx reads and drops the rest of the body after the 413 (lingering close). A server that closes
   without reading loses the 413 (stub: 0/20 at 5 MB). After the fact, a lost 413 and a real network drop are the same
   exception. **They cannot be told apart.**
4. **Smallest rule: check the size in `KongTransport` before sending.** Over 1,048,576 bytes, send nothing and hand back
   a local `httpx.Response(413)`. The ticket's "other 4xx never" rule then ends it as `error UNAVAILABLE`; the transport
   error rule (one retry) stays untouched. No new branch in `gateway.py`.

Without the check the worst case is one extra request that Kong rejects before upstream (no OpenAI spend) and the same
`UNAVAILABLE`. The check is what makes "no retry" certain.

## Evidence

### Probe
`probe/probe.py`, `probe/run.sh`; 20 trials per cell, bodies 2 kB / 1.5 MB / 5 MB, servers on 127.0.0.1 port 0, client
`trust_env=False`, timeout **2 s** (not the default 5 s). Raw output:
- `probe/probe-linux.out` (python:3.12-slim container, the production OS)
- `probe/probe-macos.out` (darwin, the locked cache venv)
- `probe/probe-kong.out` (real Kong, container client) and `probe/probe-kong-host.out` (real Kong, host and container)

"413" below = status 413 and `aread()` worked (41 B stub, 86 B Kong). Cells are Linux asyncio/uvloop ; macOS asyncio/uvloop.

| Server behaviour | 2 kB | 1.5 MB | 5 MB |
|---|---|---|---|
| (a) 413 after headers, close, body unread | 413 20/20 ; 20/20 | 413 14/17 ; **0/0**, rest `ReadError` | **0 everywhere**, `ReadError` |
| (b) 413, connection left open, not read | 413 all | Linux 413 all ; macOS **`WriteTimeout`** all | **`WriteTimeout`** all |
| (b2) 413 then drain (what nginx does) | 413 all | 413 all | 413 all |
| (c) 413 then RST | 413 19/18 ; 19/19 | 413 14/18 ; 0/0, rest `ReadError` | 0 everywhere, `ReadError` |
| (d) 413 after reading the whole body | 413 all | 413 all | 413 all |

| Event (same on both OSes unless said) | What httpx gave, all sizes | `aread` / body |
|---|---|---|
| (e) close on accept | `ReadError` (cause BrokenPipe or ConnectionReset) 20/20 | no response |
| (e) read request, close, no answer | `RemoteProtocolError` 20/20 | no response |
| (f) refused | `ConnectError` 20/20 | no response |
| (g) 200 headers, drop before first byte | FIN: `RemoteProtocolError`; RST: `ReadError`; 20/20 | status 200, 0 B, raised while iterating |
| (h) drop mid chunked stream | FIN: `RemoteProtocolError`; RST: `ReadError`; 20/20 | status 200, 47 B, then raised |
| (i) clean chunk end, no finish | **no exception** 20/20 | 94 B, normal end |
| (j) kept-alive connection closed 0.25 s before reuse | pool notices, new connection, 200, 20/20 | works |
| (j) closed at once, reused at once | Linux: `ReadError` 1 to 16 of 20 (most at 5 MB), rest 200; macOS: 200 20/20 | |
| (j) server closes when the reused request arrives | `ReadError` or `RemoteProtocolError`, 20/20 fail; httpcore does not resend | no response |

Real Kong, exact cap: 1,048,576 B was accepted (502, the upstream was a closed port on purpose); 1,048,577 B gave 413.
The 413 carries `Connection: close` and `{"message":"Payload too large",...}`.

### httpcore: a write error is swallowed
`SP/httpcore/_async/http11.py:80-95`:
```python
try:
    ... await self._send_request_headers(**kwargs)
    ... await self._send_request_body(**kwargs)
except WriteError:
    # If we get a write error while we're writing the request,
    # then we supress this error and move on to attempting to
    # read the response. Servers can sometimes close the request
    # pre-emptively and then respond with a well formed HTTP
    # error response.
    pass
```
- Only `WriteError` is caught. `WriteTimeout` propagates (measured, rows b).
- The read after it can still fail: anyio calls `transport.pause_reading()` right after connect
  (`SP/anyio/_backends/_asyncio.py:2943`) and reads only inside `receive()` (`:1429-1433`). So the 413 is not read while
  the body is written; the read then raises `BrokenResourceError` (`:1442-1443`), mapped to `ReadError`
  (`SP/httpcore/_backends/anyio.py:25-37`). That the loop drops the unread bytes when the write fails is an inference from
  this code and the counts.
- The api runs uvloop: `uvicorn[standard]` picks it (`SP/uvicorn/loops/auto.py:8-17`). Both loops were probed.
- `SP/httpcore/_async/http11.py:229-231`: EOF before a status line raises `RemoteProtocolError`.

### Why Kong is safe, and its limits
https://nginx.org/en/docs/http/ngx_http_core_module.html (read 2026-12-30): "Default: `lingering_close on;`";
"`lingering_time 30s;`", "maximum time during which nginx will process (read and ignore) additional data";
"`lingering_timeout 5s;`", a pause longer than that closes the connection. So a very slow upload could still lose the 413.

`tests/kong/http_cases.py:61-62` ignores the send error and reads the reply ("Kong may answer 413 and close before the
body is sent; the reply is still readable"). It uses stdlib `http.client`, a blocking socket, so it does not prove httpx;
the Kong probe above does. `case_size_cap` (`:192-198`) checks cap + 1 with both framings on all routes.

### Can a body exceed the cap?
Cap: `kong/Dockerfile:17` `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m` = 1,048,576.

Worst answer call, **ESTIMATE**:

| Part | Bound | Source | Bytes |
|---|---|---|---|
| static policy | ~1.8k tokens | arch 12-ai-system.md:98 | <= 10 kB |
| 6 passages (parent text) | 6 x 512 tokens | ticket; `retrieval/retriever.py:67`; 05:36; E4-T2:40 | <= 36 kB |
| 4 prior turns | question <= 16 KB, answer <= 1200 tokens | 12-ai-system.md:99; 08:71 | <= 92 kB |
| question | 16 KB `/v1/*` body limit | 08-security-and-privacy.md:71 | <= 16 kB |
| schema and wrapper | fixed | ticket | <= 2 kB |
| **total** | | | **<= ~156 kB, about 6.7 times under the cap** |

E2-T5 measured a 64 x 512-token embeddings batch at 182,078 B (worst natural text 358,270 B); 64 chunks of spaces would be
4.2 MB (`E2-T5/research.md`, "Full embeddings batch").

So the answer call does not reach the cap under the documented limits. But the gateway types enforce only "6 passages",
and the 16 KB and 512-token limits belong to code that does not exist yet. The pre-check is a cheap guard, not a hot path.

### Library facts (read in `SP`, and printed by the probe)
- **Timeouts:** connect, read, write, pool all 5.0 s (`httpx/_config.py:246`). `keepalive_expiry` 5.0 s (`:178`).
- **Retries:** `AsyncHTTPTransport(retries: int = 0)` (`httpx/_transports/default.py:291`). A test can assert
  `client._transport._pool._retries == 0` (private attribute, measured 0).
- **Tree** (`httpx/_exceptions.py`, MRO printed):
  - `TransportError`: `ConnectError`, `ReadError`, `WriteError`, the four timeouts (`PoolTimeout` **is** one, measured),
    `RemoteProtocolError`, `LocalProtocolError`, `ProxyError`, `UnsupportedProtocol`.
  - `RequestError` but not `TransportError`: `DecodingError` (measured on a bad gzip body), `TooManyRedirects`.
  - `HTTPError` only: `HTTPStatusError`.
  - `RuntimeError`, not `HTTPError`: `StreamClosed`, `StreamConsumed`, `ResponseNotRead`. `InvalidURL` is bare `Exception`.
- **Leak:** `LocalProtocolError` carries the header value: `str(e)` = `"Illegal header value b'demo-secret\\n'"`
  (newline or trailing space in the key). Log the class name only.
- **`aiter_lines` is unsafe for SSE:** it splits on `\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029`
  (`httpx/_decoders.py:335`). Measured: one `data:` line with raw U+2028, U+0085, U+2029 came out as 4 broken lines.
  `aiter_bytes` split on `b"\n"` gave it whole. UTF-8 split one byte per chunk was fine in both (incremental decoder,
  `:312`); splitting bytes on `0x0A` first cannot cut a UTF-8 character.
- **Early exit from `async with client.stream`:** the response is closed (`httpx/_client.py:1589-1592`); measured: the
  server read EOF and the pool had 0 connections. A later `aread()` raises `StreamConsumed` or `StreamClosed`.
- **Redirects:** off (`follow_redirects=False`, `_client.py:1367`); a 307 came back as status 307, one request.
- **Proxies:** `trust_env=True` by default (`_client.py:1373`, `:1399-1400`, `_utils.py:30-56`). Measured: with
  `HTTP_PROXY` set, the default client sent `POST http://kong.invalid:8000/llm/answer` **and the `apikey`** to the proxy.
  With `trust_env=False` the proxy got 0 requests. `http://kong:8000` is only safe by default if `NO_PROXY` names it.

### Retry table
"First token" = the first non-empty `choices[0].delta.content` from upstream (ASSUMPTION), not the first gateway `delta`,
which comes only after a whole sentence.

| Event | Seen as | First token | `answer`/`degrade` retry | Final event | `aux`/`offline` |
|---|---|---|---|---|---|
| body over cap | local 413, nothing sent | before | never | `error UNAVAILABLE` | same, no retry |
| Kong 413, other 4xx | status | before | never | `error UNAVAILABLE` | never |
| 429 | status + `retry-after` | before | once if <= 1.5 s; larger or missing: no | `error UNAVAILABLE` if it fails | never |
| 5xx | status | before | once after 300 ms | `error UNAVAILABLE` if it fails | never |
| 3xx, other non-200 | status | before | never (ASSUMPTION) | `error UNAVAILABLE` | never |
| refused, connect timeout | `ConnectError`, `ConnectTimeout` | before | once | `error UNAVAILABLE` | never |
| drop or timeout with no status (also the stale connection) | `ReadError`, `RemoteProtocolError`, `ReadTimeout`, `WriteTimeout`, `WriteError` | before | once | `error UNAVAILABLE` | never |
| pool full | `PoolTimeout` | before | once (it is a transport error) | `error UNAVAILABLE` | never |
| bad header (key) | `LocalProtocolError` | before | once, harmless | `error UNAVAILABLE` | never |
| bad encoding | `DecodingError` | before / after | once / never (ASSUMPTION: as transport) | `UNAVAILABLE` / `UPSTREAM_INTERRUPTED` | never |
| 200, drop before first token | `RemoteProtocolError`, `ReadError`, `ReadTimeout` | before | once | `error UNAVAILABLE` | never |
| 200, clean end, no `finish_reason` | no exception; the gateway checks | either | never (ASSUMPTION, see Decisions) | `error UPSTREAM_INTERRUPTED` | never |
| drop or timeout mid stream | same classes | after | never | `error UPSTREAM_INTERRUPTED` | never |
| caller goes away | `CancelledError` | either | never | none; let it propagate | same |

`post_json` (embeddings, rerank) never retries inside `transport.py`; it raises `HTTPStatusError` or the `RequestError`.

## For the plan

- `transport.py`, one path for `stream` and `post_json` (sketch, **not run**):
  ```python
  KONG_MAX_BODY_BYTES = 1_048_576  # kong/Dockerfile KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m

  request = self._http.build_request("POST", url, json=body, headers=headers)  # post_json adds timeout=
  if len(request.content) > KONG_MAX_BODY_BYTES:  # json= bodies are read at build, httpx/_models.py:422-423
      response = httpx.Response(413, request=request)
  else:
      response = await self._http.send(request, stream=True)
  try:
      yield response
  finally:
      await response.aclose()
  ```
- Tests: `test_retry.py`: a body over the cap gives `error UNAVAILABLE` and the capturing transport saw 0 calls; a
  `ReadError` before the first token is still sent twice. One assert that the constant matches `kong/Dockerfile`.
- `gateway.py`: `except httpx.RequestError` (house style, `retrieval/embeddings.py:72`), not `HTTPError`. Keep the
  `try` around both entering `stream()` and iterating; errors come from both places.
- Read status and body inside the `async with`. Iterate to the end, also after `[DONE]`; leaving early closes the
  connection.
- SSE: buffer `aiter_bytes()`, split on `b"\n"`, `rstrip(b"\r")`, decode each whole line. Never `aiter_lines`.
  The split-network-chunks test should include raw U+2028.
- Client: `httpx.AsyncClient(trust_env=False)`, built by one helper in `transport.py`, so that E2-T11 cannot forget it.
  `trust_env=False` also ignores `SSL_CERT_FILE`/`SSL_CERT_DIR` (`httpx/_config.py:34-36`).
- Send the key as `get_secret_value().strip()` (house style, `embeddings.py:62`).
- **Trap, read timeout:** the default 5 s covers the wait for the first byte and every gap, while Kong waits 65 s and
  "The api deadline of 60 s is the real limit" (06-interfaces-and-contracts.md:109). A first byte later than 5 s is a
  `ReadTimeout`, so the gateway sends the call again (maybe paid twice) and ends `UNAVAILABLE`. The ticket says "httpx
  defaults (ASSUMPTION)"; OpenAI latency is UNCONFIRMED. Option: `httpx.Timeout(5.0, read=60.0)`.
- The E2-T6 worktree `backend/.venv` holds only pip: run `poetry install --with dev` before tests.
- `respx` (0.23.1) is not needed; a capturing transport or the stub server is enough.

## Decisions

- ASSUMPTION: client-side cap check in `transport.py` as a module constant, not a `Settings` field: it mirrors the image
  and is not a tunable.
- ASSUMPTION: a clean end without `finish_reason` is `UPSTREAM_INTERRUPTED` with no retry even before the first token.
  The ticket's criterion says "a stream with no `finish_reason`, gives `error UPSTREAM_INTERRUPTED` and one call"; its
  description puts it under "After the first token".
- ASSUMPTION: "first token", `DecodingError` and 3xx handling as in the table.
- Kept from the ticket: `PoolTimeout` retries like any transport error.

## Unverified

- The internal ALB between api and Kong (demo and prod): whether it passes an early 413 through, or turns it into 502 or
  a reset. Not probed. The pre-check makes it irrelevant for over-cap bodies.
- Everything ran over loopback or a local Docker network (OrbStack, arm64). Slow links, TLS and packet loss were not
  probed; race counts will differ, exception classes are what to rely on.
- The Linux probe ran in `python:3.12-slim` with the pinned versions, not in the api image.
- Kong was built from the worktree `kong/` and run with demo keys and a closed upstream port. No OpenAI call.
- The `transport.py` sketch was not run.
- `probe/run.sh` was edited for the macOS run: `host()` now calls the cache venv, because the worktree env is empty.
