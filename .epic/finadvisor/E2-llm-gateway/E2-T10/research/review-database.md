verdict: PASS
sha: 6ec3af414df7c32c040329527408c15b525f5c08

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/migrations/versions/0006_drop_answer_cache.py:22 | `DROP TABLE answer_cache` also takes `AccessExclusiveLock` on `tenants` (the foreign key goes with it); no `lock_timeout` | as superuser, `BEGIN; DROP TABLE answer_cache;` then `pg_locks` showed `('tenants','AccessExclusiveLock')`. A long transaction that reads `tenants` would make the migrate job wait, with later `tenants` readers queued behind it. Instant otherwise | none needed for this ticket |

No blocker, no fix.

## Checked and fine

Probes ran on my own `pgvector/pgvector:0.8.5-pg17` container, with 4 `tenants` rows (A, B, public, eval) and 4 `answer_cache` rows before each upgrade.

Round trip 0005 -> 0006 -> 0005, my own catalog queries (columns with order, type, not null, default, collation, storage, compression; constraints with names and definitions; indexes; relkind, persistence, owner, relrowsecurity, relforcerowsecurity, reloptions, replica identity, toast persistence; every `pg_policies` field; table and column grants with grantor and grant option; RI triggers), plus `pg_dump --schema-only` of the whole database with owners and privileges. Output quoted:

```
--- superuser: rev before ['0005']
rev after up ['0006'] answer_cache gone: True
rev after down ['0005']
DIFF superuser catalog of answer_cache: 0 diff lines (35 vs 35 compared)
DIFF superuser full pg_dump schema with owners and privileges: 0 diff lines (1864 vs 1864 compared)
--- fa_owner (jobs migrate up): rev before ['0005']
rev after up ['0006'] answer_cache gone: True
rev after down ['0005']
DIFF fa_owner (jobs migrate up) catalog of answer_cache: 0 diff lines (35 vs 35 compared)
DIFF fa_owner (jobs migrate up) full pg_dump schema with owners and privileges: 0 diff lines (1864 vs 1864 compared)
--- non-superuser member of fa_owner: rev before ['0005']
rev after up ['0006'] answer_cache gone: True
rev after down ['0005']
DIFF non-superuser member of fa_owner catalog of answer_cache: 0 diff lines (35 vs 35 compared)
DIFF non-superuser member of fa_owner full pg_dump schema with owners and privileges: 0 diff lines (1864 vs 1864 compared)
```
The fa_owner upgrade used `python -m src.entrypoint jobs migrate`; its downgrade used `alembic downgrade 0005` as fa_owner.

Rebuilt catalog (same before and after): `relpersistence u`, owner `fa_owner`, rls `True`, force `True`; `answer_cache_pkey PRIMARY KEY (tenant_id, cache_key)`; `answer_cache_tenant_id_fkey FOREIGN KEY (tenant_id) REFERENCES tenants(id)`; four policies `_app`, `_eval`, `_eval_pin` (RESTRICTIVE), `_worker`; grants by grantor `fa_owner`: fa_app INSERT/SELECT/UPDATE, fa_eval SELECT, fa_worker DELETE plus column SELECT on tenant_id, cache_key, source_document_ids, expires_at.

Isolation at 0005 after the fa_owner round trip, each role logged in with its own password:

