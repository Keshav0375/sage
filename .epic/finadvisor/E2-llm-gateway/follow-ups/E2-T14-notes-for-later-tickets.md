# E2-T14 notes for later tickets

- type: story, epic: E2. Human only: only the Docker item. Evidence: E2-T14/review.md, E2-T14/research.md. PR 547, master dff6d7f.

- E2-T12, T13, T16, T17: `POST /v1/chat` has `dependencies=[Depends(limit_chat)]` (`src/api/rate_limit.py`). A unit app without `app.state.valkey` must override `limit_chat`, else it gives 503 or hangs. A test with more than 6 posts of one user in a minute must set `RATE_LIMIT_USER_PER_MIN`.
- E2-T12, T13, T16: `ApiError(..., headers={...})` now sends headers such as `Retry-After`.
- E2-T12, T13, T16, T17: a new integration test file needs its count in `ADDED_INTEGRATION` of `backend/tests/test_service_gate.py`.
- E2-T16: broken JSON with a valid token gives 422 and is not counted. Client `X-Request-Id`: see E2-T15-client-request-id.md.
- Next ticket that edits `backend/tests/integration/test_rate_limit.py`: delete `fa:rl:*` before the first scan in `test_limit_after_auth`; on a Valkey reused within 120 s the 401 check can pass falsely. CI starts fresh.
- No test guards the two `RATE_LIMIT_*` pass-through lines in `docker-compose.yml`; other optional keys have none either.
- E8-T16: the alarm builds on `rate_limit_unavailable`. Its own field is `error_type`; the shared log context adds `request_id`, `tenant_id`, `user_hash`.
- UNVERIFIED: Valkey over TLS, clock skew between api tasks, and a slow Valkey (from the code up to about 650 ms per request, not measured).
- Docker (human, or before the next local test run): the Docker daemon on this machine stopped answering on 2026-12-30/31. The hung E2-T14 compose processes were killed, so its containers and volumes may still exist.
