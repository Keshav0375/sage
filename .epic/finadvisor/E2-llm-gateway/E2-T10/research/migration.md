# E2-T10 What is answer_cache at head 0005, and what does a drop-and-recreate migration need?

Paths are relative to `W = /Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T10` unless they start with `context/`.

## Answer
- The table is made by 0002 (UNLOGGED, 6 NOT NULL columns, PK, one FK with no ON DELETE clause, no CHECK, no default, no extra index). 0003 adds owner `fa_owner`, ENABLE and FORCE RLS, 4 policies and 4 grants. 0004 and 0005 do not touch it.
- The new migration is `0006` (`down_revision = "0005"`). Upgrade is `DROP TABLE answer_cache`. The downgrade must write literal SQL (block in "For the plan"), including `ALTER TABLE ... OWNER TO fa_owner`, because 0003's ownership loop ran once and does not cover a new table.
- Older downgrades fail on: table missing (0003, then 0002), any of the 4 policy names missing (0003), or an owner that is not the role running 0003's downgrade (superuser excepted). A wrong column, default or missing grant would not make old downgrade SQL fail, but would leave revision 0005 wrong.
- Old migrations do **not** take table names from `src/db/rls.py`, so removing `answer_cache` there changes none of them.
- No trigger, function, cascade, worker or script reads or deletes the table. Only `src/cache/answer_cache.py` does.

## Evidence

