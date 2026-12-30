# E2-T7 llm_ledger migration and Ledger.append as fa_app

Paths without a prefix are under `context/.runtime/sde/worktrees/E2-T7/`. `SP/` is
`/Users/keshav/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-if0SgaXh-py3.12/lib/python3.12/site-packages/`.
Versions (`backend/poetry.lock` = installed): SQLAlchemy 2.0.49, asyncpg 0.31.0, alembic 1.20.1.

## Answer

### Session and tenant
- The api builds one sessionmaker, `app.state.db = build_engine(settings)` (`backend/src/main.py:55`, `backend/src/db/session.py:8-20`). Give it to `Ledger`. Other code sets the tenant with `set_config('app.tenant_id', :v, true)` inside `session.begin()`.
- The ledger insert needs **no GUC**, with `tenant_id` NULL or set. `llm_ledger_insert` is `WITH CHECK (true)` for fa_app, `llm_ledger_read` is `USING (true)`, fa_app has SELECT and INSERT, the table has no FK or trigger, and 0004-0006 add nothing to it. FORCE RLS does not change this.
- `INSERT ... RETURNING` and a later SELECT both work for fa_app. No UPDATE or DELETE.
- fa_app reads every tenant's ledger rows. Any reader must filter `tenant_id` itself (accepted in arch 05 5.4).
- fa_eval has no INSERT and fa_worker no grant. An append from those roles fails and is only logged, until E2-T13.

### Pooled connection
- Commit: returned clean. The ledger sets no GUC.
- Statement error: `session.begin()` rolls back, and the pool's default reset is rollback.
- Cancel or `asyncio.timeout` during a statement or commit: SQLAlchemy treats it as an exit exception, invalidates that one connection and leaves the rest of the pool. Session close is shielded. Whether a cancel that lands during COMMIT saved the row is unknown.

### Time limits of `build_engine`
| Step | Limit | Source |
|---|---|---|
| pool wait | 30 s, only when `DB_POOL_SIZE` (5) + 10 connections are all out | pool default |
| connect | **60 s**, asyncpg default. `DB_CONNECT_TIMEOUT_S` (10) is NOT passed to this engine | `session.py:16-18` |
| statement | 30 s (`DB_STATEMENT_TIMEOUT_MS`), server side, per statement | `session.py:17` |
| client side per operation | none (`command_timeout=None`), so a silent network can block with no bound (inference) | asyncpg |
| lock wait | `lock_timeout` not set | |

`pool_pre_ping=False` and `pool_recycle=-1`: after a database restart the first append on a stale connection fails and is lost.

### Types
- 0002: `tokens_in integer NOT NULL`, `tokens_out integer NOT NULL`, `cost_usd numeric NOT NULL` (no precision, no scale). Arch 05 says money is `numeric(12,6)`; the column is not. Leave it: scale 6 would round one embedding token (0.00000002) to 0.
- int4 max is 2147483647. asyncpg raises `OverflowError` for more and reports it as `DataError`.
- Through `text()`: pass `Decimal` (a float would be stored with its binary tail), `uuid.UUID` or str for uuid, `datetime.date` for date (a str fails). Reads give `Decimal`, a `uuid.UUID` subclass, `date`, and a UTC-aware `datetime` for `timestamptz`.
- Exact cost: rates as `Decimal("1.25")` strings, `int * Decimal`, sum, then `.scaleb(-6)`. 4300*1.00 + 1800*0.05 + 800*5.00 = 8390 gives 0.00839. 4300*1.00 + 1800*1.25 + 800*5.00 = 10550 gives 0.01055.

### Migration
- Head is `0006` (`down_revision = "0005"`). Next free is `0007`, for example `migrations/versions/0007_llm_ledger_columns.py`.
- **A plain backfill UPDATE fails in production.** llm_ledger is FORCE RLS, fa_owner has no policy on it, and no applicable policy means default deny. As fa_owner (or the RDS admin, which inherits fa_owner and so counts as owner) `UPDATE llm_ledger SET month = ...` changes **0 rows with no error**. `SET NOT NULL` then checks every row and **fails** if the table has any; the whole upgrade rolls back. On an empty table it passes.
- **The existing tests would not catch this**: they and compose migrate as a superuser, which bypasses RLS, and the non-superuser tests have an empty ledger.
- Fix: `NO FORCE`, `UPDATE`, `FORCE` in the same migration transaction. No new policy or grant.
- Earlier migrations: none of 0004-0006 backfilled. 0003 warns that "a later data migration runs under FORCE RLS as fa_owner, so it needs its own policy". The code that already writes as owner without a policy is `generations.owner_sql`, which uses NO FORCE / FORCE inside one transaction.

