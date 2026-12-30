## Tests written
sha: 0a31291 (worktree E2-T10; plan.md edits 2 to 14; git status clean; no product code touched)

Run on 2026-12-30. `valkey` is not yet a dependency and `VALKEY_URL` is not yet exported by Make, so the
integration run used a throwaway container of the plan's image (removed afterwards) with `VALKEY_URL` set by hand:
`make test-integration PYTEST='poetry run pytest --continue-on-collection-errors'` -> 8 failed, 112 passed, 7 errors
(the errors: 6 cache tests plus the collection error of the unit file).

| test (paths under backend/) | criterion | failure seen |
|---|---|---|
| tests/unit/test_answer_cache_valkey.py::test_down_is_a_miss | 3 (also: non-ValkeyError quoting key, answer, password) | collection: `ModuleNotFoundError: No module named 'src.cache.valkey'` |
| same file ::test_silent_server_is_a_miss | 3, arch 04 4.13 timeout | same collection error |
| same file ::test_build_valkey_options | ticket "Client" | same collection error |
| tests/integration/test_answer_cache.py::test_put_sets_tenant_key_and_ttl | 1 | setup: `No module named 'valkey'` |
| ::test_cross_tenant_miss (also: B's put does not replace A's) | 1 | same |
| ::test_incomplete_turns_not_cached | 1 | same |
| ::test_miss_after_new_version, ::test_put_replaces_the_entry, ::test_put_refuses_citations_without_a_chunk_id (ported) | 1 | same |
| tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip | 4 (owner and grants compared after downgrade) | `assert [False] == [True]`: table still there at head |
| tests/test_settings.py::test_valkey_url | 5 | `'Settings' object has no attribute 'valkey_url'` |
| tests/test_lifespan.py::test_lifespan_puts_one_valkey_client_on_state_and_closes_it | ticket "Lifespan" | `src.main` has no attribute `build_valkey` |
| tests/ci/test_ci_workflow.py::test_valkey_image_is_digest_pinned_and_matches_compose (repo root) | 7 | `0 != 1`: no valkey image in compose |

Updated guards, red until the product edits land:
- HEAD 0006 (test_migrations, test_rls_roles, test_v3_schema): `['0005'] == ['0006']`, `Can't locate revision '0006'`.
- test_rls_roles::test_grants_are_exact: extra `answer_cache` grants.
- test_service_gate::test_make_deps_up_starts_postgres_kafka_and_migrate: no `valkey` in `up`.
- test_service_gate, three selection tests: their child pytest hits the unit file's collection error. Collected
  counts with that file ignored already match (cache 13, rls_roles 22, migrations 7).

Criterion 2 tests are unchanged.

Not run or not proven:
- The bodies of the Valkey unit and cache integration tests have never executed (imports fail first).
- `tests/compose/check_compose.sh` (criterion 6, edit 25, not in this stage); the GitHub CI job (criterion 7).
- ruff check and format --check pass on all changed files under backend/. `tests/ci/test_ci_workflow.py`, linted with
  the backend config, has 4 E501 and a format diff, all on lines already at HEAD; the added lines are clean.

## Attempt 1
sha: 6ec3af4 (on top of the tests 0a31291; worktree clean)

Edits (plan edits 1 and 15 to 28, all done)
- `valkey = "6.2.0"`; `poetry.lock` relocked with Poetry 2.1.2 (diff adds only `valkey` and the content hash; header unchanged).
- New `backend/src/cache/valkey.py` and `backend/migrations/versions/0006_drop_answer_cache.py` (head on origin/master was still 0005).
- `cache/answer_cache.py` moved to Valkey; `config.py` `VALKEY_URL`; `main.py` lifespan client; `db/rls.py` drops the table.
- compose, Makefile, `ci-backend.yml`, `.env.example`, `.env.integration`, `check_compose.sh`, `check_image.sh` (head 0006), README, `docs/ci.md`, `docs/repo-layout.md`.
- No test body was changed: all of the test-writer's tests passed as committed.

Commands (from `/Users/keshav/Projects/sage`, through `worktree.py run E2-T10`)

| command | result |
|---|---|
| `poetry lock && poetry check --lock` (2.1.2), `poetry install --with dev` | ok, installs valkey 6.2.0 only |
| targeted `pytest -q` (5 files of the plan) | 113 passed |
| `ruff check . && ruff format --check . && mypy src/` | All checks passed; 112 files formatted; no issues in 33 files |
| `make test-unit` | 596 passed, 126 deselected |
| `--slot integration -- make test-integration` | 126 passed, 596 deselected, 0 skipped |
| `python3 -m unittest discover -s tests/ci` | Ran 67 tests, OK |
| `model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | rc 0 |
| `scripts/check_no_litellm.sh` | rc 0 |
| `--slot compose -- check_compose.sh` | rc 0: valkey healthy, ports on 127.0.0.1, alembic 0006, second project side by side |
| `backend/tests/docker/check_image.sh` | **rc 1, not met**: 10 failed, 548 passed, 102 skipped, 31 errors in the dev-image pytest step |
| same script on an export of base 122d042 | rc 1: 10 failed, 543 passed, 103 skipped, 31 errors; the FAILED/ERROR names are identical (diff empty) |
| scratchpad copy of `check_image.sh` with only the pytest step removed, on the worktree backend | rc 0: all 8 other checks ok, incl. `jobs migrate` twice at revision 0006 |

Findings
- `check_image.sh` is red on the base, so not from this ticket. It is not run by CI. Causes: the dev image has no `make`
  and no Makefile or `.env.integration` (9 `test_service_gate.py` tests), and the `new_database` fixture in
  `tests/test_migrations.py` asserts a database instead of using `require_service` (test_generations, and the errors in
  the database suites). Not fixed here: the make tests need a new image package (not named by plan or arch) or softer
  assertions. Needs its own ticket.
- `valkey` 6.2.0 connection reprs hold only host, port and db; `aclose` on a `from_url` client closes its pool.

Decisions
- None beyond the plan. UNVERIFIED: the GitHub `backend-integration` job with `tag@sha256` (only the PR run proves it);
  `rediss://` against a real ElastiCache.
