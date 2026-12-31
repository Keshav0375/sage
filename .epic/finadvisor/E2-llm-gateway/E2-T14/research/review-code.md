verdict: PASS
sha: 3748489010e19673b920bdffc6eb1d37e23bdb18

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/tests/integration/test_rate_limit.py:124 | `test_limit_after_auth` asserts `limit_keys() <= before` with a fixed `MINUTE`. A no-token count lands under a constant key, so a key left by an earlier run hides it. | Measured with mutant 5a on one Valkey: run 1 red, run 2 (within the 120 s TTL) passed. A fresh Valkey (`make test-integration` does `down -v`) is red, so CI still guards the rule. | delete `fa:rl:*` before the scan |
| note | docker-compose.yml:61-62 | No test goes red if the two pass-through lines are removed (grep of `tests`, `backend/tests`; not run as a mutant). | `RATE_LIMIT_USER_PER_MIN=20` in `.env` would be ignored by the `api` container. The behaviour today is right (measured below). | none needed; same as the other optional keys |

No blocker, no fix.

## Criteria (all at HEAD, real Postgres 17 and Valkey for the integration ones)

| criterion | code | test | result |
|---|---|---|---|
| 1. 7th request 429 JSON, Retry-After, no row, no gateway call, next minute passes | rate_limit.py:25-45, chat.py:43, chat.py:66 | integration/test_rate_limit.py::test_user_limit | passed |
| 2. tenant limit, other tenant passes | rate_limit.py:33 | ::test_tenant_limit_isolated | passed |
| 3. over-limit user not counted on tenant key, key names, TTL | rate_limit.py:19-23, 30-33 | ::test_keys | passed |
| 4. Valkey not reachable: allowed and logged | rate_limit.py:35-37 | unit/test_rate_limit.py::test_fails_open | passed |
| 5. no token: 401, no `fa:rl:` key | rate_limit.py:48 | integration ::test_limit_after_auth | passed |
| 6. defaults 6 and 120, 0 fails at boot | config.py:204-205 | test_settings.py::test_rate_limit_settings | passed |
| ticket rule: INCR + EXPIRE in one MULTI | rate_limit.py:20-22 | unit ::test_one_transaction | passed |

## Mutants
Each in a copy of `git archive HEAD` with `PYTHONPATH` on the copy (`src.__file__` printed: `.../scratchpad/rc.aRPe90/repo/backend/src/__init__.py`). Valkey flushed before each. Tests run: the two new files, `test_chat.py`, `unit/test_chat_route.py`, `test_rate_limit_settings`. `IT` = integration/test_rate_limit.py, `UT` = unit/test_rate_limit.py.

| mutant | change | red test : assert line |
|---|---|---|
| 1 tenant first | the two counts swapped | IT::test_keys:105 `get(tenant_key) == b"1"` (got 3); UT::test_one_transaction:67 |
| 2 no short circuit | both counts always run | IT::test_keys:105 (got 3) |
| 3 no MULTI | `pipeline(transaction=False)` | UT::test_one_transaction:67 (`False`, want `True`). `test_fails_open` also red, only because `_Raising.pipeline()` takes no keyword (TypeError) |
| 4a re-raise | except branch ends in `raise` | UT::test_fails_open:39 ConnectionRefusedError; test_chat.py::test_valkey_stopped 503 != 200 |
| 4b narrow except | `except ValkeyError` | UT::test_fails_open (RuntimeError escapes) |
| 5a count before auth | `limit_chat` without `Depends(get_principal)`; no token counted under an anonymous id | IT::test_limit_after_auth:124 `limit_keys() <= before` (fresh Valkey only, see note) |
| 6 no headers | ChatRoute drops `exc.headers` | IT::test_user_limit:58 KeyError `retry-after` |
| 7a user `>=` | | IT::test_user_limit:51; IT::test_keys:97; test_chat.py::test_no_cache_write |
| 7b tenant `>=` | | IT::test_tenant_limit_isolated:80 (`b1` 429) |
| 8a Retry-After elapsed | `now % 60` | IT::test_user_limit:58 `'15' == '45'` |
| 8b constant | `"60"` | IT::test_user_limit:58 `'60' == '45'` |
| 8c off by one | `61 - now % 60` | IT::test_user_limit:58 `'46' == '45'` |
| 9 no EXPIRE | line removed | IT::test_keys:107 `1 <= -1`; UT::test_one_transaction:67 |
| 10 no dependency | removed from the route | IT::test_user_limit:56, test_tenant_limit_isolated:81, test_keys:97, test_limit_after_auth:130 |
| 11 (extra) limit inside the route body | counts only valid requests | IT::test_limit_after_auth:130; also unit/test_chat_route.py::test_http_errors red and test_frozen_database hangs |
| 12 (extra) user key without tenant | | IT::test_keys:102, test_limit_after_auth:130, UT::test_one_transaction |
| 13 (extra) `str(exc)` logged | | UT::test_fails_open:45 |
| 14 (extra) 429 raised inside `try` | | IT::test_user_limit:56, test_tenant_limit_isolated:81, test_keys:97 |
| 15 (extra) window never rolls | `minute = 0` | IT::test_user_limit:62, test_keys:102, test_limit_after_auth:130, UT::test_one_transaction |

