---
key: "E4-T1"
title: "Spike S-D1: Athena + dbt-athena and plain-Parquet erasure probe"
type: "spike"
epic: "E4"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: []
arch_refs: ["deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt", "decision-logs.md#adr-047-erasure-lighter-variant"]
issue: {"repo":"Keshav0375/FinAdvisor","number":393,"id":7043472738,"node_id":"I_kwDOSfd6OM8AAAABo9LdYg","url":"https://github.com/Keshav0375/FinAdvisor/issues/393"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A measured, committed result says whether Athena + dbt-athena over plain Parquet can rebuild gold after a partition rewrite and prove the erased id is gone, within the 1 GB scan cap.

## Description
Why: "Athena + Glue Data Catalog + dbt-athena over plain Parquet (D14) ... workgroup scan cap 1 GB; no idle cost; 10 MB minimum per query (UNCONFIRMED, spike S-D1)" (05 5.1) and "Erasure probe warehouse side: plain Parquet, erase = rewrite the partition without the subject and rebuild gold, then assert 0 rows and that no S3 key holds the id ... Iceberg time travel is deferred (ADR-047)" (05 5.5).

Build (scripts, not product code): `backend/scripts/spikes/s_d1_athena.py` (new directory; `backend/scripts/` was deleted by E0-T16) and a throwaway dbt project under `warehouse/spike/`. With the AWS free-plan account (us-east-1; demo-mode stand-in recorded UNVERIFIED if no credentials):
1. Create a Glue table over a small plain-Parquet `silver/` sample (2 tenants, 3 documents) and a workgroup with a 1 GB per-query scan cap (`ATHENA_SCAN_CAP_BYTES`).
2. Run one dbt-athena model (`dbt-athena` adapter, table materialization) that builds a `corpus_stats`-like count per tenant and source; record bytes scanned and wall time.
3. Erase one document: rewrite its partition without the subject, rebuild the model, assert count 0 for the subject and that a prefix listing (with object versions) holds no key containing the id.
4. Confirm the 10 MB minimum billed per query and the cost of the whole spike.

Pass: steps 2-3 succeed, scan stays under the cap, spike cost is 0 USD on the free plan. Write the result to `docs/spikes/S-D1.md` (numbers, date, command, dbt-athena version) and add one line under ADR-046 in `decision-logs.md` via the sage PR flow: `Addendum S-D1 (date): pass|fail, numbers`.

Fallback on fail (ARCH IS SILENT beyond "fallback recorded in an ADR addendum", plan.md section 7; ASSUMPTION): keep plain Parquet and replace Athena with DuckDB reading the same S3 Parquet inside the `worker` for the three gold models; the result names which applies.

Out of scope: product dbt models (E4-T9), Terraform for Glue and the workgroup (E7).

## Tests
- Unit: `backend/tests/spikes/test_spike_result_files.py`
- Integration: none. This spike measures a sandbox AWS account; CI only parses the committed result file.

## Acceptance criteria
- [ ] `docs/spikes/S-D1.md` exists and gives, for steps 1-4, a number or an explicit UNVERIFIED mark with reason: `pytest backend/tests/spikes/test_spike_result_files.py::test_s_d1_has_numbers_and_verdict` (parses for `bytes_scanned`, `PASS|FAIL`; fails before the file exists).
- [ ] Given the rewritten partition, when the model is rebuilt, then the result file shows subject count 0 and "no key holds the id" for current and versioned keys (`docs/spikes/S-D1.md`, section `erasure`; `backend/tests/spikes/test_spike_result_files.py::test_s_d1_has_numbers_and_verdict`).
- [ ] `grep -c "Addendum S-D1" decision-logs.md` returns 1.
- [ ] The result names the fallback (DuckDB) as applying on FAIL or states "none needed" on PASS (same parse test).
