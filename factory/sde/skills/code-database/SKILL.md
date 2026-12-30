---
name: code-database
description: Rules for FinAdvisor migrations, row-level security, roles, bitemporal tables and SQL.
---

# Database code

PostgreSQL 17 with pgvector; SQLAlchemy async with asyncpg; Alembic in
`backend/migrations/versions/`. `backend/db/schema.sql` is the baseline only: never edit it
(source: `docs/repo-layout.md`).

## New table
(source: `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#53-tables`,
`context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security`)

- Tenant tables: first key column `tenant_id uuid NOT NULL`; composite foreign keys start with
  `tenant_id` (FK checks bypass RLS).
- `ENABLE` and `FORCE ROW LEVEL SECURITY`, also on tables without `tenant_id`; a policy only for
  roles that hold a grant.
- Policies call `current_setting('app.x')` without `missing_ok`, so an unset value raises.
- Times `timestamptz`; money `numeric(12,6)`; a month is a `date`, first day, UTC.
- A data migration runs as `fa_owner` under FORCE RLS and needs its own policy.

Change together: the migration (policy and grants), `_POLICY_SUFFIXES` in
`backend/src/db/rls.py`, the leak matrix in `backend/tests/integration/`, and
`backend/tests/test_migrations.py`.

## Roles
(source: `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md#54-roles-d13`)

- `fa_owner` (migrate, seed), `fa_app` (api), `fa_worker` (worker, ingest, erasure), `fa_eval`
  (eval probe). No `SET ROLE`, no BYPASSRLS, no superuser at runtime.
- Each grant is in the migration of the ticket that needs it, no wider than the arch list.
  `fa_app` never writes content tables.
- No `SECURITY DEFINER` function except `erase_subject()`.

## Migrations

- One new revision file; never edit a merged one.
- Expand only: add, never drop or rename in the same release, so the previous image still runs
  (`context/finadvisor/arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object`). A drop
  the arch names (such as `answer_cache` in E2-T10) comes after the code stops using it.

## SQL

- Bind parameters only. The one literal is the embedding generation, an int cast from the DB,
  so the partial HNSW index is used.
- Settings are transaction-local: `set_config(..., true)` and `SET LOCAL`
  (`hnsw.ef_search`, `hnsw.iterative_scan = relaxed_order`).
- Keep transactions short; none is open during a model stream
  (`context/finadvisor/arch/deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9`,
  D46).
- Every read of `chunks` for answers filters `valid_range @> as_of` and `upper_inf(system_range)`;
  `as_of` never comes from the model
  (`context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#512-vector-index-fts-and-the-hybrid-statement-d12`).

## Versioned content
(source: `context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#513-bitemporal-versioning`)

`valid_range daterange` (half open) and `system_range tstzrange`; overlaps are blocked by an
`EXCLUDE` constraint; a change closes the old row and inserts a new one. Publish order: close,
insert, flip status, bump `tenants.corpus_epoch` last. Vectors of two embedding generations
never mix (`context/finadvisor/arch/deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations`).

Subject tables (`conversations`, `messages`, `turn_events`, `feedback`) are filtered by tenant
and user and are not bitemporal.
