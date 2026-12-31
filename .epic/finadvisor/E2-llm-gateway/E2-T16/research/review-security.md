verdict: PASS
sha: 1e6ce2ca0e9bde40ebec6d722c431f68bef2ae44

PASS. No blocker and no fix: no probe got a forged identity header to a route, got past the 16 KiB limit or the fuse on a served /v1 route, mixed request ids, or put exception text in a reply.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/api/edge.py:118 | The limit and fuse test `scope["path"]`; the router strips `root_path` first | Run with uvicorn `root_path=/api`: POST /v1/chat is served by `chat`, no group counted, 16,385 B not 413 (422 from the pipeline). Not reachable today: `run_api`, `FastAPI()`, Dockerfile and compose set no root_path. Arch 08 8.3 rows 4, 5 | If a root_path is ever set, test `starlette._utils.get_route_path(scope)` |
| note | backend/src/api/edge.py:128-134 | The body is read for every /v1 request before auth, with no time limit | GET /v1/chat/<id>/events with `Content-Length: 100` and no body: no reply (waited 2-3 s); dff6d7f replied 503 (auth not configured) at once. POST was already held the same way on dff6d7f, so an attacker gains no new ability. Memory per connection is about limit + one receive chunk. The request is counted by the fuse but has no log line while held | none needed now |
| note | backend/src/api/edge.py:91-93,143-150 | `started` is set before the start message is logged and sent | Injected fault only. `log.info` raises: reply is Starlette's fixed JSON 500, without X-Request-Id. `send` raises on the start: reply is uvicorn's plain "Internal Server Error", not our 500, and a second RuntimeError is logged. No exception text reached the client in either | set `started = True` after `await send(message)` |
| note | backend/src/api/edge.py:88 | `path` is now the raw decoded `scope["path"]`; dff6d7f logged `request.url.path` | `/v1/a%0D%0Ab%3Fc` logs `"/v1/a\r\nb?c"` (dff6d7f: `"/v1/ab%3Fc"`). ESC, NUL, U+2028 are also kept. All JSON-escaped, one line each: no line injection with `json_output=True`, which the lifespan uses. Client text in the path can be personal data | E7-T18 field whitelist (log the route template) |
| note | backend/src/api/edge.py:141 | `exc_info=True` keeps exception text in `unhandled_error` | A route that raises logs `RuntimeError: secret-question-MARK\nforged` inside the JSON `exception` field. Same on dff6d7f; new is that the line has a request_id. Arch 08 8.5 says no exception text in logs; the ticket says keep today's line | follow-up with E7-T18 |

## Path table (real create_app(), real uvicorn socket, httptools)
"group" is the fuse counter that moved; "16385" is the status for a 16,385 B body. `-` = none.

| request | status | served by | group | 16385 |
|---|---|---|---|---|
| POST /v1/chat | 200 | chat | chat | 413 |
| POST /%761/chat, /v1/%63hat, /v1%2Fchat | 200 | chat | chat | 413 |
| POST http://x/v1/chat (absolute form), /v1/chat?x=1 | 200 | chat | chat | 413 |
| POST %2Fv1/chat | 400 (uvicorn) | - | - | 400 |
| POST //v1/chat | 404 | - | - | 404 |
| POST /v1//chat, /v1/CHAT | 404 | - | other | 413 |
| POST /V1/chat, /x/../v1/chat | 404 | - | - | 404 |
| POST /v1/chat/ | 307 | - | other | 413 |
| POST /v1/chat%0A, %0A%0A, %0D, %00, ;a=1, /v1/./chat | 404 | - | other | 413 |
| HEAD, OPTIONS, GET /v1/chat | 405 | chat (405) | other | 413 |
| GET /v1/chat/<id>/events | 404 (fake store) | chat_events | resume | 413 |
| GET /v1/chat/<id>/events%0A | 404 | - | other | 413 |
| GET /v1/chat/<id>%0A/events | 422 | chat_events | resume | 413 |
| GET /v1/chat/<id>/events/ | 307 | - | other | 413 |
| HEAD /v1/chat/<id>/events | 405 | chat_events (405) | other | 413 |
| GET /v1/chat/a%2Fb/events | 404 | - | other | 413 |
| GET /healthz / POST /healthz | 200 / 405 | healthz | - | not limited |
| GET /healthz%0A | 404 | - | - | 404 |
| root_path=/api, POST /v1/chat | 200 | chat | - | 422, not limited |
| root_path=/api, POST /api/v1/chat | 404 | - | - | 404 |
| test-added mount at /m, POST /m/x | 200 | mounted app | - | 200, not limited |
| test-added mount at /v1/m, POST /v1/m/x (16,385 B) | 413 | refused at the edge | other | 413 |

