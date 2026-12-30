verdict: PASS
sha: 6ec3af414df7c32c040329527408c15b525f5c08

No blocker and no fix. All rows below are notes; none fails the ticket.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (E2-T11) | backend/src/cache/answer_cache.py:145-152 | `_chunk_ids` and `json.dumps` run outside the `try`, so `put` raises for input it cannot store (not a Valkey failure; the ticket requires the missing-`chunk_id` raise, and the Postgres version raised too) | `chunk_id` as a `uuid.UUID` object -> AttributeError; a date or set in a citation -> TypeError; no `chunk_id` -> KeyError. The turn fails if the caller does not guard it | none here. T11 passes JSON-safe citations (`model_dump(mode="json")`) |
| note (E2-T11) | backend/src/cache/valkey.py:13-30 | on the client with `socket_timeout_s=15`, XREAD works only if BLOCK is shorter than the socket timeout | measured on a real Valkey with timeout 0.5 s: BLOCK 200 ms returns `[]`; BLOCK 500, 1000 and 0 raise TimeoutError. So `BLOCK 15000` with 15 s raises instead of returning empty | none here. T11 uses BLOCK below 15000 (for example 10000-14000) or a larger socket timeout |
| note | backend/src/config.py:257-268 | a query string in `VALKEY_URL` overrides the client arguments; the validator accepts it (only `.env.example:49-50` warns) | `redis://h:6379/0?socket_timeout=9&max_connections=1` gave socket_timeout 9.0 (asked: 15) and pool max 1, so the 50 ms limit is gone | one line, if wanted: also refuse `parts.query` |
| note | backend/pyproject.toml:71, CLAUDE.md:77,105 | still say "Postgres, Kafka" and "postgres, kafka, migrate, api" | stale text only | add Valkey (CLAUDE.md is already known to be old) |

## Acceptance criteria

| # | code | test | result |
|---|---|---|---|
| 1 | answer_cache.py:104-156 (`get`, `put`), key in `_name`, status guard | integration/test_answer_cache.py:112 `::test_put_sets_tenant_key_and_ttl`, :155 `::test_cross_tenant_miss`, :143 `::test_incomplete_turns_not_cached` | met |
| 2 | answer_cache.py:159 `refetch_cited_chunks` (unchanged) | same file :244 `::test_refetch_misses_a_chunk_hidden_by_rls`, :270 `::test_refetch_misses_a_superseded_chunk` | met |
| 3 | answer_cache.py:104-156, `except Exception`, logs operation and class only | unit/test_answer_cache_valkey.py:63 `::test_down_is_a_miss` (also :95, :112) | met |
| 4 | migrations/versions/0006_drop_answer_cache.py | test_migrations.py:319 `::test_answer_cache_dropped_and_roundtrip` | met |
| 5 | config.py:176, :259 | test_settings.py:294 `::test_valkey_url` | met |
| 6 | docker-compose.yml:122-132, :163; tests/compose/check_compose.sh | `check_compose.sh` run here, exit 0: valkey healthy, ports on 127.0.0.1, second project side by side, down leaves nothing | met |
| 7 | .github/workflows/ci-backend.yml service `valkey`, job env `VALKEY_URL` | tests/ci `::test_every_job_is_present` passes; local `make test-integration` 126 passed, 0 skipped | met locally; the green GitHub job is CI only |

## Failure paths of get and put (run against the built client; fake TCP server or real Valkey 8.1.13)

| case | get | put | old Postgres version |
|---|---|---|---|
| refused; DNS failure | None, ConnectionError | returns, ConnectionError | raised, turn's transaction lost |
| server never replies; reply trickles | None after 52-53 ms, TimeoutError | returns, TimeoutError | bounded by statement timeout, raised |
| error reply (LOADING, bad AUTH, bad db, WRONGTYPE, OOM) | None, logged (under OOM `get` still hits) | returns, logged (WRONGTYPE: SET overwrites) | raised |
| closed mid-reply; garbage reply | None, ConnectionError / InvalidResponse | returns, same | raised |
| server killed the pooled connection | reconnects, hit, no log | works, no log | pool dependent |
| bad JSON: empty, `null`, `[]`, 100000 `[` | None, ValidationError | n/a | jsonb column made this impossible |
| wrong shape: missing fields; `chunk_id` "zz", null, 5, absent | None, ValidationError / ValueError / TypeError / KeyError | n/a | raised |
| citation without `chunk_id` | miss | raises KeyError, writes nothing (ticket) | same |
| values `json.dumps` refuses | n/a | raises TypeError (note 1) | same |
| NaN; lone surrogate | surrogate entry reads as a miss | both stored | jsonb rejected both and raised |
| task cancelled during the call (hung server; 40 cancel points on a real server) | CancelledError propagates, no desync of the next reply, 0 connections left in use | same | CancelledError propagated |

