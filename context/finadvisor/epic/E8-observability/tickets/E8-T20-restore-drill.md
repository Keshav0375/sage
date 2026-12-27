---
key: "E8-T20"
title: "Add the prod restore action and drill: restore, replay, switch"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T11", "E8-T13", "E8-T8", "E8-T18"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/08-security-and-privacy.md#89-erasure-d13-d14-adr-047", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
`ops-prod` `restore` brings the prod database back to a point in time, replays erasures, switches the app through code and records how long it took.

## Description
For: prod profile. The demo works without this ticket (it has no backups). Why (14.8.2): "Bad delete or migration | about 5 min | 2 h | point-in-time restore to a new instance, erasure replay, switch (`ops-prod` `restore`; E8-T20 defines the switch as code: import, apply)". "Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months". Targets are not measured. `restore` is an AWS action first; it needs no app role.

Build:
1. Action `restore` in `.github/workflows/ops-prod.yml` (E8-T18), inputs restore time and mode (`drill`, `real`), with `scripts/infra/restore_drill.py`:
   a. `restore-db-instance-to-point-in-time` to a new private instance with the prod subnet group, security group and parameter group. Name `fa-drill-<date>` in `drill` mode and `fa-restore-<date>` in `real` mode (ASSUMPTION: `prod-deploy` can delete only `fa-drill-*`, E8-T9, so an instance that will serve prod has another name).
   b. Start a one-off worker on the new instance (`run-task` of the `erasure-replay` job with the `worker` command and `DB_HOST` overridden), then run the replay of E8-T8 with the same `DB_HOST`. Stop the worker, also after a failure.
   c. Check with a `run-task`, as `fa_worker` (RDS is private): the erased user's data is not there; record row counts of `messages` and `llm_ledger`.
   d. Write `drill-report.json` (restore time, latest restorable time, minutes per step, total, verdict) under `drills/` in the prod bootstrap bucket.
   e. In `drill` mode delete the instance (no final snapshot), also after a failed step. In `real` mode keep it.
2. IAM grants for this action on `prod-deploy` in `terraform/bootstrap/` (applied from a laptop): restore and describe the instance, tag it, run, describe and stop the two jobs, `iam:PassRole` for their roles, write `drills/`. The deny rules of E8-T9 stay.
3. The switch, as code: a PR that puts the old instance out of Terraform state without destroying it (`removed` block), imports the new one into `terraform/core/` (`import` block), and sets `erasure_replay_since` to the restore time (E8-T13; `/readyz` stays red without the replay marker). Then `infra-prod` (apply), then `deploy-prod` with `manifest=current`, so tasks and jobs read the new endpoint.
4. `docs/runbooks/restore.md`: the steps above, the synthetic-user setup for a drill, and the next drill date (every 3 months, started by a person).

Drill: create a synthetic user in tenant `smoke` with `ops-prod` `user-create`, give it some messages, note the restore time, then erase it through the normal erasure path, so a tombstone is newer than the restore point. Do the switch for real in the drill before launch (no users yet). Later drills stop before the switch (ASSUMPTION).

Failure: a failed step makes the run red and prod is not changed; the switch is a separate reviewed PR.

Out of scope: a second region, the replay code (E8-T8), backup settings (E8-T11), deleting the old instance after a real switch.

## Acceptance criteria
- [ ] Given a stubbed `aws` CLI, then the script restores, starts the worker, replays, stops the worker, checks and deletes in that order, and still stops the worker and deletes the drill instance when replay fails (`tests/infra/test_restore_drill.py::test_order_and_cleanup`).
- [ ] Given `real` mode, then the name starts with `fa-restore-` and nothing is deleted; given any name that does not start with `fa-drill-`, the script refuses to delete it (`test_restore_drill.py::test_only_drill_names`).
- [ ] Given an erased user still present after replay, then the verdict is fail and the exit code is not 0 (`test_restore_drill.py::test_erased_data_fails`).
- [ ] Given a run, then the report has the RPO, the minutes per step and the total; an RPO over 5 minutes or a total over 120 minutes gives fail (`test_restore_drill.py::test_report_and_targets`).
- [ ] Given `terraform validate`, then it passes with the `removed` and `import` blocks, and the plan of the switch PR destroys no database (plan in the PR).
- [ ] Given the real drill before launch, with the switch, then `/readyz` is 200 on the new instance, a smoke question passes, `drift` shows 0 changes, the report shows pass with the measured RTO and no `fa-drill-*` instance is left (report and run links in the PR).
