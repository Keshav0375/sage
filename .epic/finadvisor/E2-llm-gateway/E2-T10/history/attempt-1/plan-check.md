verdict: FAIL plan-missing-criterion

Checked against worktree HEAD 122d042 (= origin/master after `git fetch`, `git status` clean). Paths without a prefix are in the worktree.

| check | result | evidence (file:line or command) |
|---|---|---|
| AC1 key, TTL, cross-tenant, only `complete` | ok | plan edit 5: raw name `fa:ac:{A}:{key}`, `0 < ttl <= 86400`, hit for A before miss for B, `exists == 0` for failed/refused/interrupted; a shared or unscoped key fails these |
| AC2 hidden or superseded chunk | ok | `backend/tests/integration/test_answer_cache.py` `test_refetch_*` and `answer_cache.py` `refetch_cited_chunks` unchanged |
| AC3 closed port, bad JSON, clean log | ok | plan edit 2: propagating client error or any extra log field (exc_info included) fails the exact-key assert |
| AC4 table gone, round trip | ok | plan edit 6, `test_answer_cache_dropped_and_roundtrip` |
| AC5 `VALKEY_URL` default and `http://x` | ok | plan edit 7; `backend/tests/conftest.py:161-170` deletes ambient keys, so the default is really observed |
| AC6 healthy, two projects side by side | ok | plan edit 25: `valkey` in the health tuple, own `VALKEY_HOST_PORT` in both env files |
| AC6 port bound to 127.0.0.1 | **fail** | `tests/compose/check_compose.sh:62` greps `host_ip:` lines that are not 127.0.0.1. A port with no host IP has no `host_ip` line: `docker compose config` on `ports: ["36379:6379"]` printed none and the same pipeline did not fire. Plan edit 25 does not change `:62`, and the stray listener on 6379 does not see a publish on 36379. So `"${VALKEY_HOST_PORT:-6379}:6379"` passes the whole script |
| AC7 CI job, no skip, every job present | ok (CI run itself only on the PR) | plan edits 3, 4, 26; `require_service` `backend/tests/conftest.py:80-87` |
| `after merge` use | ok | none used beyond the PR's CI run |
| Own grep `answer_cache`/`AnswerCache` | ok | every hit planned; 0002 and 0003 migrations are history; `unit/test_answer_cache_key.py` uses only `cache_key`; `config.py:174` stays |
| Own grep `0005` and relative revisions | ok | `rls.py:3`, `check_image.sh:139-140`, `check_compose.sh:114,117`, `test_migrations.py:36` planned; `test_generations.py:399` needs none; no `-1` alembic downgrade in tests |
| Own grep service lists and counts | ok | `Makefile:26`, `test_service_gate.py:33,46,50,324,345`, compose, `ci-backend.yml`, README, docs planned; `CLAUDE.md` and the pyproject marker text are old or cosmetic; counts 7, 13, 22 match the removed and added cases |
| Callers of `get`/`put` | ok | only `integration/test_answer_cache.py`; no production caller |
| Paths and symbols exist or marked new | ok | `_enter_lifespan` in `test_lifespan.py:13`, `require_service`, `check_compose.sh` anchors, `worktree.py` `environment` |
| Risk: cached answer crosses tenants | ok | key name takes a required `tenant_id`; hash holds the tenant; raw key and B-miss tested; public-only citation gap recorded as Decision 1 (arch 04 4.13: tenant from the verified token) |
| Risk: Valkey error fails a turn or leaks | ok | `except Exception` in both calls, class name only; intentional `KeyError` outside `try` is the ticket's rule; lifespan does not connect; URL errors give a constant message |
| Risk: 0006 downgrade differs from 0005 | ok | SQL compared by reading with `0002_v3_schema.py:190-198` and `0003_roles_rls.py:25-34,76-97,216-233`; 0004 and 0005 do not touch the table; dump and owner/grant query in the new test |
| Change-together table | ok | setting, counts, dependency, table drop, env files applied; no new CI job |
| Arch match (key, TTL, 50 ms, readyz, drop) | ok | arch 04:105-110, arch 05:55,123 |
| Stale providers, rules, scope | ok | no Anthropic/Voyage/Ollama added; extras are tests and TLS hostname check, recorded |
| Prove-it commands | ok by existence, not run | `Makefile`, `tests/ci`, `check_compose.sh`, `scripts/check_no_litellm.sh`, `check_image.sh` |
| Project tests, migration, compose run | not checked | no code exists yet; research-check.md reports a scratch run, not repeated here |

## Fix
AC6: plan edit 25 must make `tests/compose/check_compose.sh` fail when the `valkey` port (or any published port) has no `127.0.0.1` host IP, not only a different one (for example, read `compose config --format json` and require `host_ip == "127.0.0.1"` on every entry of every service's `ports`, with `valkey` having at least one).
