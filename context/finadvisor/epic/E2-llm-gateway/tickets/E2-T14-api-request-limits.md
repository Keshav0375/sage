---
key: "E2-T14"
title: "Limit requests per user and tenant in the api"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E2-T11", "E2-T10"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":482,"id":7315800236,"node_id":"I_kwDOSfd6OM8AAAABtA5ArA","url":"https://github.com/Keshav0375/FinAdvisor/issues/482"}
branch: "feat/E2-T14-api-request-limits"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/547"
updated: "2026-12-27"
---
## Summary
`POST /v1/chat` refuses a user or a tenant that sends too many requests in one minute, with 429 `RATE_LIMITED` and `Retry-After`, before any stream starts.

## Description
Arch 06 6.1: "api, after the token check | 6/min per user (`RATE_LIMIT_USER_PER_MIN`), default 120/min per tenant (`RATE_LIMIT_TENANT_PER_MIN`); one-minute windows (up to 2x at a window edge, accepted); if Valkey is down, allow and alarm | 429 `RATE_LIMITED` with `Retry-After`". Arch 04 4.13: "`fa:rl:{tenant_id}:{user_id}:{minute}`, `fa:rl:{tenant_id}:{minute}`; INCR + EXPIRE | 2 min | Internal uuids from the token". Paths are relative to the FinAdvisor repo.

**Files**
- New `backend/src/api/rate_limit.py`: `check_rate_limit(client, settings, principal)`, used as a dependency of `POST /v1/chat` in `backend/src/api/chat.py` (E2-T11).
- `backend/src/errors.py` and `backend/src/main.py`: the 429 error. Body as the auth errors: `{"error": {"code": "RATE_LIMITED", "message": ..., "request_id": ..., "retryable": true}}`, header `Retry-After`.
- `backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`: `RATE_LIMIT_USER_PER_MIN=6`, `RATE_LIMIT_TENANT_PER_MIN=120`, both > 0.
- `backend/tests/`: existing chat tests that send more than 6 requests as one user raise the limit in their settings.

**Rule**
- Order: token check (`get_principal`), then this limit, then the rest of the route (before the `turn_events` insert, any model call and any stream byte; arch 12.2 stage 2).
- `minute` = `int(unix_time // 60)`. Ids are `principal.tenant_id` and `principal.user_id` (`users.id`), never from a header or body.
- On `app.state.valkey` (E2-T10): `INCR` and `EXPIRE 120` in one `MULTI` pipeline. User key first. Over the user limit: refuse and do not count on the tenant key, so one user cannot use up the tenant's limit (ASSUMPTION). Else the same for the tenant key.
- Refused when the count is greater than the limit. `Retry-After` = whole seconds to the next minute, at least 1.
- Every `POST` counts, also a repeat with the same `Idempotency-Key` (ASSUMPTION).
- Only `POST /v1/chat` is limited (ASSUMPTION: the only route with 429 `RATE_LIMITED` in arch 06 6.1; resume costs no model call).

**Failure:** any Valkey error or timeout (50 ms) allows the request and logs `rate_limit_unavailable` with the error class only. This log line is what the alarm builds on (E8).

Out of scope: the api fuse per process before the token check (E2-T16), WAF (prod), `BUSY` (E2-T12), tenant budgets (E2-T13), the UI message (E3-T9), metrics and alarms (E8).
Live run: none (tests of this ticket). The alarm `fa-valkey` is E8-T16.

## Tests
- Unit: `backend/tests/unit/test_rate_limit.py`, `backend/tests/test_settings.py`
- Integration: `backend/tests/integration/test_rate_limit.py` (Valkey, Postgres)

## Acceptance criteria
- [ ] Given 6 requests of one user in one minute, then the 7th gets 429 with code `RATE_LIMITED`, `retryable: true`, a JSON body (not `text/event-stream`) and `Retry-After` from 1 to 60; no `turn_events` row and no gateway call come from it; the next minute it passes (`backend/tests/integration/test_rate_limit.py::test_user_limit`, fixed clock).
- [ ] Given `RATE_LIMIT_TENANT_PER_MIN=3` and two users of one tenant, then the 4th request of the tenant gets 429 and a user of another tenant passes (`::test_tenant_limit_isolated`).
- [ ] Given a user over the limit, then more requests of that user do not raise the tenant counter; both keys have the names above and a TTL from 1 to 120 s (`::test_keys`).
- [ ] Given Valkey is not reachable, then the request is allowed and `rate_limit_unavailable` is logged (`backend/tests/unit/test_rate_limit.py::test_fails_open`).
- [ ] Given no token, then the answer is 401 and no `fa:rl:` key is written (`backend/tests/integration/test_rate_limit.py::test_limit_after_auth`).
- [ ] The defaults are 6 and 120 and a value of 0 fails at boot (`backend/tests/test_settings.py::test_rate_limit_settings`).
