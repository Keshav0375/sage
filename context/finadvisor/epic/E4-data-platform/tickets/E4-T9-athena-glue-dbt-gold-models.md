---
key: "E4-T9"
title: "Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T1", "E4-T3", "E4-T8"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#55-s3-layers-and-warehouse-d11-d14", "deep-dive/05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28", "deep-dive/05-data-model-and-storage.md#58-config-keys-names-proposed", "deep-dive/05-data-model-and-storage.md#59-failure-modes", "decision-logs.md#adr-046-data-platform-outbox-s3-layers-athena-dbt", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":402,"id":7043481204,"node_id":"I_kwDOSfd6OM8AAAABo9L-dA","url":"https://github.com/Keshav0375/FinAdvisor/issues/402"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A dbt-athena project builds three gold models from `silver/` and `events/`, with dbt tests as the data contracts and a 1 GB workgroup scan cap.

## Description
Why: "dbt-athena models: gold `corpus_stats` (chunks, documents, versions, quarantine count per tenant and source), `eval_results` (per run, arm, metric), `llm_usage` (tokens and cost per model and day). dbt tests are the data contracts (not-null, unique, accepted values, relationship); a failing contract writes a `quarantine_items` row, not a silent drop. Gold is rebuilt from `events/` and `silver/`, so it is disposable" (05 5.5). Conditional on spike S-D1 (plan.md section 7): if S-D1 chose the DuckDB fallback, build the same three models on it and keep the same tests.

Build `warehouse/dbt/` (dbt-athena adapter, pinned in the lockfile; profile reads `ATHENA_WORKGROUP`, scan cap `ATHENA_SCAN_CAP_BYTES` = 1 GB):
1. Glue/Athena external tables over `silver/`, `events/` and the eval and ledger exports; models `corpus_stats`, `eval_results`, `llm_usage` written to `gold/` as Parquet.
2. dbt tests: not-null, unique, accepted values, relationships; a wrapper `python -m ingest.dbt_run` runs `dbt run` then `dbt test` and, for each failure, inserts a `quarantine_items` row (`stage` `contract`) instead of dropping silently.
3. Run step `dbt run` after publish (ingest step 7). Athena scan cap hit fails the run; gold stays stale; chat is unaffected (05 5.9).

4. Terraform for the Glue database and the Athena workgroup, in `terraform/core/warehouse.tf` (ASSUMPTION of 16.2): the workgroup enforces its settings and sets the scan cap to 1,073,741,824 bytes. This ticket writes only this file; E7-T6 builds the rest of the `core` stack around it.

The wrapper inserts `quarantine_items` as `fa_worker`, with the grant of E4-T8.

Out of scope: Terraform for buckets and the rest of `core` (E7); producing the eval and ledger export files (E5, E2-T11); Iceberg, Dagster, BigQuery.

## Acceptance criteria
- [ ] Given a silver and events fixture with 2 tenants, when `dbt run` executes (Athena local stub or the DuckDB path from S-D1), then `corpus_stats` has one row per tenant and source with counts equal to the fixture (`warehouse/dbt/tests/test_gold_corpus_stats.py::test_counts`).
- [ ] Given a duplicate key injected into a model input, when `dbt test` runs, then the wrapper inserts a `quarantine_items` row with stage `contract` and the rule name (`backend/tests/integration/test_dbt_contract.py::test_failure_writes_quarantine`).
- [ ] Given `ATHENA_SCAN_CAP_BYTES` set below the fixture size, then the run fails non-zero and the previous gold files are untouched (`test_dbt_contract.py::test_scan_cap_keeps_old_gold`).
- [ ] Given the three models, then `llm_usage` aggregates tokens and `cost_usd` per model and day equal to the ledger fixture sum (`warehouse/dbt/tests/test_gold_llm_usage.py::test_sums`).
- [ ] Given a deleted `gold/` prefix, then a rerun of `dbt run` rebuilds all three models with identical row counts (disposable gold) (`test_gold_corpus_stats.py::test_rebuild_identical`).
- [ ] Given `terraform/core/warehouse.tf`, then it declares one Glue database and one Athena workgroup with `enforce_workgroup_configuration = true` and `bytes_scanned_cutoff_per_query = 1073741824` (`tests/infra/test_warehouse_tf.py::test_workgroup_and_glue`).