## Break-the-feature runs (scratch copy, real Valkey and Postgres)

Baseline 21 passed. Each change below turned its test red:

| change | red test |
|---|---|
| status guard removed | test_incomplete_turns_not_cached |
| tenant dropped from the key | test_cross_tenant_miss, test_put_sets_tenant_key_and_ttl |
| no TTL on SET | test_put_sets_tenant_key_and_ttl |
| `except ValkeyError` only | test_down_is_a_miss |
| error text logged | test_down_is_a_miss |
| socket timeout 5 s | test_silent_server_is_a_miss |
| TLS hostname check removed | test_build_valkey_options |
| `aclose` removed from lifespan | test_lifespan_puts_one_valkey_client_on_state_and_closes_it |
| `OWNER TO fa_owner` removed from downgrade | test_answer_cache_dropped_and_roundtrip |
| validator scheme check removed | test_valkey_url |

## `git grep -n answer_cache` (every hit)

| hit | state |
|---|---|
| migrations/0002:190,292; 0003:61,80,82,87,88,216,226 | right: history |
| migrations/0006 | right: drop and downgrade |
| config.py:174 and tests `answer_cache_ttl_s` (test_answer_cache.py:118, test_answer_cache_key.py:75) | right: the TTL setting stays |
| src/cache/answer_cache.py module; imports in test_answer_cache.py:20, test_answer_cache_key.py:12, test_answer_cache_valkey.py | right: module name |
| db/rls.py:4 | right: docstring records the drop |
| test_migrations.py:306-321; test_service_gate.py:33,46 | right: the new roundtrip test and counts |

## Grep for the old head `0005` (`git grep -nw 0005`)

| hit | state |
|---|---|
| migrations/0005 (:3, :14); migrations/0006 (:4, :7, :16) | right: the revision itself and `down_revision` |
| db/rls.py:3 | right: history in docstring |
| test_migrations.py:322,328 | right: upgrade and downgrade target of the new test |

No stale head pin. check_compose.sh, check_image.sh and `HEAD` are at 0006.

## Commands

All through `worktree.py run E2-T10 --`. Last lines:

| command | last line |
|---|---|
| `make test-unit` | `596 passed, 126 deselected, 6 warnings in 18.25s` |
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `112 files already formatted` |
| `mypy src/` | `Success: no issues found in 33 source files` |
| `python3 -m unittest discover -s tests/ci` | `Ran 67 tests in 3.492s` / `OK` |
| `--slot integration` `make test-integration` | `126 passed, 596 deselected in 102.07s` |
| `--slot compose` `check_compose.sh` | `ok: down -v left no containers or volumes` (exit 0) |

## Reuse by E2-T11 and E2-T14

E2-T11 can:
- use `app.state.valkey` for XADD, EXPIRE and every non-blocking call (50 ms, fails fast).
- build a second client with `build_valkey(settings, socket_timeout_s=15)` for the blocking XREAD, as its ticket says.

E2-T11 cannot, or must take care:
- it cannot run a blocking XREAD on `app.state.valkey` (50 ms socket timeout).
- it must keep BLOCK below the socket timeout (note 2), add the second client to the lifespan and `aclose()` it.
- it gets bytes back (`decode_responses` is off).
- it must catch errors itself; the client raises, only the cache functions swallow.

E2-T14 can:
- INCR + EXPIRE in `pipeline(transaction=True)` on `app.state.valkey` (returned `[1, True]`).
- catch `ValkeyError` to fail open: a down server raised ConnectionError, a `ValkeyError` subclass.

E2-T14 must take care:
- no retries, so each hung call costs up to 50 ms per socket operation before fail-open.
- pipeline error messages can quote the key; log the class only.

Both: the pool is unbounded (2^31), so a hung server is limited by the timeouts, not by the pool.

## Checked and fine

- Lockfile: the diff adds only `valkey` 6.2.0; `poetry check --lock` printed only the pyproject deprecation warnings visible in its tail.
- `tenant_id` is a required argument; no caller exists yet, so none passes it from a request body.
- `/readyz` unchanged; no connect or ping at boot; compose `api` waits only for `service_started`.
- No `skip`, `xfail` or new `noqa`; the two removed tests (database-clock expiry, `fa_worker` cannot read `answer`) concern the dropped table.
- Worktree clean after all runs; the two throwaway containers were stopped.

## Not checked

- The GitHub `backend-integration` job: CI only.
- TLS and RBAC against a real ElastiCache, and whether 50 ms covers a cold TLS connect there: no AWS.
- `backend/tests/docker/check_image.sh`: not a gate for this ticket (decision.md, red on base).
- pip-audit and image scan of the new dependency and image: not run.
