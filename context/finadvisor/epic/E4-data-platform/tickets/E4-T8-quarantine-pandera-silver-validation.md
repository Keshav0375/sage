---
key: "E4-T8"
title: "Quarantine table and Pandera silver validation"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E4-T3"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#59-failure-modes", "deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt"]
issue: {"repo":"Keshav0375/FinAdvisor","number":401,"id":7043480282,"node_id":"I_kwDOSfd6OM8AAAABo9L62g","url":"https://github.com/Keshav0375/FinAdvisor/issues/401"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Silver Parquet is validated against a Pandera contract before indexing, and any failing version moves to `quarantine/` with one `quarantine_items` row and is never indexed.

## Description
Why: "a hit moves the version to `quarantine/` and inserts `quarantine_items`" (05 5.6 step 3); "dbt tests are the data contracts ... a failing contract writes a `quarantine_items` row, not a silent drop" (05 5.5); "Ingest scan hit: version to `quarantine/`, never indexed" (05 5.9). `quarantine_items`: `document_id`, `bronze_sha256`, `stage` (`scan`,`contract`), `rule`, `detail` (redacted); one table, no UI. A new migration adds `decision` (`release` or `reject`, checked), `decided_by` (text) and `decided_at` (timestamptz); all three are empty until an operator decides.

Build `backend/src/ingest/quarantine.py`: (1) `silver_contract` Pandera schema (section path non-empty, text non-empty and <= bound, hashes 64 hex, no duplicate section path per version); (2) `quarantine(version, stage, rule, detail)` copies the bronze reference to `quarantine/`, sets `document_versions.status` `quarantined`, inserts the `quarantine_items` row (detail redacted), and the publish transaction is skipped for that version; (3) the hook the ingest pipeline calls after silver and before chunking, with the scan interface (`scan(sections) -> list[Finding]`) a stub returning none until E6-T5 supplies the rules; stage `scan` rows are written by that hook. The hook reads `quarantine_items.decision` of the version ([08 8.6](../../../arch/deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate)): after a `release` the next ingest run indexes that version without the scan, also when its bytes are unchanged (ASSUMPTION); after a `reject` no run indexes it. In both cases the run writes no new `quarantine_items` row.

Out of scope: injection and PII rules (E6-T5), quarantine UI, the operator release and reject action (E6-T5).

Grant: migration 0003 gives `fa_worker` only SELECT and UPDATE on `quarantine_items`. A new migration in this ticket grants INSERT, with a policy if one is missing ("each grant is in the migration of its ticket", 05 5.4). Update the expected grants in `backend/tests/integration/test_rls_roles.py`.

## Tests
- Unit: none. The Pandera contract runs inside the quarantine path, which the integration tests cover.
- Integration: `backend/tests/integration/test_quarantine.py`, `backend/tests/integration/test_roles_quarantine.py`, `backend/tests/integration/test_rls_roles.py` (real Postgres container; moto S3)

## Acceptance criteria
- [ ] Given a silver frame with an empty section path, when validated, then a `contract` quarantine row is written, the version status is `quarantined`, no chunk exists for it (`backend/tests/integration/test_quarantine.py::test_contract_failure_quarantined`).
- [ ] Given a stubbed scan returning one finding, then a `scan` row with that `rule` exists and the object is under `quarantine/` (moto S3) (`test_quarantine.py::test_scan_hit_quarantined`).
- [ ] Given a clean input, then 0 quarantine rows (`test_quarantine.py::test_clean_input_zero`).
- [ ] Given a quarantined version, then `detail` contains no raw matched text (`test_quarantine.py::test_detail_redacted`).
- [ ] Given `fa_app`, then it has no grant to write `quarantine_items` (`backend/tests/integration/test_roles_quarantine.py::test_app_cannot_write`).
- [ ] Given a migrated DB and a connection as `fa_worker` with `app.tenant_id` set, then an insert of a `quarantine_items` row for that tenant succeeds and one for another firm is refused (`backend/tests/integration/test_roles_quarantine.py::test_worker_inserts_own_tenant`).
- [ ] Given a new quarantine row, then `decision`, `decided_by` and `decided_at` are NULL, and a `decision` other than `release` or `reject` is refused (`backend/tests/integration/test_quarantine.py::test_decision_columns`).
- [ ] Given a stubbed scan that returns a finding and two quarantined versions, one with `decision` `release` and one with `reject`, when ingest runs again on the same bytes, then the released version has chunks and the scan is not called for it, the rejected version has none, and `quarantine_items` gets no new row (`backend/tests/integration/test_quarantine.py::test_release_indexes_reject_never`).
- [ ] Given the new migration, then grants and policies on a migrated database equal the updated expected lists (`backend/tests/integration/test_rls_roles.py::test_grants_are_exact`, `::test_policies_are_exactly_the_expected_ones`).
