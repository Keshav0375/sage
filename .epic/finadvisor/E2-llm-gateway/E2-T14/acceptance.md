verdict: PASS
sha: 3748489010e19673b920bdffc6eb1d37e23bdb18

Runs made by the acceptance check at sha 3748489, through `worktree.py run E2-T14`:
- U: `sh -c 'cd backend && poetry run pytest tests/unit/test_rate_limit.py tests/unit/test_chat_route.py tests/test_settings.py tests/test_service_gate.py -v'` (output filtered): 110 passed.
- I: `--slot integration -- make test-integration "PYTEST=poetry run pytest -v tests/integration/test_rate_limit.py tests/integration/test_chat.py"`: 23 passed (4 in test_rate_limit.py, 19 in test_chat.py), fresh stack, `down -v` after.
- A: `make test-unit`: 981 passed, 155 deselected.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. 7th request: 429 `RATE_LIMITED`, retryable, JSON, `Retry-After` 1-60, no turn_events row, no gateway call, next minute passes (sha 3748489) | met | I: `integration/test_rate_limit.py::test_user_limit` passed. It asserts code, retryable, `retry-after == "45"`, unchanged table counts (incl. turn_events), model requests and fake calls, then 200 after +60 s. `error_of` (test_chat.py:144-149) asserts `application/json`. `60 - now % 60` (rate_limit.py:44) gives 1..60 |
| 2. Tenant limit 3, two users: 4th is 429, other tenant passes (sha 3748489) | met | I: `::test_tenant_limit_isolated` passed |
| 3. Over-limit user does not raise tenant counter; key names; TTL 1-120 (sha 3748489) | met | I: `::test_keys` passed (exact key set, user 3, tenant 1, both TTLs) |
| 4. Valkey unreachable: allowed and `rate_limit_unavailable` logged (sha 3748489) | met | U: `unit/test_rate_limit.py::test_fails_open` PASSED (closed port and a non-Valkey error, asserts the whole log list) |
| 5. No token: 401 and no `fa:rl:` key (sha 3748489) | met | I: `::test_limit_after_auth` passed on a fresh Valkey, with a positive control in the same test |
| 6. Defaults 6 and 120; 0 fails at boot (sha 3748489) | met | U: `test_settings.py::test_rate_limit_settings` PASSED (both keys, and .env.example) |

## Confirmed in code (backend/)
- INCR and EXPIRE 120 in one MULTI: src/api/rate_limit.py:19-22 (`client.pipeline()`, transaction by default), asserted by `test_one_transaction` (PASSED, U). The client is `app.state.valkey`: src/api/rate_limit.py:49, built at src/main.py:88, 50 ms socket timeout at src/cache/valkey.py:14.
- 429 through the envelope: raised at src/api/rate_limit.py:39-45, caught by `ChatRoute` at src/api/chat.py:42-43, `error_response` at src/api/envelope.py:9-22 (headers passed through).
- Log line: src/api/rate_limit.py:36 passes only the event name and `error_type` (class name). `merge_contextvars` (src/observability/logging.py:13) adds the request context, including `tenant_id` and `user_hash` (bound at src/auth/principal.py:128-132), never the raw user id, key or exception message.

## Other checks
- `git status --porcelain --untracked-files=all` empty; HEAD 3748489, the sha in tests.md and review.md. Checked after the runs U, I and A; not rechecked after the two full-suite attempts below.
- Diff: 12 files, all this ticket's. No secret, `.env`, TODO or FIXME; commits have no Claude attribution.
- New `noqa: F401/F811` (pytest fixture import) and one `type: ignore[arg-type]` (duck-typed fake) are in tests only; no gate is lowered. The `limit_chat` override in test_chat_route.py has its reason in a comment.
- Not re-run by this check: the full `make test-integration` (two calls returned PENDING, exit 3, with no result; tests.md reports 155 passed), check_compose.sh, ruff, format, mypy. CI covers the merge.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- CI green on the PR (ship.py waits), including the full integration suite.
- `fa-valkey` alarm on `rate_limit_unavailable`: E8-T16, out of scope here.
- review.md notes: `test_limit_after_auth` can hide a new count on a reused Valkey (delete `fa:rl:*` first); no test guards the two docker-compose pass-through lines.
- E2-T16: accept a client `X-Request-Id` only as a UUID (follow-ups/E2-T15-client-request-id.md).
