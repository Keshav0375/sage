verdict: PASS
sha: f364af575964e6480a1cd5a08f2f843267bd0208

No blocker and no fix in migration 0007 or the append. All rows below are notes.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/tests/integration/test_llm_ledger.py:98 | The backfill test runs in a UTC server with one row, so it does not pin `AT TIME ZONE 'UTC'`. | Proven: with `date_trunc('month', ts)` in 0007 the file still gives `2 passed`. | `ALTER DATABASE <db> SET timezone='America/Toronto'` before the upgrade, and add a row on the other side of the edge. |
| note | backend/src/llm_gateway/transport.py:225-227 | A bad bound id or month drops the whole ledger row, not only that field. | Proven: `budget_month` bound as a `datetime`, or `tenant_id="abc"`, logs `ledger_append_failed error=ValueError` and writes no row. No code binds these today. | E2-T13 binds `budget_month` as a `date` or ISO date string. |
| note | backend/migrations/versions/0007_llm_ledger_columns.py:18 | ACCESS EXCLUSIVE on `llm_ledger` from the first ALTER until the alembic run commits, with no `lock_timeout`. | SELECT and INSERT as `fa_app` time out meanwhile. An append that waits more than 5 s (transport.py:26,217) is lost and logged. A long reader would make 0007 wait and queue the appends behind it. Small table, so short. | None for this ticket. |
| note | backend/migrations/versions/0007_llm_ledger_columns.py:30 | Downgrade drops `month` and `estimated`, and a second upgrade derives `month` from `ts`. | Proven: row (month 2026-11-01, estimated true, ts 2026-12-01 00:00:05Z) comes back as (2026-12-01, false). Inherent to dropping the columns. | Do not downgrade a ledger that holds spend without an export. |
| note | backend/migrations/versions/0002_v3_schema.py:257 (merged, not in this diff) | `cost_usd` is unconstrained `numeric`; arch 05 5.3 says money is `numeric(12,6)`. | The current type keeps 0.0000002 exactly. `0.0000002::numeric(12,6)` gives `0.000000`, so E2-T13 budget columns at that scale round small calls away. | Keep the ledger as it is. E2-T13 decides the rounding of `used_usd`; align the arch text. |

## Probes (all on the compose Postgres 17 of `make test-integration`, scratch databases)

