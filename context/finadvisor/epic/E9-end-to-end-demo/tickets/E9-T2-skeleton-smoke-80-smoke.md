---
key: "E9-T2"
title: "Bring up the demo on AWS, run the smoke test, destroy, prove nothing is left"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T1", "E7-T3", "E7-T4", "E7-T13", "E7-T14", "E7-T15", "E7-T16", "E7-T17", "E7-T20", "E7-T23", "E8-T4", "E8-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/09-observability.md#96-health", "deep-dive/10-open-questions.md#103-open-after-e1", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-053-build-order-walking-skeleton-and-lanes"]
issue: {"repo":"Keshav0375/FinAdvisor","number":436,"id":7043515703,"node_id":"I_kwDOSfd6OM8AAAABo9OFNw","url":"https://github.com/Keshav0375/FinAdvisor/issues/436"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
First run on AWS: apply `bootstrap` and `github`, build the demo with `env-up`, pass the smoke and the edge checks, then destroy it and prove that nothing billable is left.
This is the phase 1 gate. The smoke code is E7-T23; this ticket only runs it.

## Description
Why ([14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052), [14.5a](../../../arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract), [14.10](../../../arch/deep-dive/14-delivery-workflows.md#1410-done-checks)): `_smoke.yml` checks health ([9.6](../../../arch/deep-dive/09-observability.md#96-health)), Cognito login, 5 golden questions through CloudFront, SSE order ([6.2](../../../arch/deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5)), the Langfuse trace with the plugin generation, the honeytoken probe, the edge checks ([8.3](../../../arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22), [ADR-075](../../../arch/decision-logs.md#adr-075-demo-runs-the-real-kong-path)), a cache hit and stream resume. `env-up` writes the manifest and sets status `up` only when it is green.

Keshav starts every step. Cost: AWS free plan credits plus OpenAI calls. The env costs session hours while it is up, so destroy it in the same session (`ttl_hours` default 10). `<id>` is the env id, for example `demo-1`.

Report file: `docs/demo/aws-first-run.md` in the step PR (ASSUMPTION), with all outputs, run links and timings. No secret values.

1. Do the manual steps of [16.4](../../../arch/deep-dive/16-everything-as-code.md) that are not done yet. In `terraform/bootstrap`: `terraform init`, `plan` (put the plan in the PR), `apply`, following `terraform/README.md`. Then move the state into the bucket, key `bootstrap/terraform.tfstate` (ASSUMPTION), with `terraform init -migrate-state`, and save `terraform output -json > bootstrap-outputs.json`. If the E7-T2 addendum says `reaper_layer2 = enabled`, this apply also makes the reaper Lambda and schedule (E7-T20).
2. In `terraform/github`: `terraform init`, import what already exists, `plan` (in the PR), `apply`. Remove the old branch protection only after the ruleset is active. If GitHub refuses the ruleset, use the classic fallback of E7-T4; if it refuses the required reviewer on this plan (ASSUMPTION that it accepts), stop and report it in the PR.
3. `gh workflow run env-up.yml -f env_id=<id> -f corpus=skeleton`, then `gh run watch`. It builds, applies, migrates, indexes, deploys and runs `_smoke.yml`. The manual image push and dummy client id of E7-T11 are not needed: `env-up` does these steps. If the free plan rejects `rds.force_ssl=1`, use `sslmode=require` in the client (a fix PR in E7) and say so in the PR (UNCONFIRMED).
4. While the env is up, run the checks of AC4 to AC9.
5. Activate the cost allocation tag: if AWS did not know the key `env` at step 1, run a second `bootstrap` apply now.
6. `gh workflow run env-down.yml -f env_id=<id>`, then the sweep (`sweep.yml`; dispatch it if `env-down` does not call it). The destroy target is 25 min ([ADR-075](../../../arch/decision-logs.md#adr-075-demo-runs-the-real-kong-path): the margin is thin). If it is longer, first move the RDS delete into the parallel group (14.6). If still longer, use the Kong sidecar fallback of 14.4. Say so in the PR and run steps 3 to 6 again.
7. If `env-down` cannot finish, destroy by hand in the order `app`, `jobs`, `edge`, `core`; deregister the task definition revisions; delete all object versions of the data bucket and the log bucket before `core`. Then run the sweep.
8. The next day: read the `cost-check.yml` run (dispatch it if the schedule did not run).
9. Send the measured timings to sage as an [ADR-052](../../../arch/decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep) addendum.

**When a step fails.** Stop. Open a fix PR with a regression test in the epic that owns the code. Run the step again. This ticket writes no feature code, no test code and no workflow code. A failed `env-up` destroys the env by itself (`keep_on_fail=false`).

Out of scope: eval suites and the release gate (E9-T4), observability checks (E9-T3), prod (E9-T7 to T11).

## Tests
None new. Scripts: `_smoke.yml`, `scripts/smoke/smoke.py`, `login.py`, `questions.json` (E7-T23), `env-up.yml` (E7-T14), `env-down.yml`, `sweep.yml`, `cost-check.yml`, `scripts/infra/sweep_checks.py` (E7-T17), `frontend/e2e/login.spec.ts` and `answer.spec.ts` (E3-T13).

## Acceptance criteria
- [ ] AC1: the `bootstrap` apply exits 0; `aws s3api head-object --bucket <bucket> --key bootstrap/terraform.tfstate` succeeds; `bootstrap-outputs.json` exists. With `reaper_layer2 = enabled` the Lambda and its schedule exist. Proof: plan and output in the PR.
- [ ] AC2: `terraform -chdir=terraform/github apply` exits 0, existing objects were imported, the ruleset is active and the old branch protection is gone, or, with the classic fallback of E7-T4, the branch protection is imported with administrators enforced (the PR says which). Proof: plan and output in the PR.
- [ ] AC3: `env-up.yml` with `corpus=skeleton` is green, including the `_smoke` job with all eight checks; `env-report.json` has `smoke.status="green"`, a duration per job, and <= 60 min to green smoke (bootstrap excluded); the registry status is `up`; `aws s3api get-object --bucket <bucket> --key releases/<id>.json out.json` returns the manifest; `curl -s -o /dev/null -w '%{http_code}' <public_url>/v1/me` prints `401`. Proof: run link and report.
- [ ] AC4: in the run of AC3 the `migrate` task log shows pgvector 0.8.1 or higher and the `schema-check` task exits 0 on RDS. `aws rds describe-db-parameters` shows `rds.force_ssl=1`, or the client uses `sslmode=require` and the PR says why. Proof: log lines and command output.
- [ ] AC5: `aws ecs run-task` of the `ingest` task definition with `command` overridden to `["run","--help"]`: `describe-tasks` shows `kong` reached `HEALTHY` before the job container started, and the job container exits 0. Proof: output in the PR.
- [ ] AC6: the S2 ingest (jobs `ingest` task with Kong sidecar) gave chunks <= 512 tokens, embeddings in the active generation (`text-embedding-3-small`) and 0 quarantine on clean input. A second run on identical bytes (`gh workflow run index.yml -f env_id=<id> -f corpus=skeleton`) writes no new rows and embeds nothing. Proof: task logs and the run link.
- [ ] AC7: `aws elbv2 describe-target-health` shows both target groups `healthy` (both services run on the free plan), and `curl --max-time 30 http://<public ALB DNS>/v1/me` from the laptop times out or gets no 2xx. Proof: output in the PR.
- [ ] AC8: in `cloudfront` mode, `GET /v1/me` without a token returns 401; a 17 KB `POST /v1/chat` returns 413 with code `INPUT_TOO_LONG`; a 12 KB body is not blocked by WAF. Proof: `curl` commands and status codes in the PR.
- [ ] AC9: `E2E_BASE_URL=<public_url> E2E_USERNAME=<user> E2E_PASSWORD=<password> npx playwright test` in `frontend/` passes `login.spec.ts` (name shown, no token stored) and `answer.spec.ts` (tokens stream sentence by sentence with citations). Proof: the Playwright report.
- [ ] AC10: `env-down.yml` and the sweep are green; `down-report.json` shows <= 25 min total with a time per step, both ALBs and both services gone; `sweep-report.json` shows 0 env-tagged and 0 untagged billable resources; the registry status is `destroyed`. If the first run was over 25 min, the fallback of step 6 is named in the PR. Proof: run links and reports.
- [ ] AC11: `aws resourcegroupstaggingapi get-resources --tag-filters Key=env,Values=<id>` lists no live resource (VPC, RDS, buckets, Cognito, SSM, ECS cluster, Glue, Athena, IAM roles, security groups, log groups; INACTIVE task definitions are ignored). Proof: output in the PR.
- [ ] AC12: `aws cloudwatch describe-alarms --alarm-name-prefix fa-` returns no alarm, and `aws sns list-topics` still lists `fa-alarms`. Proof: output in the PR.
- [ ] AC13: step 7 is used only if `env-down` fails; then the order and the object-version delete are followed and AC10's sweep and AC11 still hold. Proof: the PR says "not needed" or lists the commands.
- [ ] AC14: the next-day `cost-check.yml` run shows only session-hour items. Proof: run link.
- [ ] AC15: `aws ce list-cost-allocation-tags --tag-keys env` shows status `Active` (second apply after the first env if the key was unknown). Proof: output in the PR.
- [ ] AC16: build and destroy durations, and the extra time of the `kong` service and internal ALB (ESTIMATE 3-5 min), are in the PR, and the sage PR with the ADR-052 addendum is linked. Proof: the two PR links.
