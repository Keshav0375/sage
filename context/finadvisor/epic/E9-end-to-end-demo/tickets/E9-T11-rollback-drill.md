---
key: "E9-T11"
title: "Production, paid: rollback drill"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T7", "E9-T10"]
arch_refs: ["deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "decision-logs.md#adr-066-production-delivery-alarms-and-load-tests", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order"]
issue: {"repo":"Keshav0375/FinAdvisor","number":511,"id":7315821830,"node_id":"I_kwDOSfd6OM8AAAABtA6VBg","url":"https://github.com/Keshav0375/FinAdvisor/issues/511"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Production, paid: a rollback drill brings `api`, `worker`, `kong` and, separately, the SPA back to the last good version in the written time, before real users get the product.
Keshav starts each step and approves the spend. The demo (E9-T1 to T6) does not wait for this ticket.

## Description
For: prod profile. Why ([15.6](../../../arch/deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits)): "Launch gate: a rollback drill is part of the prod launch gate. E9-T11 decides the objects and the pass rule." Objects and times come from [15.5](../../../arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object); each side rolls back alone ([17.11](../../../arch/deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone), [14.8](../../../arch/deep-dive/14-delivery-workflows.md#148-release-and-rollback)).

**Cost (paid).** Prod runs at about $0.50 an hour (ESTIMATE, [02 2.5](../../../arch/deep-dive/02-quality-attributes.md#25-cost-monthly-us-east-1)). The demo env for the bad-image part is about $0.19 an hour (ESTIMATE, 01 context, `deep-dive/01-context-and-goals.md`). A second prod version needs a new green `eval-run` report; its `budget_usd` cap limits the OpenAI spend (14.5a).

**Steps** (Keshav starts each dispatch and approves):
1. Write a "Rollback drill" section in `docs/runbooks/launch-gate.md` before the drill: the objects, the pass rule, and for each other 15.5 row the ticket test that covers it. Objects: at least `api`, `worker`, `kong`, SPA. Pass = each runs the previous digest or zip within its 15.5 time: `api` 10, `worker` 10, `kong` 12, SPA 5 minutes (15.5 is an ESTIMATE).
2. Make a second good prod version: a normal change on `main` (backend and frontend), a green `eval-run`, `gh workflow run deploy-prod.yml -f manifest=new:<run id> -f scope=all` (no `frontend_sha`: it defaults to the git sha of the report, 14.8). Keep the version id of the manifest from before it (`aws s3api list-object-versions --bucket <prod bootstrap bucket> --prefix releases/prod.json`).
3. Backend only, one object per dispatch, in the order `worker`, `api`, `kong`: `gh workflow run deploy-prod.yml -f manifest=<version id> -f scope=worker` (then `api`, then `kong`). Time each from dispatch to PRIMARY COMPLETED. The SPA does not change.
4. Frontend only: `gh workflow run deploy-prod.yml -f manifest=<version id> -f scope=spa` (or `deploy-frontend.yml`, 17.11). Time it. No ECS service changes.
5. Alarm rollback: during `deploy-prod -f manifest=current -f scope=api`, run `aws cloudwatch set-alarm-state --alarm-name fa-api-5xx --state-value ALARM --state-reason drill` (ASSUMPTION: a forced state triggers the ECS rollback).
6. Bad image: in a demo env (`env-up`), `gh workflow run deploy-demo.yml -f env_id=<id> -f manifest=new:<run id of the bad _build.yml run> -f scope=backend`, then the same for the frontend with `-f scope=spa` and a bad frontend build. A bad image never goes to prod: a passed prod version is rolled back to only with `deploy-prod` and a manifest version id. Then `env-down`.

**When a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. After the merge, run the step again. An object that does not come back in time fails the gate: no launch. The fix is a new ticket in the epic that owns the code, and the drill runs again.

Out of scope: the load test (E9-T10), the restore drill (E9-T9), the demo rollback drills of E9-T5.

## Tests
No new script. Used:
- `_deploy` and `deploy-demo.yml` (E7-T21, E7-T22), the smoke check and the forced bad image (E7-T23), `deploy-prod.yml` and the alarm rollback `rollback_alarm_names` (E8-T18), `eval-run.yml` (E7-T19).
- `docs/runbooks/release-and-rollback.md` (E7-T21, E7-T22), `docs/runbooks/launch-gate.md` (E8-T24; this ticket adds the drill section).

## Acceptance criteria
- [ ] AC1: `docs/runbooks/launch-gate.md` holds the drill objects (at least `api`, `worker`, `kong`, SPA), the pass rule (10, 10, 12, 5 min) and, for each other 15.5 row (schema, prompts and model ids, index, secrets, Terraform), the ticket test that covers it; it is committed before the drill (commit link).
- [ ] AC2: Backend drill: `worker`, `api` and `kong` each run the previous digest (`aws ecs describe-task-definition` of the running revision) within 10, 10 and 12 minutes, `config.json` and `index.html` are unchanged, and the smoke check passes (run links and times in the PR).
- [ ] AC3: Frontend drill: the SPA serves the previous zip within 5 minutes, the task definition revisions of all three services are unchanged, and the smoke points of 17.11 pass (run link and time in the PR).
- [ ] AC4: Alarm rollback: with `fa-api-5xx` forced to ALARM during a deploy, the `api` deployment rolls back to the last COMPLETED revision within 10 minutes (`aws ecs describe-services` output in the PR); the alarm is back to OK.
- [ ] AC5: Bad image in the demo, backend: the `deploy-demo` run is red and every changed service runs the previous digest again within the 15.5 time (run link in the PR).
- [ ] AC6: Bad frontend build in the demo: the failed smoke check rolls the SPA back by itself within 5 minutes and the backend does not change (run link in the PR).
- [ ] AC7: Every object meets its time; the gate result (pass or fail) is written in `docs/runbooks/launch-gate.md` (diff in the PR).
