# E2-T14 plan check (attempt 1)

verdict: PASS

Paths are relative to `context/.runtime/sde/worktrees/E2-T14/` (a58ae02, `git status` clean) unless absolute.

| check | result | evidence (file:line or command) |
|---|---|---|
| AC1 7th request 429 | ok | `IT::test_user_limit`; without the change the 7th post is 200, so red. New question stops a cache hit making "no gateway call" vacuous. `Retry-After` 45 = 60 - 15 from the fixed clock |
| AC2 tenant limit | ok | `IT::test_tenant_limit_isolated`; B's second post is 200 without the change, so red. "Other tenant 200" alone would be vacuous; it is not alone |
| AC3 keys, TTL, no tenant count | ok | `IT::test_keys`; values 3 and 1 go red if the tenant key is counted for a refused user |
| AC4 fail open and log | ok | `UT::test_fails_open`; exact list of log entries. Ran it on the plan's code block: passed |
| AC5 401, no key | ok | `IT::test_limit_after_auth`; "no new `fa:rl:` key" is vacuous alone (green without the change), the `valkey.get(user_key) == b"1"` half goes red. `tests/helpers/cognito.py:19` has `ENV`; `pipeline.py:97` `extra="forbid"` gives the 422 |
| AC6 defaults, 0 fails | ok | `test_rate_limit_settings`; `_env_example` at `tests/test_settings.py:177`; `_env` passes `gt` (`src/config.py:52-54`) |
| `after merge` use | ok | none used |
| `test_one_transaction` against valkey 6.2.0 | ok | installed `valkey-6.2.0` `asyncio/client.py:420` (`transaction=True`), `:1273` `is_transaction`, `:1276` `command_stack`, `:1410` appends `(args, options)`, `:1566` `execute`; `commands/core.py:1936` `INCRBY name amount`. Ran the planned test on the plan's code: passed; with `transaction=False`: red |
| guard count | ok | `test_rate_limit.py` plans 4 integration tests (user_limit, tenant_limit_isolated, keys, limit_after_auth) = `"integration/test_rate_limit.py": 4`; unit file has no marker (`tests/test_service_gate.py` `ADDED_INTEGRATION`) |
| paths and symbols | ok | `src/api/chat.py:41-42,65`; `src/errors.py:26-34`; `src/config.py:202`; `.env.example:149`; `docker-compose.yml:60`; `docs/repo-layout.md:12`; `tests/integration/test_chat.py` `running`, `error_of`, `counts`, `seed`; `tests/integration/conftest.py` `world`, `valkey`; `rate_limit.py` and both test files marked new |
| callers: `ApiError` | ok | `git grep ApiError`: `pipeline.py:292,327`, `store.py:270,281`, `test_chat_route.py:98` positional; caught only at `chat.py:41` |
| callers: `POST /v1/chat` | ok | `git grep v1/chat`: only `test_chat.py` and `unit/test_chat_route.py` post to the api route (others are OpenAI upstream paths); the unit app has the override planned. The "at most 6 posts per user" fact rests on the run in `research-check.md` (not rerun) |
| change-together table | ok | Settings keys: config, `.env.example`, compose; optional so no `.env.integration`/`conftest`; integration test: guard count; no dependency, table, job or top-level folder |
| arch match | ok | `06-interfaces-and-contracts.md:33` (6, 120, names, fail open, 429 + `Retry-After`); `04-components-and-responsibilities.md:106` (keys, INCR + EXPIRE, 2 min) |
| stale providers, sde:finadvisor-map rules | ok | no provider added; limits are config keys; log carries the class only; no transaction across a stream |
| scope | ok | only `POST /chat`; Out of scope list matches the ticket; `main.py` not changed, reason holds (`chat.py:41` answers `ApiError`) |
| prove-it commands | ok | Makefile targets, `scripts/check_no_litellm.sh`, `tests/compose/check_compose.sh`, `backend/scripts/{fit_gate,check_gate_committed}.py`, `src/model_lifecycle.py` exist; see note 1 |
| integration tests run | not checked | not rerun; `research-check.md` ran scratch versions of them (23 passed with `test_chat.py`) |

## Fix
None.

## Notes (not blocking)
1. `W='python3 -I ...'; $W -- ...` does not word-split in zsh (the shell here). Run the commands with the prefix written out, or `${=W}`.
