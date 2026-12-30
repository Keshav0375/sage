# E2-T8 The migration to embedding generation 2: exact upgrade, downgrade, broken pins and tests

`W` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T8`. Nothing was executed (no shell): SQL and test changes are read from code and docs.

## Answer

New file `backend/migrations/versions/0008_openai_embed_generation.py`, `revision = "0008"`, `down_revision = "0007"`. Plain `op.execute`, one statement per call, style of 0007. No new grant or policy, so `rls.py` is untouched.

### Upgrade, in order

```sql
-- 1. chunks first: SHARE lock only, and taken before tenants (lock order)
CREATE INDEX chunks_embedding_gen2_hnsw ON chunks
  USING hnsw (embedding halfvec_cosine_ops) WITH (m = 16, ef_construction = 64)
  WHERE kind = 'child' AND embed_gen = 2;
-- 2. lift
ALTER TABLE embedding_generations NO FORCE ROW LEVEL SECURITY;
ALTER TABLE tenants NO FORCE ROW LEVEL SECURITY;
-- 3. row first (both FKs need it), then pointers and default
INSERT INTO embedding_generations (gen, model_id, dim, status)
  VALUES (2, 'text-embedding-3-small', 1024, 'active');
UPDATE tenants SET active_embed_gen = 2;
ALTER TABLE tenants ALTER COLUMN active_embed_gen SET DEFAULT 2;
UPDATE embedding_generations SET status = 'retired' WHERE model_id = 'voyage-4';
-- 4. restore
ALTER TABLE tenants FORCE ROW LEVEL SECURITY;
ALTER TABLE embedding_generations FORCE ROW LEVEL SECURITY;
```

### Downgrade, in order

```sql
DROP INDEX chunks_embedding_gen2_hnsw;          -- chunks first, same lock order
ALTER TABLE embedding_generations NO FORCE ROW LEVEL SECURITY;
ALTER TABLE tenants NO FORCE ROW LEVEL SECURITY;
UPDATE embedding_generations SET status = 'active' WHERE gen = 1;
UPDATE tenants SET active_embed_gen = 1;        -- no WHERE: the old image only speaks gen 1
ALTER TABLE tenants ALTER COLUMN active_embed_gen SET DEFAULT 1;
DELETE FROM embedding_generations WHERE gen = 2; -- fails if any gen 2 chunk exists (intended)
ALTER TABLE tenants FORCE ROW LEVEL SECURITY;
ALTER TABLE embedding_generations FORCE ROW LEVEL SECURITY;
```

### FORCE RLS per table: what `fa_owner` gets without the lift

Only `embedding_generations` and `tenants` need it, in both directions. No policy on either names `fa_owner`, so it is default deny. A superuser bypasses RLS, so superuser-run tests prove nothing here. A non-superuser admin that inherits `fa_owner` counts as owner.

| Table | Statement | Without NO FORCE |
|---|---|---|
| `embedding_generations` | upgrade INSERT | error 42501 "new row violates row-level security policy" |
| `embedding_generations` | upgrade and downgrade UPDATE status | 0 rows, silent |
| `embedding_generations` | downgrade DELETE | 0 rows, silent: the gen 2 row survives |
| `tenants` | upgrade UPDATE pointer | 0 rows, silent: tenants stay on gen 1 while the default is 2 |
| `tenants` | downgrade UPDATE pointer | 0 rows, silent; then the DELETE fails on `tenants_active_embed_gen_fkey` |
| both | ALTER TABLE ... SET DEFAULT | DDL, RLS does not apply |
| `chunks` | CREATE / DROP INDEX, FK checks | no lift needed (FK checks always bypass RLS) |

**Error in the middle.** `env.py` runs the whole `alembic upgrade` or `downgrade` run in ONE transaction (`transaction_per_migration` defaults to False). Any error rolls back every revision of that run: index, rows, default, `alembic_version` and the NO FORCE itself. A table is never left unforced. `jobs migrate` logs `migrate_failed` with sqlstate, revision and line, and exits 1.

### Traps

1. **"pending trigger events".** It does not occur. ALTER TABLE refuses only while AFTER trigger events are queued on the table, and every FK here is NOT DEFERRABLE (no `DEFERRABLE` anywhere in `migrations/`), so the RI checks fire at the end of each statement. ALTER TABLE after UPDATE is therefore fine. It only shows with tenant rows present, which no current migration test has: see the extended test below.
2. **FKs.** `tenants_active_embed_gen_fkey`: insert gen 2 before repointing; repoint to 1 before deleting gen 2. `chunks_embed_gen_fkey`: blocks the delete of gen 2 while chunks exist. Both names are PostgreSQL defaults (inferred, not run).
3. **Pointer and default order.** Free: `ALTER TABLE tenants NO FORCE` already holds ACCESS EXCLUSIVE until commit, so no tenant can be inserted in between.
4. **A third generation.** Upgrade moves every tenant to 2, also one on gen 3. A gen 3 built with `voyage-4` is retired by the `model_id` filter, so `rollback` cannot reach old vectors. Downgrade moves every tenant to 1, leaves a gen 3 row as it is and does not re-activate other retired generations (lossy, hypothetical: no product path creates a gen 3).
5. **A gen 2 that already exists** (manual `owner_sql`): CREATE INDEX (42P07) or INSERT (23505) fails and everything rolls back. That is correct. Do not add `IF NOT EXISTS` or `ON CONFLICT`: it would adopt vectors of an unknown model.
6. **Never call `generations.owner_sql` from the migration.** It contains `BEGIN`/`COMMIT` (would commit Alembic's transaction), registers `building` and builds CONCURRENTLY, which cannot run in a transaction.
7. **Index name** is literally `_index_name(2)` = `chunks_embedding_gen2_hnsw`; `start_generation` looks for that name.
8. **Plain CREATE INDEX** blocks writes to `chunks` (not reads) until commit. Fine at about 2.5k chunks and no product writer yet. Put a `shortcut:` comment. If it came after the tenants lock, a worker writing chunks and then bumping `corpus_epoch` could deadlock with it (reasoned, not run).
9. **Gen 1 row text** stays `1|voyage-4|1024|retired` (model_id unchanged). The seed query in `test_v3_schema.py` has no ORDER BY, and after the UPDATE of gen 1 the heap order is likely 2, 1: add `ORDER BY gen`.
10. **Image rollback.** 0008 adds rows, but the old image reads the flipped pointer: it would embed with `voyage-4` and search gen 2, mixing models once gen 2 chunks exist. Rolling back the api across 0008 needs `alembic downgrade 0007` first. Say so in the docstring, as 0006 does.

### Downgrade with gen 2 chunks, and existing downgrade tests

With any chunk of `embed_gen = 2` (parent or child, current or closed, any tenant), the DELETE raises 23503 on `chunks_embed_gen_fkey`. The whole run rolls back and the database stays at 0008. The operator deletes the gen 2 chunks first.

Existing tests that walk below 0008 seed no chunks, so they still pass: `test_migrations.py::test_answer_cache_dropped_and_roundtrip`, `::test_stamp_then_migrate...`, `::test_downgrade_to_base...`; `test_v3_schema.py::test_migration_roundtrip`; `test_rls_roles.py::test_owner_can_migrate_again`, `::test_non_superuser_admin_migrates_up_and_down`, `::test_downgrade_removes_grants...`; `test_generations.py::test_downgrade_of_0005`. Their schema dumps require the downgrade to restore the default to 1 and drop the index. A new test that downgrades with rows from `_seed_tenant` will fail: it inserts a chunk (gen 2 after the `_row` change).

### Head pins

Next free number: **0008** (only 0001 to 0007 exist in `W/backend/migrations/versions/`).

Grep over all of W (hidden files included), pattern `0007|head_revision|down_revision|revision = |\.head\b|get_current_head|HEAD_REV|alembic_version`, glob `!**/*.lock`. Pins of the head:

| File | Line | Old | New |
|---|---|---|---|
| `backend/tests/test_migrations.py` | 36 | `HEAD = "0007"` | `"0008"` |
| `tests/compose/check_compose.sh` | 141 | `[ "$version" = "0007" ]` | `0008` |
| `tests/compose/check_compose.sh` | 144 | `echo "ok: alembic 0007, ..."` | `0008` |
| `backend/tests/docker/check_image.sh` | 139 | `"0007"`, `expected 0007` | `0008` (both) |
| `backend/tests/docker/check_image.sh` | 140 | `at revision 0007` | `0008` |

`test_v3_schema.py` and `test_rls_roles.py` import `HEAD`: no edit. `test_entrypoint.py:177` has a fake `"0009", "0008"` revision compiled in memory: no edit.

### Test lines that must change

**`integration/test_v3_schema.py`**
| Line | Old | New |
|---|---|---|
| 329 | `"tenants.active_embed_gen": "1"` | `"2"` |
| 437 | `"embed_gen": 1` (`_row`, feeds every seeded world) | `2` |
| 554-556 | `== ["1\|voyage-4\|1024\|active"]`, no ORDER BY | `ORDER BY gen`, `["1\|voyage-4\|1024\|retired", "2\|text-embedding-3-small\|1024\|active"]` (move into `test_keys_checks_and_defaults`) |
| 750 | `{"gen": 2, ... "next"}` | `{"gen": 3, ...}` |
| 752 | `"embed_gen": 2` | `3` |

**`integration/test_leak_matrix.py`** (the ticket does not list this one)
| Line | Old | New |
|---|---|---|
| 161 | `assert status == "UPDATE 1"` (unfiltered UPDATE of `embedding_generations`) | `"UPDATE 2"` |

**`integration/test_retrieval_sql.py`**
| Line | Old | New |
|---|---|---|
| 161 | `VALUES (2, 'voyage-4', ...)` | `VALUES (3, ...)` |
| 164 | `embed_gen=2` | `3` |
| 171 | `retriever.statement(1, dense=True)` | `statement(2, ...)` |
| 181 | `chunks_embedding_gen1_hnsw` | `gen2` |
| 182 | `active_embed_gen = 2` | `3` |
| 23, 46, 48-50, 120 (client part) | `InputType`, `embed(texts, input_type)`, `[(["custody"], "query")]` | no `InputType`, `embed(texts)`, `[["custody"]]` |

**`integration/test_generations.py`**: rule is old generation 1 becomes 2, new generation 2 becomes 3.
| Line(s) | Old | New |
|---|---|---|
| 24, 361, 367, 373 (client part) | `VoyageClient`, `VOYAGE_API_KEY`, `.embed(texts, "document")` | `EmbedClient`, `.embed_documents(texts)` |
| 33 | `Validation(gen=2, ...)` | `gen=3` |
| 57, 68 | default `gen: int = 2` | `3` |
| 75, 76, 101, 106, 372, 378 | `start_generation(2, ...)`, `mark_validating(2)` | `3` |
| 88 | `for gen in (1, 2)` | `(2, 3)` |
| 104, 128, 146, 156, 160, 176, 192, 196, 198, 287, 330, 347, 396 | pointer `1` | `2` |
| 109, 135 | `(1, "validating")` | `(2, "validating")` |
| 108, 114, 121 | `Validation(2, ...)` | `Validation(3, ...)` |
| 120 | `Validation(3, 0.0)` ("validation record") | `Validation(2, 0.0)` |
| 112, 382 | `(2, "active")` | `(3, "active")` |
| 115, 322 | pointer `== 2` | `== 3` |
| 127, 168, 174, 190, 195, 244 | `activate(..., 2, ...)` | `3` |
| 147, 151, 152, 153, 157, 375 | `embed_gen=2` | `3` |
| 383 | `WHERE embed_gen = 2` | `3` |
| 159, 170, 237, 238, 257, 276, 320, 341, 395 | `rollback(..., 1)` | `2` (gen 1 is retired) |
| 206, 213, 228, 229, 231, 236, 239, 253 | gen argument `2` | `3` |
| 212 | `VALUES (2, 'm', ...)` | `(3, ...)` |
| 221, 226 | `chunks_embedding_gen2_hnsw` (now the migration's index) | `gen3` |
| 243, 244 | `retire (2,)`, `rollback (public, 2)` | `3` |
| 264 | `WHERE gen = 2` | `3` |
| 344, 346 | `_register(world, 3)`, `rollback(a, 3)` | `4` |
| 391, 392 | `= 2`, `gen = 2` | `3` (cosmetic, denied either way) |

Suggested one line in `test_rollback`: `rollback(a, 1)` raises `GenerationError` matching `retired`. The `"voyage-4"` literals there and in `unit/test_generations_sql.py` (15-21, 32, 36, 41, 42) still pass; the ticket asks to rename them to `text-embedding-3-small` in the unit test.

No line changes: `test_rls_roles.py`, `test_llm_ledger.py`, `test_answer_cache.py` (reads the tenant's pointer), `test_migrations.py` except `HEAD`.

### Proof as `fa_owner`, and criterion 5

Today's `fa_owner` runs do not prove the data steps: `test_llm_ledger.py::test_backfill_as_owner` (upgrade head, lines 101-106) and `test_rls_roles.py::test_owner_can_migrate_again` (downgrade 0003, upgrade head) have no tenant rows, so a missing NO FORCE on `tenants`, or on the retire UPDATE, passes.

Criterion 5 tests:
1. `tests/integration/test_v3_schema.py::test_keys_checks_and_defaults`: the two generation rows (ORDER BY gen), `chunks_embedding_gen2_hnsw` in `pg_indexes`, and a freshly inserted tenant reads `active_embed_gen = 2`.
2. `tests/integration/test_generations.py::test_downgrade_of_0005`, extended to be the `fa_owner` proof:
   - `_alembic(name, "upgrade", "0007")`, then insert one tenant row only (no chunk).
   - Build the `fa_owner` env as in `test_backfill_as_owner` (`_settings_env`, `DB_USER`, `DB_PASSWORD`, delete the four role passwords).
   - As `fa_owner`: `upgrade head`, assert pointer 2 and the two rows; `downgrade 0004`, assert pointer 1 and `["1|voyage-4|1024|active"]`; `upgrade head`, assert pointer 2 again. Keep the existing `found` asserts.
   - Assert `relforcerowsecurity` is true for both tables.

`test_service_gate.py`: **no change for criterion 5** (two existing tests are extended). The ticket as a whole still changes it: criterion 4's new `test_or_words_without_vector` moves `integration/test_retrieval_sql.py` from 16 to 17. If a separate owner test is added instead, `test_generations.py` goes from 16 to 17.

## Evidence

- `W/backend/migrations/versions/0002_v3_schema.py:38-39` `VALUES (1, 'voyage-4', 1024, 'active')`; `:47` `active_embed_gen  smallint NOT NULL DEFAULT 1 REFERENCES embedding_generations (gen)`; `:112` `embed_gen smallint NOT NULL REFERENCES ...`; `:140-142` gen 1 index.
- `W/backend/migrations/versions/0003_roles_rls.py:163-179, 237-238` and `0005_worker_reads_generations.py:24-27`: all policies on the two tables are for `fa_app`, `fa_eval`, `fa_worker`. `:314-316` FORCE.
- `W/backend/migrations/versions/0007_llm_ledger_columns.py:22-25`: "FORCE RLS binds the owner and no policy lets it update: a plain backfill matches 0 rows."
- `W/backend/tests/integration/test_generations.py:209-212`: owner's plain INSERT raises `InsufficientPrivilegeError`, "row-level security".
- `W/backend/migrations/env.py:17-24`: one `context.begin_transaction()` around `run_migrations()`, no `transaction_per_migration`. Alembic 1.20.1 (`backend/poetry.lock`): `runtime/environment.py:419` `transaction_per_migration: bool = False`; `runtime/migration.py:410`.
- `W/backend/src/retrieval/generations.py:69-70` index name; `:91-104` `owner_sql`; `:165, :179` activate needs `validating`/`active`, rollback needs `active`.
- `W/backend/src/retrieval/retriever.py:41, 52`: both legs filter `embed_gen = {gen}`, so hand-inserted gen 1 chunks become invisible, full-text included.
- PostgreSQL 17, https://www.postgresql.org/docs/17/ddl-rowsecurity.html : "If no policy exists for the table, a default-deny policy is used"; "Superusers and roles with the BYPASSRLS attribute always bypass"; "Referential integrity checks ... always bypass row security".
- https://www.postgresql.org/docs/17/sql-altertable.html : "An ACCESS EXCLUSIVE lock is acquired unless explicitly noted." (no exception listed for RLS forms or SET DEFAULT).
- https://www.postgresql.org/docs/17/sql-createindex.html : "a standard index build locks out writes (but not reads)"; CONCURRENTLY cannot run in a transaction block.
- https://www.postgresql.org/docs/17/sql-dropindex.html : "A normal DROP INDEX acquires an ACCESS EXCLUSIVE lock on the table".
- https://www.postgresql.org/docs/17/sql-createtable.html : "NOT DEFERRABLE is the default"; "checked immediately after every command".
- PostgreSQL REL_17_STABLE `src/backend/commands/tablecmds.c`, `CheckTableNotInUse`: "because it has pending trigger events" is raised only when `AfterTriggerPendingOnRel(...)` is true.
- `context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations`: "the insert lifts and restores FORCE RLS in one transaction"; "vectors of two models never mix"; `jobs schema-check` leaves out per-generation HNSW indexes (no such job exists in `W/backend/src` yet).
- `context/finadvisor/arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object`: "expand-only migrations: roll back the image, keep the schema".

## For the plan

- Files: new `0008_openai_embed_generation.py`; the three head pins; `test_v3_schema.py`, `test_generations.py`, `test_retrieval_sql.py`, `test_leak_matrix.py`.
- Put in the docstring: needs FORCE lifted; downgrade fails while gen 2 chunks exist; image rollback needs `downgrade 0007`.
- E2-T13 and E2-T17 add later migrations and are ordered after T8 (`E2-llm-gateway/execution.md`), so 0008 does not collide.

## Decisions

- Retire with `WHERE model_id = 'voyage-4'`, not only `gen = 1`: same row on every real database, and it also closes a manual voyage-4 gen 3.
- Index before the FORCE lift (lock order); no `lock_timeout` added, as in 0007.
- Extend `test_downgrade_of_0005` instead of adding a test.
- 0008 is not safe under image-only rollback: document it (the ticket's data change requires it).

## Unverified

- No SQL or test was run. FK constraint names, the silent 0-row DELETE, the absence of "pending trigger events" with rows present and the heap order of the seed query are from code, docs and source; the two criterion 5 tests prove all but the last.
- `origin/master` was not re-checked with git; the revision list is that of the worktree.
- Nothing in the migration can enforce that `EMBED_MODEL` matches the generation's `model_id` (client, Kong and env are other parts).