### Definition
Create, `backend/migrations/versions/0002_v3_schema.py:190-198`:
```sql
CREATE UNLOGGED TABLE answer_cache (
    tenant_id            uuid NOT NULL REFERENCES tenants (id),
    cache_key            text NOT NULL,
    answer               text NOT NULL,
    citations            jsonb NOT NULL,
    source_document_ids  uuid[] NOT NULL,
    expires_at           timestamptz NOT NULL,
    PRIMARY KEY (tenant_id, cache_key)
)
```
- No `CREATE INDEX` names it (grep of the whole tree). The only index is the PK.
- `backend/tests/integration/test_v3_schema.py` has no `answer_cache` entry in `CHECKS` (:284-303), `NULLABLE` (:306-326) or `DEFAULTS` (:328-345). `:265` `"answer_cache": {"PK (tenant_id, cache_key)"}`. `:224` derives its `tenant_id -> tenants.id` FK.
- No `ON DELETE` clause, so the action is the default: "`NO ACTION` ... This is the default action." (https://www.postgresql.org/docs/17/sql-createtable.html)

RLS: `0003_roles_rls.py:61` `"answer_cache",` in `_RLS_TABLES` (:51-74); `:315-316` `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`.

Policies (`_policy`, :133-147, emits `CREATE POLICY {table}_{suffix} ON {table} AS {kind} FOR {command} TO {roles}` then `USING (..)` and `WITH CHECK (..)`):

| name | kind | command | role | USING | WITH CHECK | lines |
|---|---|---|---|---|---|---|
| answer_cache_app | PERMISSIVE | ALL | fa_app | own | own AND not public | :216, :220 |
| answer_cache_eval | PERMISSIVE | SELECT | fa_eval | own | none | :221 |
| answer_cache_eval_pin | RESTRICTIVE | SELECT | fa_eval | `tenant_id IN (EVAL, PUBLIC)` | none | :150-153, :222 |
| answer_cache_worker | PERMISSIVE | ALL | fa_worker | own | own | :225-234 |

- own = `tenant_id = current_setting('app.tenant_id')::uuid` (:25, :31). not public adds `AND tenant_id <> '<PUBLIC>'::uuid` (:34).
- PUBLIC = `00000000-0000-7000-8000-000000000001`, EVAL = `...000000000002` (`backend/src/db/rls.py:23-24`). The pin lists EVAL first (`0003:152`).

Grants (`0003_roles_rls.py`):
- :79-80 `GRANT SELECT, INSERT, UPDATE ON ... answer_cache ... TO fa_app`
- :82-83 `GRANT SELECT ON ... answer_cache ... TO fa_eval`
- :87 `GRANT DELETE ON answer_cache TO fa_worker`
- :88-89 `GRANT SELECT (tenant_id, cache_key, source_document_ids, expires_at) ON answer_cache TO fa_worker`
- No PUBLIC grant and no `finadvisor_*` grant (0001 grants only its own tables, `0001_baseline.py:79-98`).

Owner: `fa_owner`, by the loop `_reassign` (`0003:290-298`, run at :313) over `pg_tables` of schema public. `test_rls_roles.py:280-282` asserts every table is owned by `fa_owner`.

0004 (`:20-29`) only touches `users`. 0005 (`:19-32`) only touches `embedding_generations`.

### Older downgrades (order: 0006, 0005, 0004, 0003, 0002, 0001)
| revision | effect on answer_cache | fails when |
|---|---|---|
| 0005 `:30-32` | none | n/a |
| 0004 `:28-29` | none | n/a |
| 0003 `:324-325` | `DROP POLICY <name> ON <table>` for every entry of its **own** `_policies()`, no IF EXISTS | first failure: `DROP POLICY answer_cache_app ON answer_cache` if the table is missing; any of the 4 names missing |
| 0003 `:326-328` | `NO FORCE` and `DISABLE ROW LEVEL SECURITY` from its own `_RLS_TABLES` | table missing (not reached, the DROP POLICY fails first) |
| 0003 `:329` | `REVOKE ALL ON ALL TABLES IN SCHEMA public FROM fa_app, fa_worker, fa_eval` | does not fail on a missing grant |
| 0003 `:330` | `_reassign("CURRENT_USER")`, loop over `pg_tables` | non-owner, non-superuser |
| 0002 `:291-294` | one `DROP TABLE feedback, ..., answer_cache, ...`, no IF EXISTS | table missing: the whole statement fails |
| 0001 `:104-109` | none | n/a |

- IF EXISTS is what suppresses the error for a missing policy or table (https://www.postgresql.org/docs/17/sql-droppolicy.html, https://www.postgresql.org/docs/17/sql-droptable.html).
- "You must be the owner of a table to create or change policies for it." (https://www.postgresql.org/docs/17/sql-createpolicy.html). "You must own the table to use `ALTER TABLE`." (https://www.postgresql.org/docs/17/sql-altertable.html)
- "When revoking privileges on a table, the corresponding column privileges (if any) are automatically revoked on each column" (https://www.postgresql.org/docs/17/sql-revoke.html).
- `0003:18` imports only `EVAL_TENANT_ID, PUBLIC_TENANT_ID, ROLES, scram_verifier`. Its table lists are its own. 0001, 0002, 0004 and 0005 import nothing from `src`.

### Migration role
- `backend/migrations/env.py:28-31` logs in with `Settings.database_dsn` (DB_USER, DB_PASSWORD). No `SET ROLE`, and arch 05:61 says "no `SET ROLE`".
- Who that is: compose `migrate` uses `${DB_USER}` (`docker-compose.yml:128`), the Postgres superuser (`:74`). CI uses `ci_test`, the service superuser (`ci-backend.yml:135,171`). `check_image.sh:127` uses `postgres`. `test_rls_roles.py:256-277` runs as `fa_owner`. `:384-425` runs as a non-superuser CREATEROLE database owner. Arch 05:65: `fa_owner`, the RDS admin on the first run.
- `0003:111` `GRANT fa_owner TO CURRENT_USER WITH INHERIT TRUE, SET TRUE` for a non-superuser admin. `0003:310` `GRANT USAGE, CREATE ON SCHEMA public TO fa_owner`.
- No `ALTER DEFAULT PRIVILEGES` anywhere in the tree (grep).
- "The table will be owned by the user issuing the command." (createtable). "To alter the owner, you must be able to `SET ROLE` to the new owning role, and that role must have `CREATE` privilege on the table's schema. ... a superuser can alter ownership of any table anyway." (altertable). So `OWNER TO fa_owner` works for all three migration roles.

### Cascade, trigger, erasure, cleanup
- No `CREATE TRIGGER`, `CREATE FUNCTION` or `ON DELETE` in any migration except `0001:43` (v2 chunks).
- `erase_subject` is not built. It appears only as an allowed name (`test_rls_roles.py:45`). Arch `context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md:90`: "Until E2-T10 it also deletes `answer_cache` rows by `source_document_ids`." Nothing to change in code; later erasure tickets use `cache.purge`.
- No expiry sweep exists. The `fa_worker` DELETE grant is used only by `test_rls_roles.py:154-158`.
- `get`/`put` have no caller in `backend/src` (grep `src.cache`: tests only).

### Arch text (binding)
- `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md:55` "Table `answer_cache` `(tenant_id, cache_key)` is dropped by the E2-T10 migration ... It exists until then."
- Same file :70 "Until E2-T10 drops `answer_cache`, its old grants stay." :123 "After E2-T10 no `answer_cache` table exists."
- `05-1-...:24` "`answer_cache` (until E2-T10) ...: tenant match for the roles that hold grants."
- Version pins: PostgreSQL `pgvector/pgvector:0.8.5-pg17` (`backend/tests/test_migrations.py:3`), alembic `1.20.1` (`backend/poetry.lock:4-5`).

### How test_migrations.py works today
- Module marks: `integration` and fixtures `postgres_available`, `pg_tools` (needs `psql`, `pg_dump`) (:38-45).
- Database: a fresh `fa_t9_<hex>` per test on the `TEST_DATABASE_URL` server, dropped `WITH (FORCE)`, fixture `new_database` (:84-96).
- Reusable: `_migrate` (:139), `_alembic(db, *args)` (:145, asserts exit 0, env carries the role passwords), `_scalars_sync` (:79), `_dump` (:150, `--no-owner --no-privileges`), `_tables` (:245), `HEAD` (:36). Tests are sync `def`.
- Round trips today: `test_stamp_then_migrate_adopts_a_schema_sql_database` (:269, downgrade 0001), `test_downgrade_to_base_leaves_only_alembic_version` (:287), `test_v3_schema.py:814 test_migration_roundtrip`, `test_generations.py:399 test_downgrade_of_0005`, `test_rls_roles.py:256, 384, 446`. All of them will run the new downgrade.

## For the plan

### New file `backend/migrations/versions/0006_drop_answer_cache.py`
`upgrade`: `op.execute("DROP TABLE answer_cache")`. `downgrade`, in this order, with `op.execute` as 0004 and 0005 do (`::uuid` is already used that way at `0004:23`):
```sql
CREATE UNLOGGED TABLE answer_cache (
    tenant_id            uuid NOT NULL REFERENCES tenants (id),
    cache_key            text NOT NULL,
    answer               text NOT NULL,
    citations            jsonb NOT NULL,
    source_document_ids  uuid[] NOT NULL,
    expires_at           timestamptz NOT NULL,
    PRIMARY KEY (tenant_id, cache_key)
);
ALTER TABLE answer_cache OWNER TO fa_owner;
ALTER TABLE answer_cache ENABLE ROW LEVEL SECURITY;
ALTER TABLE answer_cache FORCE ROW LEVEL SECURITY;
CREATE POLICY answer_cache_app ON answer_cache AS PERMISSIVE FOR ALL TO fa_app
    USING (tenant_id = current_setting('app.tenant_id')::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid
        AND tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid);
CREATE POLICY answer_cache_eval ON answer_cache AS PERMISSIVE FOR SELECT TO fa_eval
    USING (tenant_id = current_setting('app.tenant_id')::uuid);
CREATE POLICY answer_cache_eval_pin ON answer_cache AS RESTRICTIVE FOR SELECT TO fa_eval
    USING (tenant_id IN ('00000000-0000-7000-8000-000000000002'::uuid,
        '00000000-0000-7000-8000-000000000001'::uuid));
CREATE POLICY answer_cache_worker ON answer_cache AS PERMISSIVE FOR ALL TO fa_worker
    USING (tenant_id = current_setting('app.tenant_id')::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);
GRANT SELECT, INSERT, UPDATE ON answer_cache TO fa_app;
GRANT SELECT ON answer_cache TO fa_eval;
GRANT DELETE ON answer_cache TO fa_worker;
GRANT SELECT (tenant_id, cache_key, source_document_ids, expires_at) ON answer_cache TO fa_worker;
```
One statement per `op.execute` (asyncpg runs one per execute, `0002:23`). Add no extra policy or grant: `test_rls_roles.py:453-454` expects no ACL and exactly 1 policy after downgrade to 0002.

### Every place to change
Source and migrations
| path:line | today | change |
|---|---|---|
| `backend/migrations/versions/` | head 0005 | add 0006 as above |
| `backend/src/db/rls.py:42` | `"answer_cache": _SHARED,` | delete. `_SHARED` stays (outbox, :43). If left, the app refuses to start at head: "missing policies" (:100-102, `main.py:99-101`) |
| `backend/src/db/rls.py:3-5` | docstring lists 0003-0005 | optional: add 0006 |
| `backend/src/cache/answer_cache.py:1,24,28,128` | SQL on the table | rewrite (cache part) |
| `backend/src/config.py:174` | `ANSWER_CACHE_TTL_S` | keep |

Head pins
| path:line | today | change |
|---|---|---|
| `backend/tests/test_migrations.py:36` | `HEAD = "0005"` | `"0006"`; add the new test |
| `backend/tests/docker/check_image.sh:139` | `[ "$version" = "0005" ] \|\| fail "... expected 0005"` | 0006 (both places on the line) |
| `backend/tests/docker/check_image.sh:140` | `echo "... at revision 0005"` | 0006 |
| `tests/compose/check_compose.sh:114` | `[ "$version" = "0005" ]` | `"0006"` |
| `tests/compose/check_compose.sh:117` | `echo "ok: alembic 0005, ..."` | 0006 |

`test_rls_roles.py:31,264,407,409` and `test_v3_schema.py:18,538,837` import `HEAD`: no edit.

Integration tests
| path:line | today | change |
|---|---|---|
| `integration/rls_support.py:99-106` | `row_for` entry | delete |
| `integration/rls_support.py:15` | imports `T1` | drop `T1` (its only use is :105, else ruff fails on the unused import) |
| `integration/rls_support.py:152, :163` | `TENANT_TABLES`, `_EXTRA_ROWS` | delete |
| `integration/test_leak_matrix.py:63` | `"chunks" in tables or "answer_cache" in tables` | `"chunks" in tables` |
| `integration/test_leak_matrix.py:138, :226` | `(*SUBJECT_TABLES, "answer_cache", "outbox")` | remove the name |
| `integration/test_leak_matrix.py:206` | `{..., "answer_cache", "outbox", "users"}` | remove the name |
| `integration/test_rls_roles.py:63` | `subject = "... feedback answer_cache outbox ..."` | remove the name |
| `integration/test_rls_roles.py:75` | `"chunks documents document_versions answer_cache"` | remove the name |
| `integration/test_rls_roles.py:79-80` | four `answer_cache.<col>` names | remove all four, keep `tenants.*` |
| `integration/test_rls_roles.py:150-159` | `test_worker_cannot_read_answer` | delete (its imports stay used elsewhere) |
| `integration/test_v3_schema.py:139-146` | `COLUMNS["answer_cache"]` | delete |
| `integration/test_v3_schema.py:265` | `UNIQUE_KEYS` entry | delete |
| `integration/test_v3_schema.py:551` | `assert len(COLUMNS) == 19` | `18` |
| `integration/test_v3_schema.py:559-561` | unlogged tables `== ["answer_cache"]` | `== []` |
| `integration/test_answer_cache.py:1, 66-113, 116-242` | Postgres cache tests, helpers query the table | rewrite against Valkey; 245-310 (refetch) stay |
| `integration/test_generations.py` | names neither the table nor a head pin (`:399-411` upgrades head, downgrades 0004) | **no change**, although the ticket lists it |

`backend/tests/unit/test_answer_cache_key.py:12,75`: uses `cache_key` and the TTL only, no change.

`docs/`, `scripts/`, `.github/`, `tests/ci`, `backend/db/schema.sql`: no line names the table, revision 0005 or a test count (grep). `docs/ci.md:113` mentions the count pin without a number; `docs/spikes/S-V1.md:34` says "answer-cache" in a historical quote.

### Pinned counts, `backend/tests/test_service_gate.py`
Counted per **collected case** (parametrized expansions count): `--collect-only` node ids by `tests/<file>::` prefix (:269-272, :286-292).

| file | line | today | after |
|---|---|---|---|
| `test_migrations.py` | :33 (`FORMER_REQUIRES_DB`, update the comment) | 6 | 7 |
| `integration/test_answer_cache.py` | :46 | 14 (13 functions, one with 2 params) | number of cases in the rewrite |
| `integration/test_leak_matrix.py` | :47 | 29 | 29 (tables are looped, not parametrized) |
| `integration/test_rls_roles.py` | :50 | 23 | 22 |
| `integration/test_v3_schema.py` | :45 | 6 | 6 |
| `integration/test_generations.py` | :49 | 16 | 16 |

`test_answer_cache.py` today, case by case (proposal):
- `test_ttl_expiry` (:116): becomes `test_put_sets_tenant_key_and_ttl`.
- `test_expiry_is_on_the_database_clock` (:138): delete.
- `test_miss_after_new_version`, `test_incomplete_turns_not_cached`, `test_cross_tenant_miss`, `test_put_replaces_the_entry`, `test_put_refuses_citations_without_a_chunk_id` (:158-219): port (5).
- `test_database_errors_do_not_hold_bound_values` (:222): see the trap below; keep it, rewritten without `put` (1).
- The five `test_refetch_*` (:259-310): unchanged (6 cases).
- Result: 13. Set the pin to what the final file collects.

### `test_answer_cache_dropped_and_roundtrip` (in test_migrations.py)
`_dump` hides owner and grants, so compare those separately. Sketch (not run):
```python
database = new_database()
_alembic(database, "upgrade", "0005")
before = _dump(database), _scalars_sync(database, CACHE_ACCESS)
_alembic(database, "upgrade", "head")
assert "answer_cache" not in _tables(database)
_alembic(database, "downgrade", "0005")
assert (_dump(database), _scalars_sync(database, CACHE_ACCESS)) == before
_alembic(database, "downgrade", "base")
_alembic(database, "upgrade", "head")
```
`CACHE_ACCESS`: a sorted `UNION ALL` of `pg_get_userbyid(relowner)`, `aclexplode(pg_class.relacl)` and `aclexplode(pg_attribute.attacl)` for `'answer_cache'::regclass`, in the style of `ACL_SQL` (`test_rls_roles.py:48-58`). Do not import `ACL_SQL`: that module imports from test_migrations.

### Traps
1. **Owner.** Without `OWNER TO fa_owner`, a superuser downgrade leaves the table owned by the superuser. Every existing test still passes (superuser or same-role runs), but a later `fa_owner` downgrade of 0003 fails.
2. **Lost coverage.** `test_database_errors_do_not_hold_bound_values` is the only test behind `hide_parameters=True` (`backend/src/db/session.py:13`); no test names that option. Keep the check with any failing bound query on `build_engine`.
3. **Revision number.** D6: T7, T8, T13 and T17 also take "the next free number". After a rebase, check the head; renumber the file, `down_revision`, the head pins and the `"0005"` in the new test.
4. **Image rollback.** A pre-E2-T10 api against a 0006 database raises `UnsafeRoleError` at startup (missing `answer_cache.*` policies). Arch 15:58,67 and ADR text (`decision-logs.md:185`) require expand-only migrations, while arch 05:55 orders this drop. No prod exists yet; see Decisions.

## Decisions
- Proposed: keep the drop as arch 05:55 and the ticket say. It is an exception to expand-only: rolling the api image back across 0006 needs the 0006 downgrade first. Record it in the epic decision.md; no code change in this ticket.
- Proposed: literal SQL in the downgrade (frozen migration), no import from 0003 or `rls.py` table lists.

## Unverified
- Nothing was run: no Postgres, no pytest, no alembic. The counts were derived by reading the files; the SQL block and the test sketch are untested.
- I had no shell, so I did not check the worktree against `origin/master` or whether another ticket already took 0006 on a newer master. The worktree holds 0001-0005.
- Correction to `research/epico-E2-T10.md`: `0003:226` is the worker policy loop, not a FORCE RLS list (that is :315-316).
