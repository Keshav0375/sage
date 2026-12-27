---
key: "E8-T20"
title: "Add the restore drill: point-in-time restore and erasure replay"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E8-T11", "E8-T13", "E8-T8", "E8-T18"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A repeatable drill restores the prod database, replays erasures and records how long it took.

## Description
For: prod profile. The demo works without this ticket. Why (14.8.2): "Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months (E8-T20)". Targets (not measured): bad delete or migration, RPO about 5 min, RTO 2 h; "PITR to a new instance, erasure replay, switch". "`/readyz` stays red until done."

Build `.github/workflows/restore-drill.yml` (dispatch and a quarterly cron, environment `prod`, role `prod-deploy`), `scripts/infra/restore_drill.py` and `docs/runbooks/restore.md`:
1. Note the restore time. After it, erase one synthetic test user through the normal erasure path, so there is a tombstone newer than the restore point (`erasure/tombstones/`).
2. `restore-db-instance-to-point-in-time` to a new instance `fa-drill-<date>`, private, with the prod subnet group, security group and parameter group.
3. Start a one-off worker against the drill instance: `aws ecs run-task` of the `erasure-replay` task definition (E8-T11, it has `VALKEY_URL`) with the command overridden to the `worker` command of E7-T9 and `DB_HOST` set to the drill instance. Then run the erasure replay run-task of E8-T8 with the same `DB_HOST` (its probe waits for that worker's Valkey purge). Stop the worker after the replay, also when the replay failed.
4. Check: the erased user's data is not in the restored database; row counts of `messages` and `llm_ledger` are recorded.
5. Write `drill-report.json`: restore time asked, latest restorable time (RPO), minutes per step, total (RTO), verdict. Store it under `drills/` in the bootstrap bucket.
6. Delete the drill instance (no final snapshot), also when a step failed.

The switch of the app to the restored instance is in the runbook. Do it for real in the drill before launch (no users yet); later drills stop before it (ASSUMPTION).

Failure: any failed step makes the run red; prod is not changed.

Out of scope: a second region, the replay code itself (E8-T8).

## Acceptance criteria
- [ ] Given a stubbed `aws` CLI, then the script restores, starts the drill worker (`DB_HOST` = drill instance), replays, stops the worker, checks and deletes in that order, and still stops the worker and deletes the instance when replay fails (`tests/infra/test_restore_drill.py::test_order_and_cleanup`).
- [ ] Given a target name that does not start with `fa-drill-`, then the script refuses to restore over it or delete it (`test_restore_drill.py::test_only_drill_names`).
- [ ] Given an erased user still present after replay, then the verdict is fail and the exit code is non-zero (`test_restore_drill.py::test_erased_data_fails`).
- [ ] Given a run, then `drill-report.json` has the RPO, the minutes per step and the total, and the total over 120 minutes gives a fail (`test_restore_drill.py::test_report_and_rto`).
- [ ] Given the real drill before launch, then the report shows pass, the measured RTO and no `fa-drill-*` instance left (report and `describe-db-instances` output in the PR).
