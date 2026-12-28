---
key: "E1-T3"
title: "Create four DB roles, FORCE RLS on every table, leak matrix"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E1-T2"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#54-roles-d13","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#516-failure-modes-and-done-checks","decision-logs.md#adr-049"]
issue: {"repo":"Keshav0375/FinAdvisor","number":384,"id":7043464112,"node_id":"I_kwDOSfd6OM8AAAABo9K7sA","url":"https://github.com/Keshav0375/FinAdvisor/issues/384"}
branch: "feat/E1-T3-roles-rls-leak-matrix"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/463"
updated: "2026-12-24"
---
## Summary
Roles `fa_owner`, `fa_app`, `fa_worker`, `fa_eval` with the 5.4 grants, ENABLE + FORCE RLS and policies on every table, a startup/readyz role assertion, and a leak-matrix test.

## Description
New Alembic revision after E1-T2 plus `backend/src/db/rls.py` (new file; the v2 mock-claims `rls.py` was deleted by E0-T16; kept `db/session.py` and `db/migration_guard.py` are the neighbours). Tests go in `backend/tests/integration/` (new files). Quote 5.11: "Every table: `ENABLE` and `FORCE ROW LEVEL SECURITY`"; "Policies call `current_setting('app.x')` without `missing_ok`, so an unset value raises (fail closed)".

Build:
- Roles NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS, login, one per process, no `SET ROLE`; passwords from env (Terraform delivers via SSM, E7). Grants exactly per 5.4 table (e.g. `fa_app` SELECT on `chunks`, `documents`, `document_versions`, `tenants`, `users`, `embedding_generations`; no write on content tables; `llm_ledger` INSERT+SELECT; `fa_worker` DELETE on `answer_cache`, UPDATE on `tenants(corpus_epoch, active_embed_gen)` only).
- Policies per 5.11: `chunks_select_app` (own tenant OR `public` uuid literal substituted by the migration; `tier_required <= app.tier`; `jurisdiction = ANY(string_to_array(app.jurisdictions, ','))`), `chunks_worker` (tenant match, USING + WITH CHECK); `documents`/`document_versions` same shape; subject tables (`conversations`, `messages`, `turn_events`, `feedback`) tenant AND `user_id = app.user_id` (`fa_worker` tenant-only on `messages`); `users` own row or admin sees tenant, UPDATE admin only, `tenant_id` immutable; `answer_cache`, `outbox`, `ingest_jobs`, `quarantine_items`, `erasure_*`, `eval_scores` tenant match for roles with grants; `fa_eval` = `fa_app` pinned to the `eval` tenant plus `public` reads.
- Startup assertion function `assert_role_safe(conn)` used by `/readyz` and startup: not superuser, not BYPASSRLS, owns no table, FORCE RLS on every table, pgvector >= 0.8, expected policies exist; failure refuses to start. A CI test fails on any `SECURITY DEFINER` function other than `erase_subject()` (E7-T22).
- Leak matrix test (5.11): cross-tenant read, cross-tenant insert, update into `public`, delete in `public`, FK existence probes, tier and jurisdiction filters, advisor self-escalation, pooled-connection reuse. (Wrong-cell 421 and the honeytoken answer test belong to E1-T11 and E4-T10/E5.)

Out of scope: JWT verify and the middleware that sets the `app.*` settings (E1-T4); `erase_subject()`; seed.

## Acceptance criteria
- [ ] Given a migrated DB, when connecting as each role, then `rolsuper`, `rolbypassrls`, `rolcreatedb`, `rolcreaterole` are all false and `relforcerowsecurity` is true for every table in `public`: `backend/tests/integration/test_rls_roles.py::test_roles_and_force_rls`.
- [ ] Given `app.tenant_id` unset, when `fa_app` runs `SELECT 1 FROM chunks`, then it raises (no rows, no silent empty): `test_rls_roles.py::test_unset_setting_fails_closed`.
- [ ] Given tenants A and B plus `public`, when the leak matrix cases listed above run as `fa_app`, `fa_worker`, `fa_eval`, then every cross-tenant read returns 0 rows and every forbidden write raises: `backend/tests/integration/test_leak_matrix.py` (one test per case; runs on the pgvector service container in PR CI).
- [ ] Given `fa_app` with tier 1 and jurisdictions `US`, when selecting chunks of tier 2 or jurisdiction `EU` in its own tenant, then 0 rows: `test_leak_matrix.py::test_tier_and_jurisdiction`.
- [ ] Given a connection as `fa_owner` or a BYPASSRLS role, when `assert_role_safe` runs, then it raises and startup refuses: `backend/tests/integration/test_rls_roles.py::test_startup_refuses_unsafe_role`; and `test_no_unexpected_security_definer` passes.
