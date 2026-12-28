---
key: "E9-T7"
title: "Production, paid: first deploy from the runbook"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T4", "E4-T11", "E8-T14", "E8-T17", "E8-T18", "E8-T19", "E8-T20", "E8-T22", "E8-T23"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":506,"id":7315818276,"node_id":"I_kwDOSfd6OM8AAAABtA6HJA","url":"https://github.com/Keshav0375/FinAdvisor/issues/506"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Production, paid: the first prod deploy follows `docs/runbooks/deploy-prod.md`, passes its smoke check and writes the baseline manifest.
Keshav starts each step and approves the spend. The demo (E9-T1 to T6) does not wait for this ticket.

## Description
For: prod profile. Why ([14.4.1](../../../arch/deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059)): the order of the first deploy. Also [14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052), [14.5a](../../../arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract), [15.6](../../../arch/deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits).

This ticket runs what E4-T11 and E8-T9 to E8-T23 built. It writes no feature, test or workflow code. E8-T20 writes the runbook `docs/runbooks/deploy-prod.md`; this ticket follows it and corrects it.

**Cost (paid; approve before step 1).** Prod is always on. AWS at load step L1 is about $363.03 a month, so about $0.50 an hour (ESTIMATE, [02 2.5](../../../arch/deep-dive/02-quality-attributes.md#25-cost-monthly-us-east-1) and ADR-072 totals in decision-logs.md; $363.03 / 730 h). With OpenAI and Langfuse at full L1 traffic the total is $2,257.47 a month (ESTIMATE, same source). The domain price is not in the arch.

**Steps** (Keshav starts each one; CI runs the workflows; he approves each `prod` environment job; scope `all` can ask two times, 14.8, so note how often it asks):
1. From a laptop: open the separate prod account on the Paid plan, set MFA on root, buy the domain.
2. From a laptop: `terraform -chdir=terraform/bootstrap apply` with `profile=prod` (it holds the grants of E8-T18, T19 and T22). Keep the plan in the PR. Confirm the SNS email. Run the ECR lifecycle preview.
3. PR: commit the real 12-digit `prod_account_id` in `infra/accounts.json`. Rebuild the reaper Lambda package if E7-T20 made one. Until this merge `infra-prod` stops in both jobs. After the merge, from a laptop with demo credentials: `terraform -chdir=terraform/bootstrap apply` with `profile=demo` (the repository policy and the bucket policy of E8-T9 item 5); keep the plan in the PR.
4. `gh workflow run infra-prod.yml` (`dns-prod`, `core`, `edge`). Approve. While the certificate validation waits, read `aws route53 get-hosted-zone --id <zone id>` and point the registrar at those name servers. On a timeout run again; nothing is created twice. Then run it a second time (0 changes).
5. `gh workflow run deploy-prod.yml -f manifest=new:<run id of the green eval-run of E9-T4> -f scope=data` (`jobs`, migrate, schema-check; no manifest). The form of `manifest` is the one E7-T21 defines. Then `gh workflow run weekly-digest.yml` (AC13).
6. `gh workflow run infra-prod.yml` again (E8-T20 changed `core`). Then `gh workflow run ops-prod.yml` with `-f action=tenant-create` (`public`, `smoke`, the first real tenants), `-f action=user-create` (the smoke user and the first users), `-f action=ingest`. Input names: as E8-T20 defines them.
7. `gh workflow run deploy-prod.yml -f manifest=new:<run id> -f scope=all`. The first `app` apply makes all three services; the smoke check runs once, after it (ASSUMPTION). It writes the baseline manifest. `frontend_sha` is not passed: its default is the git sha of the report (14.8).
8. `gh workflow run deploy-prod.yml -f manifest=new:<run id> -f scope=spa`.
9. Checks after step 7: `gh workflow run drift.yml`; `gh workflow run weekly-digest.yml`; the Langfuse sync of the prod project (`gh workflow run langfuse-sync.yml`, E8-T23, `prod` approval); the alarm, guard and signing checks below.

**When a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. After the merge, run the step again. A failed first deploy stops the job; there is no older manifest and DNS does not point to prod.

Out of scope: the cutover (E9-T8), the restore drill (E9-T9), the load test (E9-T10), the rollback drill (E9-T11).

## Tests
No new script. Used:
- `.github/workflows/infra-prod.yml` (E8-T14), `deploy-prod.yml` (E8-T18), `ops-prod.yml` (E8-T20), `drift.yml` prod part (E8-T10), `weekly-digest.yml` with `scripts/infra/weekly_digest.py` (E8-T19), `langfuse-sync.yml` with `scripts/ops/langfuse_sync.py` (E8-T23).
- `scripts/infra/guard.py` (E8-T10), the promote and verify step (E8-T17), `docs/runbooks/deploy-prod.md` (E8-T20), `docs/runbooks/infra-prod.md` (E8-T14).
- The smoke check inside `_deploy` (E7-T23, prod setup E8-T18).
- Owner tests (run in CI): `backend/tests/integration/test_retention.py` (`test_outbox_30_days`, `test_messages_off_by_default`; E4-T11).

## Acceptance criteria
- [ ] AC1: `aws freetier get-account-plan-state` in the prod account shows a paid plan; root has MFA; the SNS subscription is confirmed (outputs in the PR).
- [ ] AC2: The `terraform/bootstrap/` apply with `profile=prod` ends without error and its plan is in the PR. It grants `prod-deploy` `cognito-idp:AdminInitiateAuth` on the prod pool and `ssm:GetParameter` on the smoke password parameter (E8-T18), and the restore grants of E8-T22 (check in the plan; `aws iam get-role-policy` or `list-attached-role-policies` output in the PR).
- [ ] AC3: `aws ecr start-lifecycle-policy-preview --repository-name fa-api` and `fa-kong`, then `get-lifecycle-policy-preview`, show: keep the last 30 `prod-*`, untagged expire after 14 days (output in the PR).
- [ ] AC4: `infra/accounts.json` holds the real 12-digit `prod_account_id`, `refuse_prod` with that id exits non-zero, and the reaper package is rebuilt if E7-T20 made one (command output in the PR).
- [ ] AC5: from the repository root with prod credentials, `python3 -c 'import json,sys; sys.path.insert(0,"scripts/infra"); from guard import refuse_prod; refuse_prod(sys.argv[1], json.load(open("infra/accounts.json"))["prod_account_id"])' "$(aws sts get-caller-identity --query Account --output text)"` exits non-zero, and `pytest tests/infra/test_guard.py::test_env_down_stops_in_prod` passes (both outputs in the PR).
- [ ] AC6: Given the first real `infra-prod` run, then it pauses for approval and ends green; it applies prod `core`; name servers are delegated while validation waits (run link in the PR).
- [ ] AC7: `aws acm describe-certificate` shows `ISSUED` for the three certificates `origin.`, `app.` and the internal Kong name (output in the PR).
- [ ] AC8: A second `infra-prod` run with no change shows 0 changes in every stack (run link in the PR).
- [ ] AC9: `terraform show -json` of the state of every prod stack holds no secret value except the header (search for each real or marker secret value finds 0), and `terraform plan` with `plan-ro` and no secret variables shows 0 changes (both checks in the PR).
- [ ] AC10: `aws rds describe-db-instances` shows `MultiAZ: true` and `aws elasticache describe-replication-groups` shows automatic failover `enabled` (outputs in the PR).
- [ ] AC11: `deploy-prod` with `manifest=new` and `scope=data` passes: `jobs` (first apply), migrate and schema-check are green, no manifest is written, `aws ecr describe-images` shows the same two digests in demo and prod with the tag `prod-<sha>`, and the signature verify step passes (run link in the PR).
- [ ] AC12: Given the throwaway prod repository `fa-unsigned-test` outside the signing filter with one image, when the verify command of `deploy-prod.md` (E8-T17) runs on it, then it fails; then delete the repository (command and output in the PR).
- [ ] AC13: A real `weekly-digest` dispatch after step 5 finds both images through the `jobs` definitions and reads the findings of both; the PR shows one real finding record with the field that tells that a fix exists, and the basic scan price from the ECR pricing page (UNCONFIRMED in 15.4) (run link in the PR).
- [ ] AC14: Steps 6 and 7 are green; the smoke check has a `citation` and `done`, is not `degraded` and adds a ledger row; `aws s3 cp s3://<prod bootstrap bucket>/releases/prod.json -` shows the baseline manifest (run links in the PR).
- [ ] AC15: After step 8: `aws s3api head-object` on `releases/spa/<sha>.zip` succeeds and `GET https://<CloudFront domain>/` is 200 (run link in the PR).
- [ ] AC16: After step 7: each service has healthy tasks, `api` and `kong` in 2 zones; the `drift` run shows 0 changes (also its first prod run) and the running task counts are the same before and after it (run link in the PR).
- [ ] AC17: After step 7: the retention job is on: the `worker` task definition has `RETENTION_ENABLED=true` and `MESSAGE_RETENTION_ENABLED` false (`aws ecs describe-task-definition`), and the `worker` log shows the daily retention run (output in the PR).
- [ ] AC18: After step 7: on the running prod `api` the per-minute `SampleCount` of `open_streams` equals the number of `api` processes (`aws cloudwatch get-metric-statistics` output in the PR).
- [ ] AC19: After step 7: `aws cloudwatch set-alarm-state --alarm-name fa-openai-tier-cap --state-value ALARM --state-reason drill` gives the subscriber one message (noted in the PR).
- [ ] AC20: After step 7: a `jobs` task of the `schema-check` family stopped with a non-zero exit code (the failed daily `schema-check`) gives the subscriber one message on the SNS topic (noted in the PR).
- [ ] AC21: The Langfuse sync of the prod project is green and a following `--check` exits 0 (run link in the PR).
- [ ] AC22: `docs/runbooks/deploy-prod.md` matches what was done; each difference is corrected in the PR (`git diff` of the file, or a PR note that there was none).
- [ ] AC23: After step 7: `aws cloudwatch describe-alarms --alarm-name-prefix fa-` lists exactly the 14 alarms of E8-T16 and no `fa-llm-spend`, and `aws cloudwatch list-metrics --namespace FinAdvisor` lists no name outside the 15 of 9.2 (a name with no event yet does not show) (outputs in the PR).