```python
revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.execute("ALTER TABLE llm_ledger ADD COLUMN tenant_id uuid")
    op.execute("ALTER TABLE llm_ledger ADD COLUMN turn_id uuid")
    op.execute("ALTER TABLE llm_ledger ADD COLUMN month date")
    op.execute("ALTER TABLE llm_ledger ADD COLUMN estimated boolean NOT NULL DEFAULT false")
    # FORCE RLS binds the owner and no policy lets it update: the backfill would match 0 rows.
    op.execute("ALTER TABLE llm_ledger NO FORCE ROW LEVEL SECURITY")
    op.execute("UPDATE llm_ledger SET month = date_trunc('month', ts AT TIME ZONE 'UTC')::date")
    op.execute("ALTER TABLE llm_ledger FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE llm_ledger ALTER COLUMN month SET NOT NULL")

def downgrade() -> None:
    op.execute(
        "ALTER TABLE llm_ledger DROP COLUMN estimated, DROP COLUMN month, "
        "DROP COLUMN turn_id, DROP COLUMN tenant_id"
    )
```

Downgrade in words, 0006 style: "The downgrade drops the four columns and their values, and leaves the table as 0002 and 0003 left it, so that their downgrades still work."
Docstring style of 0004-0006: one summary line ending in `(arch ref, E2-T7).`, blank, `Revision ID:`, `Revises:`, blank, why. Then `from __future__ import annotations`, `from alembic import op`, the four revision variables. SQL is `op.execute` with string literals (`::` casts are already used in 0006).

- Lock and statement timeouts: env.py sets only the connect timeout. No migration sets `lock_timeout` or `statement_timeout`, so `ADD COLUMN` waits without limit for its ACCESS EXCLUSIVE lock (server defaults assumed). Alembic runs all pending revisions in one transaction, so the lock is held to commit and no insert slips between UPDATE and SET NOT NULL.
- `migration_guard.py` checks one thing: baseline tables present without `alembic_version` (a schema.sql database), and only under `jobs migrate`. It is not affected.
- Expand-only: an image from before this ticket has no code that writes `llm_ledger` (grep of `backend/src`: only the policy names in `rls.py:49`). Its role check wants FORCE on every table and a subset of policies, both still true. So it runs on the new schema, and **`month` needs no DEFAULT**. Its `jobs migrate` would not know revision 0007; arch 15 keeps `migrate` on the image of the last migration. The one writer that breaks is a test (`test_leak_matrix.py:134`).

