---
key: "E2-T16"
title: "Add the api edge middleware: header strip, body limit, fuse, request id"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T11", "E2-T14"]
arch_refs: ["deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/08-security-and-privacy.md#811-config-keys-failure-modes-and-done-checks", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":483,"id":7315800995,"node_id":"I_kwDOSfd6OM8AAAABtA5Dow","url":"https://github.com/Keshav0375/FinAdvisor/issues/483"}
branch: "feat/E2-T16-api-edge-middleware"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/548"
updated: "2026-12-27"
---
## Summary
The api does the edge jobs in plain ASGI middleware: it strips forged headers, limits the body size and the request rate per process, and checks the client `X-Request-Id`.

## Description
ADR-070: the api is the edge and Kong is internal only. The edge jobs of the api are "plain ASGI, not `BaseHTTPMiddleware`" and the same code runs in compose, `kind`, demo and prod. Arch 08 8.3 rows 2 to 7 give the jobs. Paths are relative to the FinAdvisor repo.

**Files**
- New `backend/src/api/edge.py`: the ASGI middleware.
- `backend/src/main.py`: add it; remove `request_logging_middleware` and `app.add_middleware(RequestContextMiddleware)`.
- `backend/src/observability/logging.py`: remove `RequestContextMiddleware` (keep `bind_request_context`).
- `backend/src/entrypoint.py` (`run_api`): `timeout_keep_alive=305` (the public ALB idle timeout is 300 s) and `workers=settings.api_workers`.
- `backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`: `RATE_LIMIT_FUSE_CHAT_PER_MIN=600`, `RATE_LIMIT_FUSE_RESUME_PER_MIN=600`, `RATE_LIMIT_FUSE_OTHER_PER_MIN=1200` (per task, ESTIMATE), `REQUEST_MAX_BYTES=16384`, `API_WORKERS` (default 1, ASSUMPTION; the deploy sets the vCPU count). All > 0.
- `backend/tests/test_logging.py` (the two middleware tests), `test_entrypoint.py`, `test_settings.py`: update. New `backend/tests/unit/test_edge.py`.

**Jobs**
1. Headers: remove `X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User`, every `X-FA-*` and `traceparent` from the request before any route sees it (any letter case). Identity comes from the token only.
2. `/llm` headers: `KongTransport` builds them from scratch. No inbound header is copied to a `/llm/*` call.
3. Body limit: a `/v1/*` body over `REQUEST_MAX_BYTES` gets 413 `INPUT_TOO_LONG`, `retryable: false`, in the error shape `{"error": {"code", "message", "request_id", "retryable"}}`. It also holds with no `Content-Length` (chunked). Use the Starlette `max_body_size` (Starlette >= 1.6.0) if it works with FastAPI (UNCONFIRMED; this ticket proves it), else count the bytes in the middleware. Write the result in the PR.
4. Fuse: in-process counter per process, before the token check, no client key. Groups: `POST /v1/chat`; `GET /v1/chat/{turn_id}/events`; all other `/v1/` routes together. Process limit = per-task value // `API_WORKERS`, at least 1. One-minute windows (ASSUMPTION, as E2-T14). Over the limit: 429 `RATE_LIMITED`, `retryable: true`, with `Retry-After`. `/healthz` and `/readyz` are not counted.
5. `X-Request-Id`: keep the client value only if it is a UUID (ASSUMPTION: the arch gives no format); else make a new uuid4. Bind it to the log context and return it on every response, also on 413, 429 and 500.
6. Logging: keep today's `http_request` line and the fixed 500 reply of `request_logging_middleware`.
7. SSE: pass response messages through at once, with no buffering. The E2-T11 `: ping` every 15 s still arrives.

Out of scope: the access log field whitelist and the client IP (E7-T18); ALB path rules and WAF (E7); limits per user and tenant (E2-T14); Kong routes (E2-T5).
Live run: none (tests of this ticket)

## Tests
- Unit: `backend/tests/unit/test_edge.py`, `backend/tests/test_entrypoint.py`, `backend/tests/test_logging.py`, `backend/tests/test_settings.py`
- Integration: none. The middleware keeps its counters in the process and touches no Postgres, Valkey, Kong or S3.

## Acceptance criteria
- [ ] A request with forged `X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User`, `traceparent` and `X-FA-Tenant-Hash` reaches the route without them, and no captured `/llm/*` request holds a forged value (`backend/tests/unit/test_edge.py::test_forged_headers`).
- [ ] A `/v1/chat` body of 16,385 bytes, with and without `Content-Length`, gets 413 `INPUT_TOO_LONG` with a `request_id` and makes no gateway call; 16,384 bytes is not refused for its size (`::test_body_limit`).
- [ ] With `RATE_LIMIT_FUSE_CHAT_PER_MIN=6`, `API_WORKERS=2` and a fixed clock, the 4th chat request of the minute gets 429 `RATE_LIMITED` with `Retry-After`; the resume and other groups still pass, `/healthz` is never counted, and the next minute passes (`::test_fuse`).
- [ ] A client `X-Request-Id` that is a UUID comes back unchanged; a long, non-UUID or control-character value is replaced and is in no log line (`::test_request_id`).
- [ ] On a silent stream the client gets `: ping` through the full app before the stream ends (`::test_ping_arrives`).
- [ ] `run_api` calls uvicorn with `timeout_keep_alive=305` and `workers=API_WORKERS` (`backend/tests/test_entrypoint.py::test_api_keep_alive_and_workers`).
- [ ] `git grep -nE "BaseHTTPMiddleware|RequestContextMiddleware|request_logging_middleware" -- backend/src` prints nothing; the `backend-gate` check of `ci-backend.yml` passes.
- [ ] The two `RequestContextMiddleware` tests are gone and the log context binding still works (`backend/tests/test_logging.py::test_contextvars_binding`).
- [ ] The three fuse values default to 600, 600 and 1200, `REQUEST_MAX_BYTES` to 16384 and `API_WORKERS` to 1, and a value of 0 fails at boot (`backend/tests/test_settings.py::test_edge_settings`).