| Probe | Role | SQL / action | Result |
|---|---|---|---|
| Migration applies, rows present | fa_owner | 6 rows inserted as fa_app at 0006, then `alembic upgrade head`; db timezone America/Toronto and again Pacific/Auckland | exit 0, version 0007, in both |
| Month per row | admin read | `SELECT ts AT TIME ZONE 'UTC', month` | 11-30 23:59:59.999999 -> 2026-11-01; 12-01 00:00:00 -> 12-01; `11-30 23:30-02` -> 12-01; `12-01 00:30+02` -> 11-01; 12-31 23:59:59.999999 -> 12-01; 2027-01-01 00:00 -> 2027-01-01. Same in both timezones |
| NOT NULL, FORCE | admin read | `information_schema.columns`, `pg_class` | `month` NO, `estimated` NO default false, `tenant_id`/`turn_id` YES; relrowsecurity and relforcerowsecurity true |
| Policies and grants unchanged | admin read | `pg_policies`, `relacl`, owner, before and after | identical: `llm_ledger_insert` (fa_app, check true), `llm_ledger_read` (fa_app, fa_eval); `fa_app=ar`, `fa_eval=r`, owner fa_owner |
| Control without NO FORCE | fa_owner | `UPDATE llm_ledger SET request_id=request_id` at 0006; upgrade with the NO FORCE line removed (copy outside the worktree) | `UPDATE 0`; upgrade fails `NotNullViolationError ... "month" ... contains null values`, stays at 0006. The step is needed |
| Failure in the middle | fa_owner | copy with `SELECT 1/0` after the UPDATE | exit 1; version 0006, no new columns, FORCE true, state identical to before. One transaction (migrations/env.py `context.begin_transaction`), so NO FORCE rolls back too |
| Lock | fa_owner + fa_app | copy with `pg_sleep(6)` after the UPDATE; `pg_locks`; fa_app with `lock_timeout=500ms` | `AccessExclusiveLock` granted to fa_owner; SELECT and INSERT both `LockNotAvailableError`; other sessions still see relforcerowsecurity true (NO FORCE is never visible) |
| Duration | fa_owner | 300,000 rows, upgrade | 1.07 s wall including Python start; 0 NULL months |
| Up, down, up | fa_owner | upgrade, downgrade 0006, upgrade | all exit 0; schema, policy and grant state equal; 7 rows, sum 0.5000012 kept |
| Single head, no rewrite | - | `alembic heads`; `git diff --stat origin/master -- backend/migrations` | `0007 (head)`; only 0007 added; `jobs migrate` as fa_owner at head exit 0 |
| Head pins | - | `git grep '"0006"\|HEAD = '` | test_migrations.py:36, check_compose.sh and check_image.sh say 0007; the only "0006" left is the start revision in the backfill test |
| Old code still runs | - | `git grep llm_ledger origin/master -- backend/src` | only `db/rls.py:49` (policy names). No code on origin/master inserts into `llm_ledger`, so no old-release insert breaks on NOT NULL `month` |
| RLS on | admin | tables in `public` with relrowsecurity or relforcerowsecurity false | none |
| Policies match | admin | `pg_policies` vs `_POLICY_SUFFIXES['llm_ledger']` = (read, insert) | match |
| Grants minimal / cross-role | fa_app | UPDATE, DELETE, TRUNCATE; `ALTER TABLE ... NO FORCE` | permission denied x3; must be owner |
| | fa_worker | SELECT, INSERT | permission denied (grant is E2-T13) |
| | fa_eval | SELECT; INSERT | SELECT returns rows; INSERT permission denied |
| | fa_owner | SELECT count, DELETE | 0 rows, `DELETE 0` (FORCE, no owner policy; a later data migration on this table needs NO FORCE again) |
| Unset settings | fa_app | `current_setting('app.tenant_id', true)` in the Ledger's session, then append and read | NULL; insert and read work (no tenant policy by design, arch 05 5.4) |
| Cross-tenant, composite keys | - | no new grant, no foreign key | not applicable |
| Time filter, index use | - | no `chunks` read, no new read query | not applicable |
| Concurrency | - | one INSERT, no read-then-write | not applicable |
| Connection held | - | meter.py `Ledger.append` | session holds only the INSERT; no network call inside |

### Append as fa_app through the real `Ledger` (db timezone Pacific/Auckland, now UTC 2026-12-30 17:44)

| Call | Read back (provider, model, in, out, cost, request_id, tenant, turn, month, estimated) |
|---|---|
| all ids and month | openai, gpt-6.1-terra, 6100, 800, 0.00839, full, the given two uuids, 2026-01-01, true |
| no month, no ids | openai, gpt-6.1-terra, 1, 1, 0.000006, bare, NULL, NULL, 2026-12-01, false |
| 10 embedding tokens via `KongTransport.post_json` (mock HTTP) | openai, text-embedding-3-small, 10, 0, 2.0E-7, embed, NULL, NULL, 2026-12-01, false |

`id` is a new uuid and `ts` is set on each. `cost_usd` type read from the database: `numeric`, precision NULL, scale NULL. The stored value for the small call is exactly 0.0000002.

## Checked and fine

- Tests, each file alone, as committed: test_llm_ledger.py 2 passed; test_v3_schema.py 6 passed; test_leak_matrix.py 29 passed; test_rls_roles.py 22 passed; test_migrations.py 7 passed.
- `month=None` and `ts` agree: both come from `now()` of the same transaction (meter.py `_APPEND`).
- `git status --porcelain` empty; scratch databases dropped (`left: []`); stack and volumes removed (`docker compose ls` empty). Probe files are in /private/tmp/claude-501/s/498598513722/scratchpad/db-review.7xdEf0/.

## Not checked

- tests/compose/check_compose.sh and backend/tests/docker/check_image.sh: not run (only the integration slot was mine); their head pin was read.
- Upgrade as a non-superuser RDS admin that is a member of fa_owner: not run. Arch 05 5.4 gives later migrations to fa_owner, which was run.
- Ledger writes still pending at process shutdown: `KongTransport(` is not constructed in backend/src yet, so there is no shutdown path to test. decision.md already gives the drain to E2-T13.
- Real RDS and real OpenAI `usage`: UNVERIFIED, no accounts.
