---
key: "E8-T6"
title: "Spend ledger export and preflight check at env-down"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T13", "E7-T17", "E8-T5"]
arch_refs: ["deep-dive/09-observability.md#95-spend-control", "deep-dive/09-observability.md#97-what-survives-destroy", "deep-dive/09-observability.md#921-config-keys", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "decision-logs.md#adr-062-budget-per-tenant-with-reservations"]
issue: {"repo":"Keshav0375/FinAdvisor","number":431,"id":7043509125,"node_id":"I_kwDOSfd6OM8AAAABo9NrhQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/431"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Wire the ledger export (with the Langfuse unit counter) into env-down step 1, and the import and preflight threshold checks into env-up.

## Description
Why: "Export: env-down step 1 writes the ledger rows (and the Langfuse unit counter) to the bootstrap S3 bucket; env-up preflight reads that S3 object, so month-to-date spans environments. Preflight fails when ledger MTD >= USD 20 (total ledger spend, on purpose: do not build a new environment with less than $5 left), AWS month-to-date actual > USD 28 (Budgets API), or the account is within 14 days of its 6-month end." (9.5). Keys: `PREFLIGHT_LEDGER_MAX_USD=20`, `PREFLIGHT_AWS_MTD_MAX_USD=28`.

E2-T13 supplies `python -m src.llm_gateway.ledger_export export|import|mtd` (run from `backend/`); its ledger object holds ledger rows only. The E2-T13 export row carries the four new ledger columns `tenant_id`, `turn_id`, `month` and `estimated`, and the export also writes one `estimated` row for each open reservation (09 9.5). The import inserts the rows by `id`, then sets `tenant_budget.used_usd` for each (tenant, month) in the file, summed by `llm_ledger.month` (turns with an open reservation are counted by the reservation, not by their ledger rows), so the tenant budgets continue after a rebuild. The three firms, `public` and `eval` have fixed ids in the seed, so the imported rows find their tenant. This ticket:
1. Stores the counter in its own object, not in the ledger file: `export` also writes E8-T5 `export_state()` to `langfuse-units/<YYYY-MM>.json` in the persist bucket (key name ASSUMPTION); `import` reads it, if present, and calls `import_state()`; keep idempotency.
2. Reads runner spend too. The GitHub runner uploads its ledger rows, in the E2-T13 export row format, to `ledger/runner/<YYYY-MM>/<run_id>.jsonl` (E7-T19; `golden-gen` rows reach no database before this). The `env-up` import and the preflight total both read `ledger/<YYYY-MM>.jsonl` and `ledger/runner/<YYYY-MM>/*.jsonl` of the current month, and count each row id once. Either source may be absent.
3. Adds the steps to the env workflows (E7-T17 `env-down`): step 1 runs `export` as an `ecs run-task` of the `ledger-import` task definition (E7-T9; the runner cannot reach the private RDS; `command` `["src.llm_gateway.ledger_export","export"]`) before any destroy and fails the workflow loudly on a non-zero exit code, for example if the S3 write fails (the ledger is otherwise lost, ADR-051). Two exceptions keep a failed env from staying up; both skip the step in `env-down` (E7-T17): a registry entry without `"migrated": true`, and the input `skip_ledger_export`. `env-up` step 1d (`40-migrate-seed`) runs `import` after the seed, on the same task definition (the step is in E7-T13; keep one call).
4. Extend the `10-preflight` checks of E7-T13 (no second script). Its ledger check uses the `mtd` total of item 2 (month file and runner files, each row id once) against `PREFLIGHT_LEDGER_MAX_USD`; its AWS-spend check (`PREFLIGHT_AWS_MTD_MAX_USD`) and account-end check stay there, and each failed check is named.

Out of scope: the budget and exporter code (E2-T13), Budgets resources (E7 bootstrap).

Live run: E9-T3.

## Tests
- Unit: none. The logic reads and writes Postgres and S3, so the integration tests cover it.
- Integration: `backend/tests/integration/test_preflight.py`
- Plan / workflow: `tests/infra/test_workflows.py`, `tests/infra/test_env_down_order.py`

## Acceptance criteria
- [ ] Given a ledger fixture of 20.00 USD in the S3 object, when `ledger_export mtd` of `10-preflight` runs, then it exits 3 and preflight fails naming the ledger check; given 19.99 it passes that check (`backend/tests/integration/test_preflight.py::test_ledger_threshold`, moto S3).
- [ ] Given AWS MTD actual 28.01 (stubbed Budgets response), then `10-preflight` fails naming the AWS-spend check, and 28.00 passes that check; given a date 13 days before the account-end, it fails naming the account-end check (`tests/infra/test_workflows.py::test_preflight_gates`).
- [ ] Given an export with a unit counter of 12345, when imported into an empty DB, then `UnitCounter` reads 12345 (`test_preflight.py::test_counter_roundtrip`).
- [ ] Given the S3 write fails during `env-down`, then the workflow fails before any destroy step (workflow dry-run test, `tests/infra/test_env_down_order.py::test_export_failure_stops`).
- [ ] Given a DB with 3 ledger rows, when `export` runs to S3 and `import` runs into a new seeded empty DB (the state after `env-down` then `env-up`), then month-to-date after import equals the earlier total (`backend/tests/integration/test_preflight.py::test_export_import_keeps_mtd`, moto S3).
- [ ] Given a month file with rows A (10.00 USD) and B (5.00) and a runner file with rows B and C (5.00), then the preflight total is 20.00 and fails the ledger check, and `import` into an empty DB gives 3 rows totalling 20.00, unchanged by a second run (`backend/tests/integration/test_preflight.py::test_runner_files_counted_once`, moto S3).
- [ ] Given a month file and a runner file with rows of two tenants in the new row format, when `import` runs into a seeded empty DB, then each tenant's `used_usd` for that `month` equals the sum of its rows, and a second run changes nothing (`backend/tests/integration/test_preflight.py::test_import_sets_used_usd`).
- [ ] Given only runner files for the month and no `ledger/<YYYY-MM>.jsonl`, then their rows are in the preflight total and in the import (`test_preflight.py::test_runner_files_only`).
