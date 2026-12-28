---
key: "E9-T5"
title: "Run the demo drills: rollback, reindex, erasure, TTL reaper"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T4", "E7-T20", "E7-T21", "E7-T22", "E7-T23", "E7-T24", "E7-T25"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone"]
issue: {"repo":"Keshav0375/FinAdvisor","number":529,"id":7324020185,"node_id":"I_kwDOSfd6OM8AAAABtIut2Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/529"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
On the live demo, drill auto destroy, the TTL reaper, rollback, secret change, one-side deploys, reindex and erasure.
Correct the release runbook where the drill shows a difference.

## Description
Arch: [14.8](../../../arch/deep-dive/14-delivery-workflows.md#148-release-and-rollback), [15.5](../../../arch/deep-dive/15-images-and-rollback.md#155-rollback-per-object), [15.6](../../../arch/deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits), [17.11](../../../arch/deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone), [14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052). Runbook: `docs/runbooks/release-and-rollback.md` (E7-T21, E7-T22).

Keshav starts every step. CI runs the workflows; the reaper runs on its schedule.
Cost (ESTIMATE): about $0.19 for each env hour, plus a few cents of model calls. Envs `<d1>`, `<d2>`, `<d3>`, `<d4>` are throwaway; `<env>` is the main drill env (the E9-T4 env, or a new `env-up`). Never leave one up.
The drills dispatch `deploy-demo.yml` (inputs `env_id`, `manifest`, `scope`, `frontend_sha`; E7-T21, E7-T22); it calls `deploy-backend.yml` or `deploy-frontend.yml`.
`$BUCKET` is the bootstrap bucket.

1. Bad `api` image: on a throwaway branch `drill/bad-api`, make the `api` health check fail (never merge it). Run `gh workflow run env-up.yml --ref drill/bad-api -f env_id=<d1> -f corpus=skeleton -f fail_at=index -f keep_on_fail=true`. Its `_build.yml` part pushes the images and uploads `images.json`; keep the run id (ASSUMPTION: this is how a bad image gets a run id). The pushed `fa-api` image is the bad `api` image of step 5: `_build.yml` runs beside `infra.yml`, so it finishes before the forced failure, and ECR (in `bootstrap`) keeps the image after destroy. Do the AC1 checks, then `gh workflow run env-down.yml -f env_id=<d1>`.
2. `gh workflow run env-up.yml -f env_id=<d2> -f corpus=skeleton -f fail_at=index -f keep_on_fail=false` (AC2).
3. `gh workflow run env-up.yml -f env_id=<d3> -f corpus=skeleton -f ttl_hours=1`. Do nothing; wait for the reaper (AC3).
4. On `<env>`: run `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=all` once (AC15), and once more if the env then has only one deploy.
5. `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=new:<run id of step 1> -f scope=all` (AC4, AC5).
6. List version ids with `aws s3api list-object-versions --bucket $BUCKET --prefix releases/<env>.json`. Deploy an earlier version id, then `current` (AC7).
7. Secret drill: by the runbook, add `v2` to `secret_versions`, set `secret_current`, `gh workflow run infra.yml -f env_id=<env>`, `deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=backend`. Then set `secret_current` back in git and repeat (AC8).
8. Backend alone: note the present manifest version id, then `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=new:<run id> -f scope=backend`, where `<run id>` is the run id of `gh workflow run env-up.yml -f env_id=<d4> -f corpus=skeleton -f fail_at=index -f keep_on_fail=false` on a newer master sha (if `master` has not moved since `<env>` was deployed, merge a commit first). To roll back, run it with `-f manifest=<noted version id> -f scope=backend` (AC9).
9. Frontend alone: `gh workflow run deploy-demo.yml -f env_id=<env> -f manifest=current -f scope=spa -f frontend_sha=<newer master sha>`, then the same with `-f frontend_sha=<previous sha>`. Then run `deploy-demo.yml -f env_id=<env> -f scope=spa -f manifest=<earlier version id>` once (AC10, AC11).
10. `gh workflow run reindex-drill.yml -f env_id=<env>`; during the flip send searches in the UI (AC12).
11. `gh workflow run erasure-drill.yml -f env_id=<env>` (AC13).
12. Correct the runbook by PR if needed (AC14). Run `env-down.yml` for `<env>` unless E9-T6 follows at once, and check the old revisions (AC6).

**If a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. Merge it, then run the step again. E9 writes no feature, test or workflow code. After a failed drill, check that no env stays up (`sweep.yml`).

## Tests
No new test code. Used: `scripts/smoke/deploy_check.py` (E7-T23) inside `_deploy`; `scripts/infra/reaper.py` (E7-T20); `scripts/infra/manifest.py` (E7-T15); `scripts/infra/contract_check.py` and `tests/infra/test_deploy.py::test_rollback_at_spa` (frontend half of the deploy, E7-T22). The drill workflows are E7-T25; the erasure CLI is E7-T24.

## Acceptance criteria
- [ ] AC1: Given `env-up` with `fail_at=index`, then `index.yml` is red, no later job runs, no manifest exists (`aws s3api head-object --bucket $BUCKET --key releases/<d1>.json` returns 404), and with `keep_on_fail=true` `env-down` does not run. Proof: run link.
- [ ] AC2: Given the same with `keep_on_fail=false`, then `env-down` runs by itself and `sweep` is green. Proof: both run links.
- [ ] AC3: Given the env with `ttl_hours=1`, then after 1 h the cron run of `ttl-reaper.yml` (every 30 min) dispatches `env-down`, and `sweep` is green. Proof: run links.
- [ ] AC4: Given the bad `api` image of step 5 (`migrate` and `schema-check` pass, the health check fails), then the run is red, `aws ecs describe-services` shows each service on the last good digest, `terraform plan` of `app` and `jobs` shows no changes, and `GET <url>/v1/me` without a token returns 401. Record what `terraform plan` showed right after the automatic ECS rollback (provider behaviour UNCONFIRMED) and the rollback time. Proof: run link and outputs.
- [ ] AC5: Given that bad deploy, then the circuit breaker returns the service to the previous task definition; and when the `kong` task stops (step 6 or 8), its log shows the stop signal and a clean `kong quit`. Proof: log lines.
- [ ] AC6: Given two good deploys, then `aws ecs list-task-definitions --status ACTIVE` still lists the older revisions (`skip_destroy`); after `env-down` it lists none for the env. Proof: both outputs.
- [ ] AC7: Given `deploy-demo` with `manifest=<earlier version id>`, then the services run the digests of that version; with `manifest=current` each service has a new revision with the same digests (`aws ecs describe-task-definition`). The demo takes the `images.json` of a `_build.yml` run as `new` and needs no gate report. Proof: outputs.
- [ ] AC8: Given `secret_current` set back in git (within the 7-day window), then `terraform plan` shows new task definition revisions that read the old parameter name, and after `_deploy` the smoke check passes. Proof: plan and run link.
- [ ] AC9: Given `deploy-demo` with `scope=backend` (`deploy-backend.yml` alone), then it runs `jobs`, `migrate`, `schema-check`, `kong` + smoke check, `api` + smoke check (demo: no `worker` service), the new digests run, and `config.json` and the S3 files of the frontend do not change. Proof: run link, `curl <url>/config.json` before and after.
- [ ] AC10: Given `deploy-demo` with `scope=spa` (`deploy-frontend.yml` alone), then the zip `releases/spa/<sha>.zip` is stored before the upload and built once for that sha, `config.json` shows the new release, and `aws ecs describe-services` shows the same task definitions as before. A rollback (the previous sha, or `deploy-demo` with a version id) reads the stored zip and builds nothing. Proof: run links and outputs.
- [ ] AC11: Given the rollback of step 9, then the previous frontend runs against the present api: login and one cited answer work in the browser, and the backend digests are unchanged. A failed frontend deploy rolls back the frontend only (`pytest tests/infra/test_deploy.py::test_rollback_at_spa` passes on the deployed sha). Proof: screenshot and output.
- [ ] AC12: Given `reindex-drill`, then it is green, the report shows the flip and the rollback, and a search request during the flip does not fail. Proof: run link and report.
- [ ] AC13: Given `erasure-drill`, then it is green and the report shows 0 rows for the subject and 0 S3 keys with its id. Proof: run link and report.
- [ ] AC14: The live drill with `deploy-demo` covered a bad image, the `skip_destroy` proof, a deploy of an earlier version id, `manifest=current` and a reverted `secret_current`. Each difference from `docs/runbooks/release-and-rollback.md` is corrected there. Proof: PR link, or a note that there is no difference.
- [ ] AC15: Given `scope=all` (step 4, a good run; run one such deploy even if the env already has two), then the order is `jobs` apply, `migrate`, `schema-check`, `kong` + smoke check, `api` + smoke check, then the frontend (copy the zip of the sha, invalidate `index.html`), and `env=demo` names no `worker` service. Proof: the job order in the run.
