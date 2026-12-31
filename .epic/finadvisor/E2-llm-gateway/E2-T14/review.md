verdict: PASS
sha: 3748489010e19673b920bdffc6eb1d37e23bdb18

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | backend/tests/integration/test_rate_limit.py:124 | `test_limit_after_auth` compares key sets under a fixed `MINUTE`, so a key left by an earlier run hides a new count | Measured with the "count before auth" mutant on one Valkey: run 1 red, run 2 inside the 120 s TTL green. `make test-integration` ends with `down -v` (Makefile:27), so CI starts fresh and still guards the rule. Smallest fix: delete `fa:rl:*` before the scan | code |
| note | docker-compose.yml:61-62 | No test goes red if the two pass-through lines are removed (from a grep, not run as a mutant) | A value in `.env` would then not reach the api container. Today it is right: unset gives 6 and 120, set gives the set value. The other optional keys have no such test either | code |

No blocker and no fix.

## Result per lens
| lens | verdict | report |
|---|---|---|
| review-code | PASS, 2 notes | research/review-code.md |
| review-security | PASS, 1 note (older code, see Follow-ups) | research/review-security.md |

I read the diff's source files, the two new test files and the lines behind each finding. The runs below are the reviewers'; I have no shell and did not repeat them.

## Does each new test go red when its behaviour is removed? Yes
Mutants ran in a `git archive` copy with real Valkey and Postgres, Valkey flushed before each. IT = tests/integration/test_rate_limit.py, UT = tests/unit/test_rate_limit.py.

| behaviour | mutant | red |
|---|---|---|
| user first | the two counts swapped | IT::test_keys:105 (tenant key 3, want 1); UT::test_one_transaction:67 |
| short circuit | both keys always counted | IT::test_keys:105 |
| MULTI | `pipeline(transaction=False)` | UT::test_one_transaction:67 |
| fail open | the except branch re-raises; only `ValkeyError` caught | UT::test_fails_open, both mutants |
| 401 before the limit | the limit without `get_principal`, no token counted | IT::test_limit_after_auth:124, on a fresh Valkey only (note 1) |
| Retry-After through ChatRoute | `exc.headers` not passed | IT::test_user_limit:58 KeyError |

Also red: `>=` for each limit, three wrong Retry-After values, no EXPIRE, no dependency on the route, limit inside the route body, user key without the tenant, `str(exc)` logged, 429 raised inside the `try`, a window that never rolls. No mutant survived a fresh Valkey.

All 6 acceptance criteria passed at this sha. ruff, ruff format and mypy are clean.

## Can an output hold a key or a user id? No
| output | holds |
|---|---|
| `rate_limit_unavailable` line (rate_limit.py:36) | `error_type` (class only), `tenant_id`, `user_hash`, `request_id`, level, time. The context comes from auth/principal.py:128-132: a hash, not the raw id |
| 429 body and headers | fixed code and message, `request_id`, `retryable`; `Retry-After`, `X-Request-Id` |
| `ApiError` text | `RATE_LIMITED` |
| access logs | method, path, status, duration, `tenant_id`, `user_hash` |
| traces | none: no Valkey instrumentation is installed and the limit starts no span |

`tenant_id` is a raw uuid; arch 08 8.5 and 09 9.2 allow it. `request_id` is text the client chose (Follow-ups 1).

## Bypass and lock-out
- Bypass: none found. Both ids come from the verified principal (rate_limit.py:27,31,33). Ids in a header, query or body, a repeated Idempotency-Key, path variants, other methods and a new token of the same user all stayed limited or did not reach the route. Up to 2000 requests at once gave exactly 6 x 200.
- Lock-out: none found. One user over the limit made 50 posts and the tenant key stayed at 6, so one user can use at most 6 of the 120. 401 and 421 write no key. One user cannot raise another user's or tenant's counter.
- Window: the 7th request at t=59.999 gives 429 with `Retry-After: 1`; at t=60.0 the user passes.
- By design, not findings: Valkey down allows the request; up to 2x at a window edge; broken JSON with a token is not counted (422, no model call).

## Dropped findings
- Client-chosen `X-Request-Id` in the log line and 429 body (backend/src/observability/logging.py:42; the security report cites :37): real, but older than this diff and already owned. Moved to Follow-ups.

## Follow-ups (real, but outside this ticket)
1. E2-T16: keep a client `X-Request-Id` only when it parses as a UUID. Already recorded in follow-ups/E2-T15-client-request-id.md.

## Not checked
- The full integration suite, `tests/compose/check_compose.sh`, and plan.md's model and LiteLLM gate commands: not run in this review. Only the new integration file and `test_chat.py` ran.
- Valkey over TLS and clock skew between several api tasks: no such stack here.
- execution.md was not read: the reviewer role judges the code, not the build story.