Starlette's route regex ends in `\Z`, not `$`, so the trailing-newline bypass does not exist. The app mounts nothing.

## Checked and fine
- Header strip -> x-user-id (any case, repeated, padded value), x_user_id, X-User_Id, x-tenant-id, x_tenant_id, x-forwarded-user, x_forwarded_user, x-fa-*, X_FA_*, X-Fa_Request-Id, traceparent (any case): the route saw none. `X-User-Id :`, `X User Id:` and obs-fold: 400 from uvicorn. X.User.Id, X-UserId, tracestate, baggage, Forwarded, X-Forwarded-Email pass: not in the ticket list, and the only header reads in src are the edge's own and provider response headers.
- Body count -> chunked 16,385 and endless chunked: 413 at once. CL=5 with 20,000 sent: 422 (only 5 bytes are the body). CL=20000 with nothing sent: 413 at once. CL=-1, CL=abc, two Content-Lengths, CL + chunked: 400 from uvicorn. GET with 16,385 B: 413. About 216,000 one-byte chunks: 413, traced peak 2,536 KiB including the client's 1,268 KiB buffer. dff6d7f had no body cap (5 MB unauthenticated POST: 422 after reading it; new: 413).
- X-Request-Id -> tab, non-ASCII bytes, braced UUID: replaced. Repeated header: the first value decides (bad first gives a new id), nothing of the second is returned.
- Client values -> method: unknown bytes get 400 from uvicorn. X-Request-Id: the /llm `x-fa-request-id` was the returned UUID, a forged `X-FA-Request-Id` was dropped. This is tighter than dff6d7f, which copied any client string to logs, ledger and /llm. `llm_ledger.request_id` is plain text with no unique constraint. Query strings are not in the structlog lines. No path or method goes to the ledger or /llm (grep of src).
- Request id mixing -> two overlapping requests, two pipelined requests on one connection (second without an id got a new one, and no tenant_id/user_hash bound by the first), an SSE POST whose client left followed by request E while the turn still ran: no id of one appeared in the other's lines or headers. Not observed: a log line written by the detached turn after E ran (the fake gateway path logs nothing then); it holds by the task's own context copy.
- Errors in the middleware -> settings missing and `receive` raising: our fixed 500 with X-Request-Id, no exception text. `send` or logger failure: see the note above.
- Fuse memory -> at most 3 counters, reset per minute; no client key. A client can use up the shared per-task budget for all users: that is the arch design (8.6).
- Secrets -> `gitleaks git --log-opts=dff6d7f..1e6ce2c --config .gitleaks.toml --redact`: 2 commits, no leaks found.
- Dependencies, CI -> no change to lock file, pyproject or .github.
- Worktree -> HEAD 1e6ce2c, `git status` clean after the probes; probes ran on copies (python imported `src` from the copy, checked), no probe process left.

## Not checked
- Docker, compose, Linux, ALB/CloudFront in front -> not needed for this lens.
- `API_WORKERS > 1` with real processes -> the code part and research cover it.
- Test mutations, cut stream, logger change, acceptance criteria -> the code part.
- h11 parser -> the lock installs httptools, which was used.
- trivy, pip-audit, npm audit -> no Dockerfile or lock change.

Probes: /private/tmp/claude-501/s/498598513722/scratchpad/t16-security/probes/
