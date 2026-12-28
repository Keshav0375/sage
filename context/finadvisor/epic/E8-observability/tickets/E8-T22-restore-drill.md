---
key: "E8-T22"
title: "Add the prod restore action: restore, replay, switch"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T8", "E8-T12", "E8-T13", "E8-T15", "E8-T20"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/08-security-and-privacy.md#89-erasure-d13-d14-adr-047", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: {"repo":"Keshav0375/FinAdvisor","number":508,"id":7315819686,"node_id":"I_kwDOSfd6OM8AAAABtA6Mpg","url":"https://github.com/Keshav0375/FinAdvisor/issues/508"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`ops-prod` `restore` is built to bring the prod database back to a point in time, replay erasures and record how long it took, with the switch written as code.

## Description
For: prod profile. The demo works without this ticket (it has no backups). Why (14.8.2): "Bad delete or migration | about 5 min | 2 h | point-in-time restore to a new instance, erasure replay, switch (`ops-prod` `restore`; E8-T22 defines the switch as code: import, apply)". "Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months". Targets are not measured. `restore` is an AWS action first; it needs no app role.

Build:
1. Action `restore` in `.github/workflows/ops-prod.yml` (E8-T20), inputs restore time, mode (`drill`, `real`), `tenant` and `doc_key` (required in `drill`; in `real` without them step c is skipped), with `scripts/infra/restore_drill.py`. Input `switch` (boolean, default false, `drill` mode only). With `switch=true` the script runs `erase` and all steps, names the instance `fa-restore-<date>` and keeps it. Steps:
   a. `restore-db-instance-to-point-in-time` to a new private instance with the prod subnet group, security group and parameter group, and with Multi-AZ on when the instance is kept, so the switch does not change it. Name `fa-drill-<date>` in `drill` mode with `switch=false`, and `fa-restore-<date>` in `real` mode and with `switch=true` (ASSUMPTION: `prod-deploy` can delete only `fa-drill-*`, E8-T9, so an instance that will serve prod has another name).
   b. Start a one-off worker on the new instance (`run-task` of the `erasure-replay` job with the command override `["src.entrypoint","worker"]` (`python -m src.entrypoint worker` of E4-T7; the definition has the `entryPoint` `["python","-m"]`) and `DB_HOST` overridden), then run the replay of E8-T8 with the command override `["src.erasure","replay","--since",<restore time>]` and the same `DB_HOST`; `erasure_replay_since` in step 3 is the same string. Stop the worker, also after a failure.
   c. `python -m src.erasure check --tenant T --doc-key K` (new, `backend/src/erasure/check.py`), run with the command override `["src.erasure","check","--tenant",T,"--doc-key",K]` on `erasure-replay` with the same `DB_HOST`, as `fa_worker` (RDS is private). It prints the counts of `documents`, `document_versions` and `chunks` for that key and exits 1 if any row exists.
   d. Write `drill-report.json` (restore time, latest restorable time, minutes per step, total, verdict) under `drills/` in the prod bootstrap bucket.
   e. In `drill` mode with `switch=false` delete the instance (no final snapshot), also after a failed step. In `real` mode and with `switch=true` keep it.
2. IAM grants for this action on `prod-deploy` in `terraform/bootstrap/` (the apply from a laptop is a live step, E9-T7): restore and describe the instance, tag it, run, describe and stop the two jobs, `iam:PassRole` for their roles, `ecs:RunTask` and `iam:PassRole` for `erase`, write `drills/`, delete `fa-drill-*` instances (`rds:DeleteDBInstance` on that name only). The deny rules of E8-T9 stay.
3. The switch, as code: a PR that puts the old instance out of Terraform state without destroying it (`removed` block), imports the new one into `terraform/core/`, and sets `erasure_replay_since` to the restore time (E8-T15; `/readyz` stays red without the replay marker). The new resource is prod only: the resource and the `import` block both use `for_each = var.profile == "prod" ? toset(["main"]) : toset([])`, and the `import` block is `to = <address>[each.key]`. `removed` names the old prod resource only; the demo instance block does not change. Only the prod identifier becomes `fa-restore-<date>`; the prod side of the instance local value (E8-T12) moves to the new address, which keeps `prevent_destroy` and `deletion_protection`. Then `infra-prod` (apply), then `deploy-prod` with `manifest=current`, so tasks and jobs read the new endpoint.
4. `docs/runbooks/restore.md`: the steps above, the switch blocks of item 3 as `docs/runbooks/restore-switch.tf.example` (name ASSUMPTION), the drill steps and checks below, the synthetic-document setup for a drill, and the next drill date (every 3 months, started by a person). A failed run with `switch=true` leaves its instance; delete it by hand.

Drill (the runbook text; the live drill is E9-T9): before it, load one committed synthetic document into tenant `smoke` with `ops-prod` `ingest` (input `fixture`, E8-T20, ASSUMPTION), then note the restore time. In `drill` mode `restore_drill.py` first runs the `erase` job for that `doc_key` (command override `["src.erasure","run","--tenant",T,"--doc-key",K]`), so a tombstone is newer than the restore point; `T` is the tenant id of `smoke` and `K` the `doc_key` of that document. The operator passes the printed `doc_key` to `restore`; `restore_drill.py` fails before `erase` if the key has no rows in prod (`python -m src.erasure check`, exit 1 expected). The launch drill runs with `switch=true`, then does the switch PR; the plan of that PR destroys no database and the demo plan of `terraform/core/` does not change. After it: every `api` task is HEALTHY, a smoke question passes, `drift` shows 0 changes and no `fa-drill-*` instance is left. Later drills run with `switch=false` (ASSUMPTION).

Failure: a failed step makes the run red and prod is not changed; the switch is a separate reviewed PR.

Out of scope: a second region, the replay code (E8-T8), backup settings (E8-T12), deleting the old instance after a real switch. Live run: E9-T9.

## Tests
- Unit: `tests/infra/test_restore_drill.py` (`test_order_and_cleanup`, `test_only_drill_names`, `test_erased_data_fails`, `test_missing_key_fails_before_erase`, `test_report_and_targets`), with a stubbed `aws` CLI.
- Integration: `backend/tests/integration/test_erasure_check.py` (`test_rows_exit_1`, `test_erased_exit_0`, `test_replay_then_check`), on Postgres.
- Plan / workflow: `tests/infra/test_bootstrap_prod_plan.py` (`test_restore_grants`), `tests/infra/test_restore_switch.py` (`test_validate_with_switch_blocks`, `test_prod_only_and_no_destroy`, `test_runbook`).

## Acceptance criteria
- [ ] Given a stubbed `aws` CLI, then in `drill` mode with `switch=false` the script runs `erase`, restores, starts the worker (command override `["src.entrypoint","worker"]`), replays, stops the worker, checks and deletes in that order, and still stops the worker and deletes the drill instance when replay fails (`tests/infra/test_restore_drill.py::test_order_and_cleanup`).
- [ ] Given `real` mode, then the name starts with `fa-restore-` and nothing is deleted; given `drill` with `switch=true`, `erase` runs, the name starts with `fa-restore-` and nothing is deleted; given any name that does not start with `fa-drill-`, the script refuses to delete it (`test_restore_drill.py::test_only_drill_names`).
- [ ] Given an erased document still present after replay, then the verdict is fail and the exit code is not 0 (`test_restore_drill.py::test_erased_data_fails`).
- [ ] Given `drill` mode and a `doc_key` with no rows in prod, then the script fails with an exit code other than 0 and does not run `erase` (`test_restore_drill.py::test_missing_key_fails_before_erase`).
- [ ] Given a test database, when `python -m src.erasure check` runs for a document with rows, then it exits 1; for an erased document it prints the counts and exits 0 (`backend/tests/integration/test_erasure_check.py::test_rows_exit_1`, `::test_erased_exit_0`).
- [ ] Given a Postgres database where an erased document is back (as after a restore) and its tombstone is newer than the restore time, when `src.erasure replay --since` and then `check` run, then `check` exits 0 (`backend/tests/integration/test_erasure_check.py::test_replay_then_check`).
- [ ] Given a run, then the report has the RPO, the minutes per step and the total; an RPO over 5 minutes or a total over 120 minutes gives fail (`test_restore_drill.py::test_report_and_targets`).
- [ ] Given a temporary copy of `terraform/core/` with the blocks of `restore-switch.tf.example`, then `terraform validate` passes (no AWS); the new resource and the `import` block have `for_each` on `var.profile == "prod"`, `removed` names the prod resource only with `destroy = false`, and the prod address keeps `prevent_destroy` and `deletion_protection` (`tests/infra/test_restore_switch.py::test_validate_with_switch_blocks`, `::test_prod_only_and_no_destroy`).
- [ ] Given the prod `bootstrap` plan JSON, then `prod-deploy` is allowed `rds:DeleteDBInstance` only on `fa-drill-*` (`tests/infra/test_bootstrap_prod_plan.py::test_restore_grants`).
- [ ] Given `docs/runbooks/restore.md`, then it has the steps of items 1 and 3, the drill steps and checks, and the next drill date rule (`tests/infra/test_restore_switch.py::test_runbook`).