| role, `app.tenant_id` | SQL (table `answer_cache`) | result |
|---|---|---|
| fa_app, B | `SELECT tenant_id, answer` | only B's row |
| fa_app, B | `SELECT answer WHERE tenant_id=A` | `[]` |
| fa_app, B | `UPDATE SET answer='x' WHERE tenant_id=A` | `UPDATE 0` |
| fa_app, B | `INSERT (A,'n1',...)`, and `INSERT (A,'k',...) ON CONFLICT DO UPDATE` | 42501 row-level security |
| fa_app, B | `UPDATE SET tenant_id=A, cache_key='moved' WHERE tenant_id=B` | 42501 row-level security |
| fa_app, B | `DELETE WHERE tenant_id=A` | 42501 permission denied |
| fa_app, A | `INSERT (public,'n2',...)` | 42501 row-level security |
| fa_app, A | `UPDATE SET answer='x' WHERE tenant_id=public` | `UPDATE 0` |
| fa_app, A | `UPDATE SET tenant_id=public ... WHERE tenant_id=A` | 42501 row-level security |
| fa_app, public | `INSERT (public,'n3',...)`, `UPDATE ... WHERE tenant_id=public` | 42501 row-level security |
| fa_app, public | `DELETE WHERE tenant_id=public` | 42501 permission denied |
| fa_app, unset | `SELECT answer` | 42704 unrecognized parameter app.tenant_id |
| fa_app, A | own `UPDATE`, own `INSERT` | `UPDATE 1`, `INSERT 0 1` |
| fa_eval, A / eval | `SELECT answer` | `[]` / only eval's row |
| fa_worker, A | `SELECT answer`, `SELECT citations`, `INSERT` | 42501 permission denied |
| fa_worker, A | `DELETE WHERE tenant_id=B` / `WHERE cache_key='k'` | `DELETE 0` / `DELETE 1` (own only) |

Superuser read afterwards: B, public and eval rows unchanged.

Start check, head and revisions:
```
assert_role_safe [new code] fa_app at ['0005']: PASS
assert_role_safe [old code 122d042] fa_app at ['0005']: PASS      (the rollback path works)
upgrade head -> ['0006']
assert_role_safe [new code] fa_app at ['0006']: PASS
assert_role_safe [old code 122d042] fa_app at ['0006']: UnsafeRoleError missing policies: answer_cache.* (decided, D6/research line)
alembic heads: 0006 (head)
downgrade 0005 -> ['0005']
downgrade 0004 -> ['0004']
downgrade 0003 -> ['0003']
downgrade 0002 -> ['0002']
downgrade 0001 -> ['0001']
downgrade base -> []
upgrade head -> ['0006']
downgrade base -> []
upgrade head -> ['0006']
DIFF schema at 0001, never-0006 vs via-0006: 0 diff lines (256 vs 256 compared)
```
The step-by-step downgrade ran on the round-tripped database with rows present (0006 is the step `downgrade 0005`).

Tests (`make test-integration`, own compose project `sde-e2-t10-dbrev`, `-rs`, on test_migrations, test_leak_matrix, test_rls_roles, test_v3_schema, test_generations, test_answer_cache): `93 passed in 68.53s (0:01:08)`, 0 skipped.

Removed lines do not weaken other tables:
- `rls.py`: only the `answer_cache` entry left `_POLICY_SUFFIXES`; `_TABLES_SQL` still requires forced RLS on every public table, and the exact-policy-set test passes.
- `rls_support.py`, `test_v3_schema.py`, `test_leak_matrix.py`, `test_rls_roles.py`: every removed entry is `answer_cache`. `assert "chunks" in tables or "answer_cache" in tables` became `assert "chunks" in tables`, which is stricter. The removed `test_worker_cannot_read_answer` covered only this table. The grant list is still compared for equality.
- The unlogged-table assertion became `== []`, correct at head.
- `check_compose.sh` diff (read, not run): adds valkey and tightens the host-port check.
- The ticket's `test_answer_cache_dropped_and_roundtrip` compares against a real 0005 built by 0002 and 0003. It does not compare grantor or grant option; my queries did, with no difference.

Cleanup: the probe container (`--rm`, stopped) and the `sde-e2-t10-dbrev` containers, volumes and network are gone; the probe databases went with the container. Worktree `git status` is clean.

## Not checked

- `test_database_errors_do_not_hold_bound_values` was rewritten to use its own SELECT; it passes, but I did not mutate `hide_parameters` to show it still fails (that would edit the code).
- `check_compose.sh` and `check_image.sh`: not run, outside the migration lens.
- A real RDS admin: approximated by a non-superuser CREATEROLE role that is a member of fa_owner.
- A compose project `sde-e2-t10-it` was still up at the end; it belongs to another process (`factory/sde/scripts/worktree.py run E2-T10 ... make test-integration`), so I left it. My first test run used the same default project name, they collided (2 failed, 18 errors, connection refused), and I reran under my own name. That other run may have failed for the same reason and should not be read as a code failure without a rerun.
