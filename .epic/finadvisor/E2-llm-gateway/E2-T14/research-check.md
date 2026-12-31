# E2-T14 research check (attempt 1)

verdict: PASS

A planner can write the smallest correct diff from `research.md` alone. No blocking findings.

## How it was checked

The worktree (`a58ae02`) was exported with `git archive` to a scratch directory, and the research's
"Files to change" were built there with a throwaway version of the four integration tests and the
unit test. fastapi 0.168.1 and valkey 6.2.0 came from `poetry install` of the lock file. Postgres
(pgvector 0.8.5-pg17) and Valkey 8.1.13 ran in throwaway containers, now stopped. The worktree is
unchanged (`git status` empty).

## Checks

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-6 each have a code fact, a file and a test | ok | Tests table rows 1-6; files 1-8. Scratch tests for 1, 2, 3, 5 and 4 passed as designed. 6 is `gt=0` in `config.py` (file 4), test as `test_settings.py:92-106`; its test was not written here |
| Order: JSON decode, get_principal, limit, header/body 422, route | ok, by a run on fastapi 0.168.1 | ok: `auth, limit, route` 200. Bad field and no header: `auth, limit` 422. Broken JSON: no dependency, 422. Surrogate: counted, 422. So the research's "Unverified" line about 0.168.1 is closed |
| No integration test goes over 6 posts of one user | ok | `grep -rnE "/v1/chat"` over `backend/tests`, `tests`, `src`: only `test_chat.py` and `unit/test_chat_route.py` post to the route (`tests/kong` hits are stub OpenAI paths). Counted per test: max 6 (`test_no_cache_write`, clean + 5 turns). With the limit on, `test_chat.py` + new file: 23 passed |
| All 3 tests of `unit/test_chat_route.py` need the override | ok | With the override removed: `test_http_errors` 503 != 413, `test_stream_headers` 503 != 200 (`AttributeError`), `test_frozen_database` hangs (killed at 60 s) |
| Only one guard count changes | ok | With only the `test_service_gate.py` line: full `pytest` 1130 passed, 1 skipped, 2 deselected, 1 failed (`test_check_no_litellm`, only because the export has no `.git`); `tests/ci` 72 OK; `mypy src/` clean; ruff on `src` clean apart from one long line in the throwaway edit. `test_import_rules` passes. `tests/compose/check_compose.sh` not run |
| 50 ms per operation, 0 retries | ok | `cache/valkey.py:11-30`; silent server: `TimeoutError` at 52 ms |
| MULTI by default | ok | valkey 6.2.0 `asyncio/client.py:419-421` `transaction: bool = True` |
| Which errors are `ValkeyError` | ok | `exceptions.py`: Connection, Timeout, Response (and subclasses) derive from it. Refused port and unknown host: `ConnectionError`; silent: `TimeoutError` |
| Slow-Valkey worst case 550-650 ms | not measured | marked as read from code; the plan does not depend on it |
| `ApiError` positional callers, `error_response` headers | ok | `git grep "ApiError("`: `pipeline.py:292,327`, `store.py:270,281`, `test_chat_route.py:98`; `envelope.py:9-22` takes `headers` |
| Arch quotes | ok | 06:33, 04:106, 12:33, ADR-064 (`decision-logs.md:409`), none superseded |
| Earlier decisions | ok | E2-T10 note and `execution.md:104` say catch `ValkeyError`; research decision 4 catches `Exception` (a superset) and says why |

## Notes for the planner (not blocking)

- Ticket names `main.py` and "raise the limit in existing tests"; neither is needed (verified above).
- The ticket's `x-backend-env` line reads `KEY=6`; the research passes the key with no value, the
  compose convention for optional keys (`docker-compose.yml` "Optional Settings keys").
- 06:33 also allows 120 per user in a demo environment for the quality run; the env key covers it.
- A non-UTF-8 body gives 422 before any dependency (FastAPI 400, mapped by `ChatRoute`), so it is
  not counted, like broken JSON.
- `capture_logs` in `test_chat.py:371` does not list `api.rate_limit`; only matters if an
  integration test asserts that log line.

## Missing

Nothing.
