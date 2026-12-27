---
key: "E9-T7"
title: "Production, paid: first deploy from the runbook"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T4", "E8-T19", "E8-T20", "E8-T23"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":506,"id":7315818276,"node_id":"I_kwDOSfd6OM8AAAABtA6HJA","url":"https://github.com/Keshav0375/FinAdvisor/issues/506"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The first prod deploy follows a written runbook, passes its smoke check and writes the baseline manifest.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): the order of the first deploy.

**First prod deploy** (14.4.1), after `infra-prod` (step 1, E8-T14). Write these steps in `docs/runbooks/deploy-prod.md`:
- Step 2: `deploy-prod` with `scope=data` (`jobs`, migrate, schema-check). It writes no manifest.
- Step 3: `infra-prod` again (E8-T20 changed `core`), then `tenant-create` (`public`, `smoke` and the first real tenants), `user-create` (the smoke user and the first users), then `ingest`.
- Step 4: `deploy-prod` with `scope=all`. The first `app` apply makes all three services; the smoke check runs once, after it (ASSUMPTION). It writes the baseline manifest.

The jobs and the workflow of step 3 are E8-T20.

Failure: A failed first deploy stops the job; there is no older manifest and DNS does not point to prod.

Out of scope: the cutover (E8-T21), `restore` (E8-T22), the workflows (E8-T14, E8-T18, E8-T20).

## Acceptance criteria
- [ ] Given the real first deploy, then steps 2 to 4 are green, the smoke check has a `citation` and `done`, is not `degraded` and adds a ledger row, and `releases/<env>.json` holds the baseline manifest (run links in the PR).
- [ ] After step 4: `deploy-prod` runs with `manifest=new` and `scope=spa`; `aws s3api head-object` on `releases/spa/<sha>.zip` succeeds and `GET https://<CloudFront domain>/` is 200 (run link in the PR).
- [ ] After step 4: each service has healthy tasks, `api` and `kong` in 2 zones; a `drift` run after step 4 shows 0 changes and the running task counts are the same (run link in the PR).
- [ ] After step 4: on the running prod `api` the per-minute `SampleCount` of `open_streams` equals the number of `api` processes (command output in the PR).
- [ ] After step 4: `aws cloudwatch set-alarm-state` forcing `fa-openai-tier-cap` to ALARM gives the subscriber one message (noted in the PR).
- [ ] After step 4: a `jobs` task of the `schema-check` family stopped with a non-zero exit code gives the subscriber one message (noted in the PR).
