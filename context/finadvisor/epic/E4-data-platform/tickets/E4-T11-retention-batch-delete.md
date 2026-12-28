---
key: "E4-T11"
title: "Delete old messages and published outbox rows in batches"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E4-T7"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: {"repo":"Keshav0375/FinAdvisor","number":484,"id":7315801736,"node_id":"I_kwDOSfd6OM8AAAABtA5GiA","url":"https://github.com/Keshav0375/FinAdvisor/issues/484"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A daily worker job deletes published outbox rows older than 30 days, and can delete messages older than 90 days; the message part is off by default.

## Description
For: prod profile. The demo works without it: a demo environment is destroyed after use.

Why: "retention runs once a day in the worker, under the same kind of advisory lock as the outbox relay" (07 7.0). "Published rows are deleted after 30 days (prod)" and "Retention 90 days (prod, batch delete); the message delete stays OFF until Keshav answers open question 5 (a lawyer first)" (05 5.3).

Files: new `backend/src/worker/retention.py`; change the worker start-up of E4-T7, `backend/src/config.py`, `.env.example`; a new migration; new tests `backend/tests/integration/test_retention.py`.

Settings:
- `RETENTION_ENABLED` (default false; true in prod).
- `OUTBOX_RETENTION_DAYS` = 30.
- `MESSAGE_RETENTION_ENABLED` = false. Do not turn it on until the retention question is answered.
- `MESSAGE_RETENTION_DAYS` = 90.
- `RETENTION_BATCH` = 1000 (ASSUMPTION).

Job: once a day, take a retention advisory lock (a worker without it does nothing). Handle one tenant at a time with `app.tenant_id` set. Delete in batches of `RETENTION_BATCH`, one short transaction each, until a batch is short.
- Outbox: only rows with `published_at` older than `OUTBOX_RETENTION_DAYS`. Never an unpublished row.
- Only with `MESSAGE_RETENTION_ENABLED`: `messages` with `created_at` older than `MESSAGE_RETENTION_DAYS`, and the `turn_events` rows of those turns (ASSUMPTION: the arch names no age for `turn_events`, so they follow their message).
A database error ends the run with a log line; the next day retries. Committed batches stay.

Migration: grant `fa_worker` DELETE on `messages`, `turn_events` and `outbox` (05 5.4). Policies for `messages` and `turn_events` match the tenant only, not `app.user_id`, for SELECT and DELETE; the `outbox` DELETE must reach published rows only. `feedback` and `eval_scores` have a foreign key to `messages`, so the migration makes both `ON DELETE CASCADE` (ASSUMPTION). Update `backend/tests/integration/test_rls_roles.py`.

Out of scope: table partitions, conversations, the spend ledger, log retention, backups. Live run: E9-T7.

## Tests
- Unit: none. Every rule of the job is a database rule, so it is tested on a database.
- Integration: `backend/tests/integration/test_retention.py`, `backend/tests/integration/test_rls_roles.py` (real Postgres container)

## Acceptance criteria
- [ ] Given published rows 31 and 29 days old and an unpublished row 31 days old, then only the first is deleted (`backend/tests/integration/test_retention.py::test_outbox_30_days`).
- [ ] Given default settings and messages 200 days old, when the job runs with `RETENTION_ENABLED=true`, then no message and no `turn_events` row is deleted (`test_retention.py::test_messages_off_by_default`).
- [ ] Given `MESSAGE_RETENTION_ENABLED=true`, then messages older than 90 days, their `turn_events`, `feedback` and `eval_scores` rows are gone for two tenants and two users, and newer ones stay (`test_retention.py::test_messages_90_days`).
- [ ] Given 2,500 old rows and `RETENTION_BATCH=1000`, then they are deleted in three transactions (`test_retention.py::test_batches`).
- [ ] Given two workers, then only the lock holder deletes (`test_retention.py::test_one_runner`).
- [ ] Given `fa_worker`, then DELETE of an unpublished `outbox` row removes 0 rows (`test_retention.py::test_policy_protects_unpublished`).
- [ ] Given the new migration, then grants and policies on a migrated database equal the updated expected lists (`backend/tests/integration/test_rls_roles.py::test_grants_are_exact`, `::test_policies_are_exactly_the_expected_ones`).
