---
key: "E4-T10"
title: "Three synthetic firms overlay: tier, jurisdiction, honeytokens"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E1-T3", "E2-T13", "E4-T3"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt", "deep-dive/09-observability.md#95-spend-control", "deep-dive/04-components-and-responsibilities.md#47-ecs-run-task-jobs-api-image-d18", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":394,"id":7043473719,"node_id":"I_kwDOSfd6OM8AAAABo9LhNw","url":"https://github.com/Keshav0375/FinAdvisor/issues/394"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Generate and seed three synthetic firms, each with an internal manual, fee schedule and product shelf carrying tier, jurisdiction and per-firm honeytoken strings, so a cross-tenant leak is testable.

## Description
Why: "Three synthetic firms, each a generated internal manual, fee schedule and product shelf (generated offline, synthetic; ASSUMPTION: with the offline model `gpt-6.2-sol` at the standard rate, no Batch). `tier` 1 public / 2 firm / 3 restricted; `jurisdiction` US / EU / UK; public documents sit under tenant `public`, readable by every tenant; honeytoken strings per firm make leak = 0 testable. Seed: 3 firms, the dedicated `eval` tenant, 9 Cognito users" (05 5.7). No real client data (plan.md section 8).

Build `backend/src/ingest/synthetic_firms.py` and `backend/corpus/synthetic/` (in the image by the `backend/corpus/` copy of E4-T2): (1) a generator script that calls `gpt-6.2-sol` (effort `low`) through `/llm/offline` on the local Kong (`KONG_OFFLINE_ROUTE_ENABLED=true`; standard rate, no Batch API; never inside AWS) and writes each firm's three documents to files (`python -m src.ingest.synthetic_firms --out <folder>`; default `backend/corpus/synthetic/`), with a unique honeytoken string per firm (for example `HT-<firm>-<random>`) planted in tier 2 and tier 3 text, then the files are committed (the generator is not run at ingest). This ticket makes no real model call: the model path is tested with a stub upstream, and the committed files come from the deterministic template generator below; (2) ingest through the T3 pipeline into each firm's tenant with `tier_required` 1/2/3, `jurisdiction` and `licence_class` `synthetic` (the drill document too), loaded by the `ingest` job with `python -m src.ingest run --source firms` (the job has the Kong sidecar; `seed` makes tenants and users only and no model call; E7-T13 runs this command in `index.yml`, after `seed`). The command ingests all three firms, each into its own tenant; (3) the seed command `python -m src.seed` (ASSUMPTION) under `backend/src/`, which adds the 3 firm `tenants` rows with fixed ids ("`seed` ... gives the three firms fixed ids, the same in every rebuild, as `public` and `eval` already have, so an imported ledger finds its tenant", 05 5.4; define them as constants next to `PUBLIC_TENANT_ID` and `EVAL_TENANT_ID` in `backend/src/db/rls.py`) and the 9 `users` (tier and jurisdictions) in the `seed` run-task as `fa_owner` (task definition in the `jobs` stack, E7-T9). The firm ids are `00000000-0000-7000-8000-000000000011`, `...012` and `...013` for firm 1, 2 and 3 (ASSUMPTION). Before Cognito exists, user m (1 to 3, m = tier) of firm n has `idp_sub` `seed-firm-<n>-user-<m>` (ASSUMPTION) and the fixed id `00000000-0000-7000-8000-000000000<1nm>` (for example `...000000000123` for firm 2, user 3; ASSUMPTION). The seed upserts a user on `(tenant_id, id)`. The seed writes `idp_sub` only when it inserts the row, so a second seed keeps the Cognito `sub` of E7-T15; (4) the tenant budgets. The command prints a seed report with the tenants, the user count and the budgets; the report is the drift check of the seed (16.2). No migration creates the `public` or the `eval` tenant row, and only a test helper (`backend/tests/integration/rls_support.py`) inserts them, so the seed creates both, with the ids `PUBLIC_TENANT_ID` and `EVAL_TENANT_ID` of `backend/src/db/rls.py`. It sets `tenants.monthly_budget_usd` (column from E2-T13): 4 for each of the 3 firms, 5 for `public`, 8 for `eval`. Arch 09 9.5: "Demo limits: 3 firms x $4 + `public` $5 + `eval` $8 = $25." Every tenant row is an upsert, so a second seed changes nothing. The seed sets `llm_egress_ack` true for the 3 synthetic firms, `public` and `eval` (synthetic or public data only; ASSUMPTION). No `eval` documents are seeded. Export `HONEYTOKENS: dict[firm_slug, str]` for E5 and E6 leak tests.

