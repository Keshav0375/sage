verdict: PASS

Method: a scratch copy of the worktree (HEAD 122d042) with the code, SQL and YAML blocks of research.md applied as written, and the tests built from its Tests table. Run against throwaway Postgres 17 and the pinned Valkey image. The worktree was not changed (`git status` empty). Containers and images of this check were removed.

| claim or check | result | evidence |
|---|---|---|
| AC1 tenant key, TTL, cross-tenant, only `complete` | covered | research lines 11, 125-157, 270-272; `answer_cache.py:99-142`; the three named tests pass on real Valkey |
| AC2 hidden or superseded chunk | covered | research line 12, 273; `answer_cache.py:145-158`; named tests unchanged and pass |
| AC3 closed port, bad JSON, clean log | covered | line 274; `test_down_is_a_miss` passes: 7 `valkey_error` entries with operation and class only |
| AC4 table gone, round trip | covered | lines 163-194, 276; `test_answer_cache_dropped_and_roundtrip` passes |
| AC5 `VALKEY_URL` default, `http://x`, no password | covered | lines 86-103, 277; `test_valkey_url` passes; no error text holds the password (`/`, unencoded, userinfo on http) |
| AC6 `check_compose.sh` | covered | items 9-10; edited script run, exit 0: valkey healthy, 127.0.0.1, alembic 0006, two projects |
| AC7 CI job, no skip, `test_every_job_is_present` | covered | items 11, 25; `tests/ci` 67 OK; `make test-integration` 126 passed, 0 skipped. CI itself only on the PR |
| Grep: answer_cache, 0005, HEAD, valkey, redis, `_HOST_PORT`, KAFKA_BOOTSTRAP | no missed place | every hit is in research.md or needs no change; `CLAUDE.md:105` is old text |
| Counts 7, 13, 22 (29, 6, 16 unchanged) | correct | `test_service_gate.py` collection test passes with them; unit suite 595 passed |
| Head on origin/master | `0005` | fetched, 122d042; no remote branch has a 0006 |
| Downgrade SQL against 0002 and 0003 | exact | catalog dump before and after is identical: UNLOGGED, owner, RLS and FORCE, relacl, attacl, 6 columns, PK, FK, index, 4 policies with quals. `pg_dump` and owner/grant query equal too |
| Non-superuser downgrade (fa_owner, CREATEROLE owner) | passes | existing `test_rls_roles.py` cases pass with 0006 |
| Catalog query and hide_parameters query | work | second one fails as it should with `hide_parameters=False` |
| mypy strict on build_valkey, get, put, validator | passes | `mypy src/`: 33 files, no issue |
| Closed port, silent server, bad value | as stated | ConnectionError; TimeoutError in 0.1 s for get and put; ValidationError, AttributeError, KeyError, all misses |
| valkey 6.2.0 table | holds | timeout 5 `asyncio/connection.py:145`; connect `:789`; hostname check off `:828`, `:928`; retry 0 `:207`; URL query overrides `_parsers/url_parser.py`; TypeError for the TLS kwarg on redis://; reconnects after aclose |
| valkey-py stdlib logging (research: "not read") | answered: no keys or URLs on the default path | only logger is `push_response` (`_parsers/resp3.py:21,152`), DEBUG, RESP3 only; default protocol is 2 |
| Poetry lock | works | lock adds only valkey; `poetry check --lock` with 2.1.2 exits 0 in backend and root; OSV lists no advisory |
| Image digest | correct | registry index `sha256:082126f4...d6b1`, includes linux/arm64 |
| Arch quotes, ADR-058, D6 | correct | 04:97,105,109,110,114; 12:139; 08:127,197; 05:55,123; decision-logs:185,375,521; 15:58,67; 04 v2 "superseded" note does not cover 4.13 |
| Not checked | no plan impact | 8.1.13 release notes, ElastiCache version list, the 169 ms and 12,000-call probe figures, real TLS |

Notes for the planner and editor (none blocks the plan):
- `ruff check .` fails on the blocks as they land (E501, `ruff format` does not fix it): four long SQL lines in `0006` when written as one-line `op.execute("""...`, the `tls` line in `cache/valkey.py` (102), and `test_service_gate.py:324` after tightening it. Wrap them.
- Line 280: `tests/test_lifespan.py` is `backend/tests/test_lifespan.py`. The root `tests/` has no such file.
- `.env.example`: the ticket names `VALKEY_URL` as a key. Write it uncommented; settings and service-gate tests pass that way (102 passed).
- Relock with Poetry 2.1.2 (CI and Dockerfile). The local 2.5.1 also rewrites the header and constraint spellings.
- Root `poetry.lock` lists the backend's dependencies and is already stale (no boto3, httpx). No change needed.

## Missing
none
