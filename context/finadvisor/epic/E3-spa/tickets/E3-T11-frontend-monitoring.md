---
key: "E3-T11"
title: "Frontend monitoring: errors, page speed, request id link to backend traces"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T6", "E3-T7", "E3-T9"]
arch_refs: ["deep-dive/17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces", "deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache", "deep-dive/17-frontend.md#174-api-contract", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/09-observability.md#91-tracing"]
issue: {"repo":"Keshav0375/FinAdvisor","number":521,"id":7324014413,"node_id":"I_kwDOSfd6OM8AAAABtIuXTQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/521"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The SPA reports errors and page speed to `POST /v1/client-events`, and an error notice shows the request id that leads to the backend trace.

## Description
Implements 17.12 (both parts, api and browser). Paths are relative to the FinAdvisor repo.

**Backend**
- New `backend/src/api/client_events.py`: `POST /v1/client-events`, `get_principal`, 204 with no body, `operation_id` `report_client_events`. Include it in `main.py`.
- Body: `{"release": str, "events": [1 to 10 items]}`; unknown fields are refused with 422 (error shape of 6.1).
- `kind: "error"`: `code` (`RENDER`, `UNHANDLED`, `CHUNK_LOAD`, `STREAM_PARSE`, `API`), `error_name` (letters only, at most 64), `api_code?`, `frames` (at most 10, form `assets/<file>.js:<line>:<column>`), `route` (pattern such as `/c/:conversationId`), `request_id?`, `turn_id?` (UUIDs).
- `kind: "vital"`: `name` (`LCP`, `INP`, `CLS`), `value` (finite, 0 or more), `route`.
- Every string has a length limit and a pattern, `route` is one of the route patterns of 17.3, and `release` matches `[A-Za-z0-9._-]{1,64}` (ASSUMPTION). No free text field exists, so no user text can be logged.
- Limit: `RATE_LIMIT_CLIENT_EVENTS_PER_MIN=10` per user after the token check (config, `.env.example`, compose `x-backend-env`), Valkey key `fa:rl:ce:{tenant_id}:{user_id}:{minute}`, in `api/rate_limit.py` (E2-T14). Over it: 429 `RATE_LIMITED`. Valkey down: allow. The 16 KB limit and the "other" fuse group come from E2-T16.
- One structured log line `client_event` per event with `tenant_id` and `user_hash`. No database write, no metric, no alarm.
- Regenerate `docs/contracts/openapi.json` and `frontend/src/shared/api/schema.d.ts`.

**Frontend** (`frontend/src/shared/monitoring/`, started by `app`)
- Sources: the error boundary, `window` `error` and `unhandledrejection`, `vite:preloadError` (`CHUNK_LOAD`), stream parse errors, API errors with `IDEMPOTENCY_KEY_REUSED` or an unreadable body (ASSUMPTION).
- Vitals with the `web-vitals` package 6.2.3 (arch 11.1) (ASSUMPTION: new dependency; INP is not simple by hand).
- At most 20 events per page load, the same error once, at most 10 per request. Send when the page is hidden, with `fetch`, `keepalive` and the token. No token: drop. A failed or 429 send is dropped, with no retry, and never reported again.
- Never send an error message text, question, answer, URL with ids, user name or token.
- An error notice shows "Reference: <request_id>" when there is one.

**Source maps**: Vite `build.sourcemap: "hidden"`. New `frontend/scripts/resolve-frame.mjs` turns a frame and a maps folder into a source line with `node:module` `SourceMap`.

Out of scope: browser OpenTelemetry, errors before login, the maps upload (E7-T13), the dashboard query (E8-T3).
Live run: none (tests of this ticket)

## Tests
- Unit: `backend/tests/unit/test_client_events.py`, `frontend/src/shared/monitoring/report.test.ts`, `frontend/src/shared/monitoring/resolve-frame.test.ts`
- Integration: `backend/tests/integration/test_client_events.py` (Postgres, Valkey), `frontend/src/app/monitoring.int.test.tsx` (mock api)

## Acceptance criteria
- [ ] Given an unknown field, 0 or 11 events, a bad frame, a `route` with a real id or a `message` field, then the model refuses it (`backend/tests/unit/test_client_events.py::test_body_rules`).
- [ ] Given a valid body with a token, then 204, one `client_event` log line per event with `tenant_id` and `user_hash`, and no new database row; without a token 401; a 17 KB body 413 (`backend/tests/integration/test_client_events.py::test_report`).
- [ ] Given 10 requests in one minute, then the 11th gets 429 `RATE_LIMITED`; another user passes; with Valkey down the request passes (`backend/tests/integration/test_client_events.py::test_limit`).
- [ ] Given an error whose message holds a marker string, then the marker is in no request; the same error twice is sent once; the 21st event is dropped; a 429 is not retried (`report.test.ts::privacy_and_limits`).
- [ ] Given a frame and a fixture source map, then the script prints the source file and line (`resolve-frame.test.ts::maps_frame`).
- [ ] Against the mock api: a failed request shows "Reference: <X-Request-Id>", and when the page is hidden one POST goes out with `keepalive`, the token and the route pattern (`monitoring.int.test.tsx::reference_and_flush`).
- [ ] `npm run build` makes `.map` files and no built `.js` file holds `sourceMappingURL` (command output in the PR); the contract check of E3-T2 passes.
