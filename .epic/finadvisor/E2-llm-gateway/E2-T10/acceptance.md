verdict: PASS
sha: 6ec3af414df7c32c040329527408c15b525f5c08

All commands were run through `worktree.py run E2-T10` at this sha.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. Tenant key, TTL, same answer back, tenant B gets None, incomplete turns write nothing | met | `make test-integration` (slot integration, real Valkey and Postgres): 126 passed, 0 skipped. `test_put_sets_tenant_key_and_ttl`, `test_cross_tenant_miss` and `test_incomplete_turns_not_cached` PASSED. They assert a TTL above 0 and at most 86400 on the tenant key, the same answer, citations and document ids, None for tenant B with A's hash, and no key for failed, refused and interrupted |
| 2. Hidden or superseded chunk gives None | met | Same run: `test_refetch_misses_a_chunk_hidden_by_rls[tier]`, `[jurisdiction]` and `test_refetch_misses_a_superseded_chunk` PASSED, as a real `fa_app` login |
| 3. Closed port or bad JSON: get None, put raises nothing, log holds no key or answer | met | `test_down_is_a_miss` PASSED (bad values include `{not json`). Own script against a closed port printed get None and put None, then the log below; no key, question, answer or password sentinel in it |
| 4. `answer_cache` gone at head; upgrade, downgrade base, upgrade succeeds | met | `tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip` PASSED on real Postgres: upgrade 0005, upgrade head (table absent), downgrade 0005 (dump, owner and grants equal), downgrade base, upgrade head (table absent, version 0006) |
| 5. `VALKEY_URL` default; `http://x` fails at boot without showing a password | met | `tests/test_settings.py::test_valkey_url` PASSED (asserts the default, rejects `http://x` with and without a password, password absent from the error) |
| 6. `check_compose.sh` passes | met | slot compose, `COMPOSE_FILE=docker-compose.yml`: exit 0. `ok: host ports bound to 127.0.0.1`, `ok: postgres, kafka, valkey, api healthy`, `ok: alembic 0006`, `ok: second project ran side by side` |
| 7a. `test_every_job_is_present` passes; the integration run has no skip | met | CI script tests: 67 ran, OK (`test_every_job_is_present` and `test_valkey_image_is_digest_pinned_and_matches_compose` ok). Local integration run: 126 passed, 0 skipped |
| 7b. GitHub job `backend-integration` passes with the `valkey` service | after merge | Not seen. It is proven only by the PR's CI, which `ship.py` waits for before the merge. The service, `VALKEY_URL` and `REQUIRE_SERVICES=1` are in `.github/workflows/ci-backend.yml` |

Captured log for criterion 3:

```
[{'operation': 'get', 'error_type': 'ConnectionError', 'event': 'valkey_error', 'log_level': 'warning'},
 {'operation': 'put', 'error_type': 'ConnectionError', 'event': 'valkey_error', 'log_level': 'warning'}]
```

Other checks: worktree clean; `make test-unit` 596 passed; the diff (31 files) is ticket work only; the only credential-like strings added are test placeholders; no new skip or xfail; no TODO or FIXME; no Claude attribution in the two commits.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- PR CI: `backend-integration` must pass with the `valkey` service.
- E8-T12 or earlier: refuse a query string or fragment in `VALKEY_URL` (review.md notes).
- E2-T11 and E2-T14: `follow-ups/E2-T10-notes-for-T11-and-T14.md`.
- UNVERIFIED: TLS and authentication against a real ElastiCache.
- `check_image.sh` is red on the base too (`follow-ups/E2-T10-check-image-red-on-master.md`); not run here and not a gate.
