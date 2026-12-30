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
