---
name: review-database
description: How to review FinAdvisor migrations, row-level security, grants and SQL, with evidence from a real Postgres.
---

# Review: database

Rules: `sde:code-database`. Read the diff against them; these probes prove them on a migrated
database (run as in `sde:test-integration`).

## Probes

| Check | How | Evidence |
|---|---|---|
| Migration applies | migrate from empty, and from `origin/master` head with rows present | error text or revision ids |
| Single head, no rewrite | one new revision after the current head; merged files unchanged | `git diff --stat origin/master -- backend/migrations` |
| Old code still runs | the previous release's queries against the new schema | the dropped or renamed object |
| RLS on | `SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind='r'` | tables with a false |
| Policies match | `pg_policies` vs `_POLICY_SUFFIXES` in `backend/src/db/rls.py` | missing or extra names |
| Cross-tenant | log in as each role that has a new grant; read, insert, update and delete another tenant and `public` | role, statement, rows affected |
| Unset settings | the query without `app.tenant_id` raises | returned rows instead of an error |
| Grants minimal | `\dp <table>` against the arch role table | the extra privilege and no code that needs it |
| Composite keys | each new foreign key starts with `tenant_id` | constraint name |
| Time filter | new `chunks` reads carry both predicates, also in joins and built strings | the SQL string (the static test misses comma joins and built strings) |
| Index use | `EXPLAIN` of a new hot query with realistic rows | a sequential scan on the hot path |
| Concurrency | two sessions on read-then-write (budget, publish, idempotency) | interleaving and wrong end state |
| Connection held | a transaction around a network or model call | `path:line` |
| Guards updated | counts and lists named in `sde:research-code` | the stale one |

## Severity

blocker: cross-tenant, tier or jurisdiction read or write; lost or overwritten rows; a
migration that fails on existing data; `SECURITY DEFINER` other than `erase_subject()`.
fix: missing grant or policy test; wider grant than needed; missing index the arch names.

## Evidence

The role, the SQL and the result, or the test id that fails. "The policy looks right" is not
evidence for a new table or grant: run the probe.

## Not a finding

- `llm_ledger` having no tenant policy (arch 05 5.4: ids and costs, no text).
- No partitions on `chunks` (deferred, with its trigger in arch 05-1 5.12).
- `ts_rank` instead of BM25; `halfvec` (ASSUMPTION in the arch).
- A sequential scan on a small or test table.
- A missing grant that a named later ticket adds, when no code of this ticket needs it (see
  `context/finadvisor/arch/deep-dive/10-open-questions.md#103-open-after-e1`).
- The baseline `schema.sql` not holding new tables.