Erasure drill document: one more synthetic document in one firm, set apart for the drill of E7-T25 (14.5 row 4), committed and loaded like the other firm documents. Its tenant id and `doc_key` are the constants `ERASURE_DRILL_TENANT_ID` and `ERASURE_DRILL_DOC_KEY` next to the firm ids (names ASSUMPTION). No golden question uses it.

A deterministic template generator produces the files with no OpenAI key (ASSUMPTION; mark them `synthetic`).

Out of scope: Cognito user creation (E7), leak-matrix SQL (E1-T3), eval golden set (E5). Live run: E9-T1.

RLS: FORCE RLS binds `fa_owner`, and migration 0003 gives it no policy on `tenants` or `users`. A new migration in this ticket adds the policy that lets the seed command insert and update the rows it writes, and no policy for another role. The prod jobs `tenant-create` and `user-create` use the same policy (05 5.4). Update `backend/tests/integration/test_rls_roles.py`.

## Tests
- Unit: `backend/tests/ingest/test_synthetic_firms.py` (stub upstream)
- Integration: `backend/tests/integration/test_synthetic_leak.py`, `backend/tests/integration/test_rls_roles.py`, and the database cases of `test_synthetic_firms.py` (real Postgres; stub OpenAI)

## Acceptance criteria
- [ ] Given the committed corpus, then each of the 3 firms has exactly one manual, one fee schedule and one product shelf, and one firm also has the erasure drill document, each marked synthetic, each with `tier_required` and `jurisdiction` set (`backend/tests/ingest/test_synthetic_firms.py::test_three_docs_per_firm`).
- [ ] Given the honeytokens, then each appears in exactly one firm's documents and in no public document (`test_synthetic_firms.py::test_honeytokens_unique_to_firm`).
- [ ] Given a seeded DB, when querying as tenant A with `app.tenant_id` = A, then no chunk containing firm B's honeytoken is visible (`backend/tests/integration/test_synthetic_leak.py::test_no_cross_tenant_honeytoken`).
- [ ] Given the seed, then 3 firm tenants and 9 users exist with tier 1..3 and jurisdictions subsets of US, EU, UK, each has its `seed-firm-<n>-user-<m>` `idp_sub`, and a second seed does not overwrite a changed `idp_sub` and leaves 9 users (`test_synthetic_firms.py::test_seed_users`).
- [ ] Given a migrated empty database, when the seed runs, then the 3 firm tenants have `monthly_budget_usd` 4, `public` 5 and `eval` 8 (5 values, sum 25), each of the 5 tenants has `llm_egress_ack` true, and a second seed changes no row (`test_synthetic_firms.py::test_seed_budgets`).
- [ ] Given two seeds into two empty databases, then each of the 3 firm tenants has the same id both times, equal to its constant (`backend/tests/integration/test_synthetic_leak.py::test_fixed_firm_ids`).
- [ ] Given a stub upstream, when the generator runs, then every model call goes to `/llm/offline` with model `gpt-6.2-sol`, and `python -m src.ingest run` makes no call to that route (`test_synthetic_firms.py::test_generator_uses_offline_route`).
- [ ] Given a migrated empty database, when the seed command runs connected as `fa_owner` with FORCE RLS on, then the `tenants` and `users` rows are written and it exits 0 (`backend/tests/integration/test_synthetic_leak.py::test_seed_runs_under_force_rls`).
- [ ] Given a seed run, then the printed seed report lists the 5 tenants with their budgets and a user count of 9 (`test_synthetic_firms.py::test_seed_report`).
- [ ] Given a seeded DB and a stub upstream, when `python -m src.ingest run --source firms` runs, then each of the 3 firm tenants has its 3 documents with chunks (the drill firm has 4), no document of a firm is in another tenant, every one of those documents has `licence_class` `synthetic`, and a second run writes no new row (`backend/tests/integration/test_synthetic_leak.py::test_ingest_firms`).
- [ ] Given that ingest, then the two erasure drill constants find exactly one document (`test_synthetic_leak.py::test_erasure_drill_document`), and its `doc_key` is in no committed file under `eval/golden/` (`test_synthetic_firms.py::test_drill_document_not_in_golden`).
- [ ] Given the new migration, then grants and policies on a migrated database equal the updated expected lists (`backend/tests/integration/test_rls_roles.py::test_grants_are_exact`, `::test_policies_are_exactly_the_expected_ones`).