No mutant survived a fresh Valkey.

## Checked and fine
Order table, real responses (Cognito env, `get_principal` overridden for the token cases; clock at second 59.999). "over" = user key preset to 6. No DB row added except where a turn should start.

| request | under limit | over limit | counted |
|---|---|---|---|
| bad body (extra field) | 422 | 429, Retry-After 1 | yes |
| no Idempotency-Key | 422 | 429 | yes |
| too long message (100000 chars) | 413 | 429 | yes |
| repeated key, same body | 200 stream | 429 | yes |
| repeated key, other body | 409 | 429 | yes |
| broken JSON | 422 | 422 | no |
| no token (the first five) | 401 | not applicable | no |
| no token, broken JSON | 422 | not applicable | no |

This matches research.md. Also:
- 20 concurrent posts of one user: exactly 6 pass (413 by design of the probe), 14 get 429.
- Silent Valkey (accepts, never answers): allowed after 52 ms, one `rate_limit_unavailable` with `error_type: TimeoutError`.
- `GET /v1/chat/{id}/events` while over the limit: 404, not limited.
- `ApiError` callers (store.py:270,281; pipeline.py:292,327; unit/test_chat_route.py:100) pass at most 4 positional arguments; the new last parameter changes nothing. Only catcher: chat.py:42.
- `build_app` override in unit/test_chat_route.py:40 is needed (no `app.state.valkey`); the real limit on the route is guarded by IT (mutant 10).
- Compose keys with no value, checked in a real container (`compose run migrate`, shares `x-backend-env`): unset -> variable absent, Settings 6 and 120, not an empty string; set 7 -> `7`, 120.
- `.env.example:150-152` and `docs/repo-layout.md:13` are right. Scope: all 12 files serve the ticket. No skip, xfail, `noqa` that hides a problem, or debug leftover (the one `type: ignore` is on the fake client in UT).
- Results in the copy: 29 passed (new tests, test_chat, chat route, rate limit settings); unit suite 980 passed, 1 failed (`test_check_no_litellm::test_real_repo_is_clean`, only because the copy had no `.git`; 5/5 pass after `git init`); test_service_gate 33 passed; tests/ci 72 OK.
- `ruff check`: passed. `ruff format --check`: 174 files already formatted. `mypy src/`: no issues in 52 files.
- Cleanup: compose project `rc-e2t14-review`, its volume and image removed; worktree `git status` clean.

## Not checked
- Full integration suite -> not run; only test_rate_limit.py and test_chat.py (the only other callers of `/v1/chat` over real services).
- `tests/compose/check_compose.sh` -> not run; fixed host ports and a second reviewer was working.
- model_lifecycle / fit_gate / check_no_litellm.sh commands of plan.md -> not run; the diff touches no model, gate or dependency.
- Live model or Cognito call -> none; fake model only.
