---
key: "E4-T9"
title: "Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage"
type: "story"
epic: "E4"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T3", "E4-T1", "E4-T3", "E4-T8"]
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
2. dbt tests: not-null, unique, accepted values, relationships; a wrapper `python -m src.ingest.dbt_run` runs `dbt run` then `dbt test` and, for each failure, inserts a `quarantine_items` row (`stage` `contract`) instead of dropping silently.
3. Run step `dbt run` after publish (ingest step 7). Athena scan cap hit fails the run; gold stays stale; chat is unaffected (05 5.9).

4. Terraform for the Glue database and the Athena workgroup, in `terraform/core/warehouse.tf`: the workgroup enforces its settings and sets the scan cap to 1,073,741,824 bytes. Its result location is `athena-results/` of the env data bucket (the bucket of `BRONZE_BUCKET`; the bucket name is a variable, E7-T6 passes it), and it has `force_destroy = true`, because Athena deletes a workgroup with query runs only recursively. `warehouse.tf` declares every variable it references, so `terraform validate` passes on it alone. This ticket owns this file; E7-T6 builds the rest of the `core` stack around it, keeps the file and does not define these resources again.

5. The image: `ingest` runs dbt from the `fa-api` image, which needs a folder outside `backend/`. Change the build context to the repository root with `-f backend/Dockerfile`, in all these places together: `docker-compose.yml` (both `build: ./backend`), the `trivy` job of `ci-security.yml` (`docker build --target runtime -f backend/Dockerfile -t finadvisor-api:scan .`), `backend/tests/docker/check_image.sh` (its three builds) and `tests/ci/test_ci_workflow.py`. In `docker-compose.override.yml` set `api.build.context: .`, `dockerfile: backend/Dockerfile`, `target: dev`. Prefix every `COPY` source in `backend/Dockerfile` with `backend/`. Move `backend/.dockerignore` to a root `.dockerignore` with the same patterns plus `**/node_modules`. The runtime stage copies `warehouse/dbt/`, with `dbt-athena` as a main dependency. Later tickets only add their folder (`eval/judge-status.json`: E5-T12; `prompts/`: E5-T12).
6. Tests use no AWS: a `test` dbt target on local DuckDB (`dbt-duckdb`, dev dependency, ASSUMPTION) runs the models on fixtures, and botocore `Stubber` answers the Athena calls. This holds for either S-D1 result. In `.github/workflows/ci-backend.yml` (split from `ci.yml` by E2-T3) the job `backend-integration` runs, from the repository root, `pytest warehouse/dbt/tests tests/infra/test_warehouse_tf.py`; `test_warehouse_tf.py` checks plan JSON: it copies `warehouse.tf` to a temporary folder, adds a test-only provider block with fake keys and the provider's skip-validation flags, runs `terraform plan -refresh=false` with test variable values, and reads `terraform show -json`. No AWS account is used. The job sets up a pinned Terraform, by full action SHA (ASSUMPTION).

The wrapper inserts `quarantine_items` as `fa_worker`, with the grant of E4-T8. A failing gold test has no source document: the row has `tenant_id` = `PUBLIC_TENANT_ID`, `document_id` NULL and `bronze_sha256` = sha256 of the model name (ASSUMPTION). The wrapper sets `app.tenant_id` to `PUBLIC_TENANT_ID` for this insert.

Out of scope: Terraform for buckets and the rest of `core` (E7); producing the eval and ledger export files (E5, E2-T13); Iceberg, Dagster, BigQuery. Live run: E9-T4.

## Tests
- Unit: `warehouse/dbt/tests/test_gold_corpus_stats.py`, `warehouse/dbt/tests/test_gold_llm_usage.py` (DuckDB `test` target)
- Integration: `backend/tests/integration/test_dbt_contract.py` (real Postgres; stubbed Athena client), `tests/compose/check_compose.sh`, `backend/tests/docker/check_image.sh`
- Plan / workflow: `tests/infra/test_warehouse_tf.py` (plan JSON), `tests/ci/test_ci_workflow.py`

## Acceptance criteria
- [ ] Given a silver and events fixture with 2 tenants, when `dbt run --target test` executes with no AWS credentials, then `corpus_stats` has one row per tenant and source with counts equal to the fixture (`warehouse/dbt/tests/test_gold_corpus_stats.py::test_counts`).
- [ ] Given a duplicate key injected into a model input, when the wrapper runs `dbt test` on the `test` target, then it inserts a `quarantine_items` row with stage `contract` and the rule name (`backend/tests/integration/test_dbt_contract.py::test_failure_writes_quarantine`).
- [ ] Given a botocore `Stubber` that fails an Athena query for passing the scan limit, when the wrapper runs, then it exits non-zero and deletes or overwrites no previous gold file (`backend/tests/integration/test_dbt_contract.py::test_scan_cap_keeps_old_gold`).
- [ ] Given the three models on the `test` target, then `llm_usage` aggregates tokens and `cost_usd` per model and day equal to the ledger fixture sum (`warehouse/dbt/tests/test_gold_llm_usage.py::test_sums`).
- [ ] Given a deleted `gold/` folder of the `test` target, then a rerun of `dbt run` rebuilds all three models with identical row counts (disposable gold) (`warehouse/dbt/tests/test_gold_corpus_stats.py::test_rebuild_identical`).
- [ ] Given the plan JSON of `terraform/core/warehouse.tf`, then it declares one Glue database and one Athena workgroup with `enforce_workgroup_configuration = true` and `bytes_scanned_cutoff_per_query = 1073741824`, a result location under `athena-results/` and `force_destroy = true` (`tests/infra/test_warehouse_tf.py::test_workgroup_and_glue`).
- [ ] Given the built `fa-api` image, then it holds `warehouse/dbt/dbt_project.yml`, and `dbt parse` for the Athena target succeeds inside it with no AWS credentials (`tests/compose/check_compose.sh`, dbt step).
- [ ] Given the repository root as build context, then `docker build --target runtime -f backend/Dockerfile .`, `tests/compose/check_compose.sh`, `backend/tests/docker/check_image.sh` and the `trivy` job of `ci-security.yml` pass, no `build: ./backend` is left in `docker-compose.yml`, neither compose file has `context: ./backend`, `docker compose build api` with the override passes, and the image holds no `.env` file (`tests/ci/test_ci_workflow.py::test_api_image_builds_from_root`).
- [ ] Given `.github/workflows/ci-backend.yml`, then `backend-integration` runs `pytest warehouse/dbt/tests tests/infra/test_warehouse_tf.py` (`tests/ci/test_ci_workflow.py::test_integration_runs_warehouse_tests`).
