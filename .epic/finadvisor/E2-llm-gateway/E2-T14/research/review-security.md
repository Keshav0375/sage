verdict: PASS
sha: 3748489010e19673b920bdffc6eb1d37e23bdb18
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/observability/logging.py:37 (older than this diff) | `request_id` is the client's `X-Request-Id`, unchecked | An authenticated caller sends any text in `X-Request-Id` and it appears in their own `rate_limit_unavailable` line and 429 body. It cannot carry a key or an id the caller does not already hold | Not for this ticket |

No blocker and no fix.

## Outputs this change can produce (captured from the run)

| output | real content | key? | raw user id? | path:line |
|---|---|---|---|---|
| `rate_limit_unavailable`, app's own logging setup, real `get_principal` | `{"error_type": "ConnectionError", "event": "rate_limit_unavailable", "tenant_id": "1de3f1af-3abe-431b-a6bb-4806682634b3", "user_hash": "49e065c875e6596c", "request_id": "b5d89311-6fb6-46ae-aa68-e9dd75d6d76e", "level": "warning", "timestamp": "2026-12-31T03:21:10.916359Z"}` | no | no | backend/src/api/rate_limit.py:35; context bound at backend/src/auth/principal.py:128-132 |
| same line, other real failures | `error_type` = `ConnectionError` (refused, URL with a password), `ResponseError` (user key holds a non-number), `OutOfMemoryError` (noeviction). Same fields, no message, no traceback, no password | no | no | rate_limit.py:34-35 |
| stdlib log records during those failures (DEBUG) | none holds `fa:rl`; valkey-py's asyncio client logs nothing | no | no | backend/src/cache/valkey.py:16 |
| 429 body | `{"error":{"code":"RATE_LIMITED","message":"Too many requests. Try again later.","request_id":"36b3978d-838e-4d81-9551-a243fcf5506a","retryable":true}}` | no | no | rate_limit.py:38-45; backend/src/api/envelope.py:16-22 |
| 429 headers | `retry-after: 45`, `content-length: 150`, `content-type: application/json`, `x-request-id` | no | no | rate_limit.py:44; backend/src/api/chat.py:43 |
| `ApiError` text | `str` = `RATE_LIMITED`, `repr` = `ApiError('RATE_LIMITED')`. Caught in the route and not logged | no | no | backend/src/errors.py:37; chat.py:42-43 |
| app access log | `{"method": "POST", "path": "/v1/chat", "status": 429, "duration_ms": 0.7, "tenant_id": "124afb00-...", "user_hash": "e5c9980240ef1d10", "event": "http_request", ...}` | no | no | backend/src/main.py:234-241 |
| uvicorn access log | `INFO:     127.0.0.1:54858 - "POST /v1/chat HTTP/1.1" 429 Too Many Requests` (a query string is the caller's own text) | no | no | backend/src/entrypoint.py:70 (defaults) |
| spans and trace attributes | none. FastAPI telemetry is off, no valkey or redis instrumentation package is in the venv, and `rate_limit.py` starts no Langfuse span | no | no | backend/src/main.py create_app `telemetry=`; site-packages listing |

`user_hash` is SHA-256 of `users.id`, first 16 hex characters (backend/src/observability/tracing.py `user_hash`), as arch 08 8.5 states; `tenant_id` is allowed there and in 09 9.2. A scan of the whole captured stdout and stderr of the HTTP probe found 0 lines with `fa:rl` or a raw user id (before the probe's own prints).

## Bypass attempts (user limit 6, real JWT through `get_principal` unless said)

| attempt | result |
|---|---|
| `X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User`, `X-Forwarded-For` for another identity | 429, held |
| `?user_id=&tenant_id=` | 429, held |
| `user_id`, `tenant_id` in the body | 429, held (counted before body validation) |
| repeated `Idempotency-Key` | 429 three times, held |
| `/v1/chat/`, `/v1/chat%2F` | 307 to `/v1/chat`, which is counted |
| `/V1/CHAT`, `/v1/Chat`, `//v1/chat`, `/v1//chat` | 404 |
| `/v1/%63hat` | 429, same route, held |
| GET, PUT, PATCH, DELETE, HEAD, OPTIONS | 405; `X-HTTP-Method-Override: GET` on a POST gives 429 |
| new token of the same user; tenant claim in upper case or without dashes | 429, held (the key uses the parsed UUID and `users.id`) |
| 25 at once, ASGI | 6 x 200, 19 x 429 |
| real uvicorn socket, shipped 50 ms Valkey timeouts, cold pool, one user, two waves of 25, 100, 500, 2000 at once | wave 1: exactly 6 x 200, the rest 429; wave 2: all 429; 0 fail-open lines; tenant key stayed 6 |
| event-loop load: 6 parallel senders of 4 MB bodies while 300 valid requests go out | 6 x 200, 294 x 429, 6 model calls, 0 fail-open lines. A one-machine probe, not a proof that no load can trip the 50 ms timeout |
| same `sub` in two tenants | separate keys and counters, neither touches the other |
| broken JSON with a token | 422, not counted; no model call |

## Lock-out attempts

| attempt | result |
|---|---|
| one user over the limit uses up the tenant limit | 50 posts: user key 50, tenant key 6. Held (rate_limit.py:28-32, `or` short circuit) |
| most tenant budget one user can use per minute | 6 of 120 at the defaults, also with 422 requests (6 x 422, then 44 x 429). If `RATE_LIMIT_USER_PER_MIN` is raised to 120 (the arch's demo quality run), one user can use all of it; that is a stated assumption of the arch |
| no token, junk token, forged signature, unprovisioned user in another tenant | 401 each, no `fa:rl:` key |
| wrong-cell token | 421, no `fa:rl:` key |
| user A raises the counter of user B or of another tenant | not possible: both parts of the key come from the verified principal (rate_limit.py:24,29-31); the spoofing probes above left the other counters unchanged |

## Checked and fine

- Clock: at t=59.999 the 7th request gives 429 with `retry-after: 1`; at t=60.0 the same user passes (422 for the probe's extra field, so admitted); right after, `retry-after: 60`. TTL of every key 120 s. `INCR` and `EXPIRE` go in one `MULTI` (rate_limit.py:19-22), so no key stays without a TTL, and the minute in the name ends the window even though each hit renews the TTL.
- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 2 commits, no leaks found.
- `.env.example` adds two numbers. `docker-compose.yml` passes two optional keys with no value; no new port, service or secret.
- `gt=0` on both settings (backend/src/config.py:203-205), so a zero or negative value stops the boot.
- No new route, outbound host, dependency or lock-file change.
- Probe identity: `src.__file__` = `/private/tmp/claude-501/s/498598513722/scratchpad/sec.ZoHL/backend/src/__init__.py` (a `git archive` copy of HEAD). The worktree stayed clean.
- Own stack (`-p secrev14`, ports 55714 and 56714) removed with its volume; 0 containers and volumes left.

## Not checked

- TLS Valkey (ElastiCache, `rediss://`) and clock skew between several api tasks: no such stack locally.
- A silent (accepting, never answering) Valkey: not re-measured; the class-only rule was proven with three other failures.
- Body size limit and the fuse before the token check: owned by E2-T16 and the WAF rule.
- pip-audit, trivy: not run, no lock file or Dockerfile change.
- The repo's own tests: not run by this review.
- The probe copy at the path above is left in the session scratchpad (`rm -r` is refused by the sandbox).