### month and ts at the month border
Do not compute month in Python. In the INSERT:
`coalesce(CAST(:month AS date), date_trunc('month', now() AT TIME ZONE 'UTC')::date)`.
`now()` is the transaction start time, the same value the `ts` default takes in the same statement, so they cannot differ. `AT TIME ZONE 'UTC'` makes it independent of the server `TimeZone`. A given `month` (the reservation's) is stored as is and may differ from the month of `ts`; that is intended.

## Evidence

### Policies, grants, roles
- `backend/migrations/versions/0002_v3_schema.py:250-259` `CREATE TABLE llm_ledger ( id uuid PRIMARY KEY, ts timestamptz NOT NULL DEFAULT now(), ... tokens_in integer NOT NULL, tokens_out integer NOT NULL, cost_usd numeric NOT NULL, request_id text`
- `0003_roles_rls.py:81` `"GRANT SELECT, INSERT ON llm_ledger TO fa_app",`; `:83` SELECT to fa_eval
- `0003_roles_rls.py:239-240` `_policy("llm_ledger", "read", "SELECT", "fa_app, fa_eval", "true"), _policy("llm_ledger", "insert", "INSERT", "fa_app", check="true"),`
- `0003_roles_rls.py:69,316` llm_ledger is in `_RLS_TABLES`; `ALTER TABLE {table} FORCE ROW LEVEL SECURITY`
- `0003_roles_rls.py:8-10` "Afterwards fa_owner owns every table and can run `jobs migrate` itself. A later data migration runs under FORCE RLS as fa_owner, so it needs its own policy."
- `0003_roles_rls.py:111` `GRANT fa_owner TO CURRENT_USER WITH INHERIT TRUE, SET TRUE;`
- `backend/src/retrieval/generations.py:93-97` `SET LOCAL lock_timeout ...; ALTER TABLE embedding_generations NO FORCE ROW LEVEL SECURITY; INSERT ...; ALTER TABLE ... FORCE ROW LEVEL SECURITY;`
- `backend/src/db/rls.py:88-90,99` role check: every table forced; `missing = sorted(EXPECTED_POLICIES - set(found.scalars()))`
- `backend/src/db/migration_guard.py:26-37`, `backend/migrations/env.py:22-23`, `backend/src/entrypoint.py:76`
- `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md:48` llm_ledger columns; `:53` "money is `numeric(12,6)`; `month` is a `date`, the first day of the UTC month."; `:70` "`llm_ledger` keeps today's policy (a runtime role with the grant reads and inserts all rows...)"
- `context/finadvisor/arch/deep-dive/15-images-and-rollback.md:58` "expand-only migrations: roll back the image, keep the schema"; `:67` "`migrate` and `schema-check` stay on the image of the last migration."

### PostgreSQL 17
- https://www.postgresql.org/docs/17/ddl-rowsecurity.html "If no policy exists for the table, a default-deny policy is used, meaning that no rows are visible or can be modified." / "Table owners normally bypass row security as well, though a table owner can choose to be subject to row security with ALTER TABLE ... FORCE ROW LEVEL SECURITY." / "Superusers and roles with the `BYPASSRLS` attribute always bypass the row security system" / "Operations that apply to the whole table ... are not subject to row security."
- https://www.postgresql.org/docs/17/sql-createpolicy.html "If row-level security is enabled for a table, but no applicable policies exist, a \"default deny\" policy is assumed, so that no rows will be visible or updatable." / "If a data-modifying query has a `RETURNING` clause, `SELECT` permissions are required on the relation, and any newly inserted or updated rows ... must satisfy the relation's `SELECT` policies"
- Owner test includes inherited members: REL_17_STABLE `rls.c` `amowner = object_ownercheck(RelationRelationId, relid, user_id);` then `if (!relforcerowsecurity || InNoForceRLSOperation()) return RLS_NONE_ENV;`; `aclchk.c` `object_ownercheck` ends `return has_privs_of_role(roleid, ownerId);`
- https://www.postgresql.org/docs/17/sql-altertable.html "`SET NOT NULL` may only be applied to a column provided none of the records in the table contain a `NULL` value ... checked during the `ALTER TABLE` by scanning the entire table"; non-volatile DEFAULT: no rewrite; "An `ACCESS EXCLUSIVE` lock is acquired unless explicitly noted."
- https://www.postgresql.org/docs/17/functions-datetime.html "these functions return the start time of the current transaction, their values do not change during the transaction"; `timestamp with time zone AT TIME ZONE zone` gives `timestamp without time zone` in that zone; `date_trunc` on timestamptz uses the `TimeZone` setting by default.

### SQLAlchemy, asyncpg, alembic
- `SP/sqlalchemy/pool/impl.py:74-76` `pool_size: int = 5, max_overflow: int = 10, timeout: float = 30.0`; `:154-171` waits only when overflow is exhausted, then `TimeoutError`
- `SP/sqlalchemy/pool/base.py:171,174,177` `recycle: int = -1`, `reset_on_return = True`, `pre_ping: bool = False`; `:1428-1441` rollback-on-return
- `SP/asyncpg/connection.py:2090,2094` `timeout=60,` ... `command_timeout=None,`; `:2442-2443` `async with compat.timeout(timeout): return await connect_utils._connect(`
- `SP/sqlalchemy/util/_concurrency_py3k.py:64-66` exit exception = not an `Exception`, or `TimeoutError`/`CancelledError`
- `SP/sqlalchemy/engine/base.py:2255,2257` `) or (is_exit_exception and not self.closed)` / `invalidate_pool_on_disconnect = not is_exit_exception`; `:2369-2376` `self.invalidate(e)`
- `SP/sqlalchemy/ext/asyncio/session.py:1069-1071,1798-1804` `await asyncio.shield(task)` on close
- `SP/asyncpg/pgproto/codecs/int.pyx:59-60` `raise OverflowError('value out of int32 range')`; `SP/asyncpg/protocol/prepared_stmt.pyx:204-207` `raise exceptions.DataError(f'invalid input for query argument' ...`
- `SP/asyncpg/pgproto/codecs/numeric.pyx:50-53` `if isinstance(obj, _Dec): dec = obj else: dec = _Dec(obj)`
- `SP/asyncpg/pgproto/codecs/uuid.pyx:12-20` accepts pg UUID, str, or `.bytes`; `SP/asyncpg/pgproto/uuid.pyx:328-329` returned class is patched to subclass `uuid.UUID`
- `SP/asyncpg/pgproto/codecs/datetime.pyx:97` `obj.toordinal()` (date encode); `:246-248` timestamptz decodes to `pg_epoch_datetime_utc + delta`
- `SP/alembic/runtime/environment.py:419` `transaction_per_migration: bool = False`

### Code precedents
- `backend/src/auth/principal.py:28-33` set_config local; `:94-96` `async with db() as session, session.begin():`
- `backend/tests/integration/test_leak_matrix.py:399` after a transaction `current_setting('app.tenant_id') == ""` (so `::uuid` policies would raise on a reused connection; llm_ledger's are `true`)
- `backend/tests/integration/test_rls_roles.py:403` "The superuser reads past RLS"; `:243-264` migrations as fa_owner

## For the plan

### Files
1. `backend/migrations/versions/0007_llm_ledger_columns.py` (above).
2. `backend/src/llm_gateway/meter.py` `Ledger(sessions: async_sessionmaker[AsyncSession])`:
```sql
INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd, request_id,
  tenant_id, turn_id, month, estimated)
VALUES (:id, :provider, :model, :tokens_in, :tokens_out, :cost_usd, :request_id,
  :tenant_id, :turn_id,
  coalesce(CAST(:month AS date), date_trunc('month', now() AT TIME ZONE 'UTC')::date), :estimated)
```
   run as `async with self._sessions() as session, session.begin():`. Do not send `ts`.
3. `backend/tests/integration/test_v3_schema.py`: `COLUMNS["llm_ledger"]` (`:183-192`) add `tenant_id uuid, turn_id uuid, month date, estimated boolean`; `NULLABLE` (`:297-317`) add `llm_ledger.tenant_id`, `llm_ledger.turn_id`; `DEFAULTS` (`:319-336`) add `"llm_ledger.estimated": "false"`. No FK expected (`GLOBAL_TABLES`, `:213`).
4. `backend/tests/integration/test_leak_matrix.py:133-136`: add `month` to the raw insert, or it fails on NOT NULL.
5. Head pins `0006` to `0007`: `backend/tests/test_migrations.py:36`, `tests/compose/check_compose.sh:141,144`, `backend/tests/docker/check_image.sh:139-140`.
6. `backend/tests/test_service_gate.py:39-55` add `"integration/test_llm_ledger.py": <count>` to `ADDED_INTEGRATION`.

### `backend/tests/integration/test_llm_ledger.py`
- Marks as `test_answer_cache.py:31`: `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`.
- Database: fixture `database` (`test_v3_schema.py:348-353`, a fresh migrated db, shared by `integration/conftest.py:17,24`).
- fa_app sessionmaker through the real `build_engine`, as `test_answer_cache.py:185-196`: `Settings(_env_file=None).model_copy(update={"db_host": url.host, "db_port": url.port, "db_name": database, "db_user": "fa_app", "db_password": SecretStr(password("fa_app"))})` with `url = _admin_url()` (`test_migrations.py:48`) and `password` from `rls_support.py:21`. Dispose with `await sessions.kw["bind"].dispose()` (`:207`).
- Insert with `Ledger(sessions).append(...)`; read back in `async with sessions() as s:` by a unique `request_id` (no GUC needed). For the default month assert `row.month == row.ts.date().replace(day=1)` (`ts` comes back in UTC).
- Backfill test (needed, see above): `db = new_database()`; `_alembic(db, "upgrade", "0006")` (`test_migrations.py:145`); insert a row as admin with `ts = '2026-11-30 23:30:00-02'`; run `alembic upgrade head` with `env = _settings_env(db)` updated to `DB_USER="fa_owner", DB_PASSWORD=password("fa_owner")` via `_run` (`test_migrations.py:110,133`; same pattern as `test_rls_roles.py:243-264`); assert `month == date(2026, 12, 1)` and that `relforcerowsecurity` is true. `_alembic` alone runs as superuser and proves nothing here.

### Traps
- `budget_month` from contextvars is an ISO string: `date.fromisoformat` before binding. UUID strings are fine.
- `build_engine` gives a 60 s connect limit and no client-side statement limit. If the append must not delay the model answer, wrap it in `asyncio.timeout(...)` as `main.py:93` does; the resulting `TimeoutError` is an `Exception` and goes to the "log and continue" path.
- An append made while the caller's task is already cancelled (client closed the stream) needs protection at the transport; the session shields only its close. Belongs to the transport part.
- Log `type(exc).__name__`, not the message: asyncpg's `DataError` text holds the bad argument value.

## Decisions
- Backfill with NO FORCE / UPDATE / FORCE, not a temporary owner policy: same transaction, repo precedent, and the ticket forbids new policies.
- No DEFAULT on `month`; the SQL `coalesce` gives the value.
- `cost_usd` stays unconstrained `numeric`; do not quantize.
- No `lock_timeout` in 0007 (no earlier migration has one). If wanted: `op.execute("SET LOCAL lock_timeout = '2s'")` first, as `owner_sql` does.

## Unverified
- Nothing was run (no shell in this stage). The 0-row UPDATE and failing SET NOT NULL follow from the docs and source quoted, not from a test; the backfill test above proves it.
- "`SET NOT NULL` sees rows that RLS hides" rests on "scanning the entire table" and "whole table ... not subject to row security"; the latter names TRUNCATE and REFERENCES only.
- RDS itself is not tested (tests only simulate the admin).
- Server defaults for `lock_timeout` / `statement_timeout` on the target database were not read.
- Cancel scopes of Starlette/anyio were not checked.
