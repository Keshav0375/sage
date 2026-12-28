---
key: "E9-T9"
title: "Production, paid: restore drill"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E9-T7", "E8-T22"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48"]
issue: {"repo":"Keshav0375/FinAdvisor","number":532,"id":7324022303,"node_id":"I_kwDOSfd6OM8AAAABtIu2Hw","url":"https://github.com/Keshav0375/FinAdvisor/issues/532"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Production, paid: a point-in-time restore of the prod database replays erasures, switches the app through code and records how long it took.
Keshav starts each step and approves the spend. The demo (E9-T1 to T6) does not wait for this ticket.

## Description
For: prod profile (the demo has no backups). Why ([14.8.2](../../../arch/deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48)): "Bad delete or migration | about 5 min | 2 h | point-in-time restore to a new instance, erasure replay, switch (`ops-prod` `restore`)". "Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months". The targets are not measured. This drill is the launch drill: `switch=true`, the instance is kept.

**Cost (paid).** A second RDS instance with Multi-AZ: $0.129 an hour for the instance and $11.50 a month for 50 GB at L1 (ESTIMATE, [02 2.5](../../../arch/deep-dive/02-quality-attributes.md#25-cost-monthly-us-east-1)). After the switch the old instance is out of Terraform state and not deleted, so it bills about $94.17 a month (ESTIMATE) plus storage until Keshav deletes it by hand (same source).

**Steps** (runbook `docs/runbooks/restore.md`, E8-T22; Keshav starts and approves; input names as `ops-prod.yml` defines them):
1. `gh workflow run ops-prod.yml -f action=ingest -f fixture=true` (loads the committed synthetic document into tenant `smoke`; note the printed `doc_key`; the value form of `fixture` as E8-T20 built it).
2. Note the restore time (UTC).
3. `gh workflow run ops-prod.yml -f action=restore -f mode=drill -f switch=true -f restore_time=<time> -f tenant=<tenant id of smoke> -f doc_key=<doc_key>`. The script runs `erase`, restores to `fa-restore-<date>`, replays the newer tombstones, checks and writes `drills/drill-report.json`.
4. Open the switch PR from `docs/runbooks/restore-switch.tf.example`: `removed` block for the old instance, `import` block for the new one (prod only), `erasure_replay_since` = the restore time. Read the plan. Merge.
5. `gh workflow run infra-prod.yml`, then `gh workflow run deploy-prod.yml -f manifest=current -f scope=backend`, then `gh workflow run drift.yml`.
6. Ask one smoke question. Write the next drill date (3 months later) in the runbook. Later drills run with `switch=false` (ASSUMPTION).
7. When AC1 to AC5 pass, Keshav turns off deletion protection and deletes the old instance by hand, with a final snapshot, so it does not bill each month.

**When a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. After the merge, run the step again. A failed step makes the run red and prod is not changed. A failed run with `switch=true` leaves its instance: delete it by hand. The switch is a separate reviewed PR.

Out of scope: a second region, the replay code (E8-T8), backup settings (E8-T12).

## Tests
No new script. Used:
- `ops-prod.yml` actions `ingest` with `fixture` (E8-T20) and `restore` (E8-T22).
- `scripts/infra/restore_drill.py`, `backend/src/erasure/check.py`, `docs/runbooks/restore.md`, `restore-switch.tf.example` (E8-T22). Erasure replay (E8-T8).
- `infra-prod.yml` (E8-T14), `deploy-prod.yml` (E8-T18), `drift.yml` (E8-T10).
- Owner tests (run in CI): `tests/infra/test_restore_drill.py`, `tests/infra/test_restore_switch.py`, `backend/tests/integration/test_erasure_check.py` (E8-T22).

## Acceptance criteria
- [ ] AC1: Given the switch PR with the `removed` and `import` blocks, then `terraform validate` passes, its plan destroys no database, and the plan of `terraform/core/` for the demo profile has no import and is the same as before the PR (both plans in the PR).
- [ ] AC2: The `restore` run with `mode=drill`, `switch=true` is green and `drill-report.json` shows verdict pass with the measured RTO; RPO <= 5 min and total <= 120 min (report and run links in the PR).
- [ ] AC3: The check of the erased `doc_key` on the restored instance exits 0 (counts of `documents`, `document_versions` and `chunks` are 0; log in the PR).
- [ ] AC4: After `infra-prod` and `deploy-prod`, the ECS container health check of every `api` task is HEALTHY on the new instance and a smoke question passes with `citation` and `done` (output in the PR).
- [ ] AC5: `drift` shows 0 changes (run link in the PR).
- [ ] AC6: `aws rds describe-db-instances` shows no `fa-drill-*` instance (output in the PR).
- [ ] AC7: After step 7 one prod database instance is left, and it is the restored one (`aws rds describe-db-instances`, output in the PR).
- [ ] AC8: `docs/runbooks/restore.md` holds the date of this drill and the next drill date, 3 months later (diff in the PR).
