---
key: "E7-T21"
title: "Add the 80-smoke script and the smoke check step of _deploy"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T13", "E7-T14", "E7-T20", "E2-T10", "E4-T10"]
arch_refs: ["deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/15-images-and-rollback.md#155-rollback-per-object", "deep-dive/15-images-and-rollback.md#156-deploy-order-and-limits", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/08-security-and-privacy.md#84-secrets-and-keys-d23", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "decision-logs.md#adr-074-rollback-per-object-and-deploy-order"]
issue: {"repo":"Keshav0375/FinAdvisor","number":492,"id":7315807887,"node_id":"I_kwDOSfd6OM8AAAABtA5ejw","url":"https://github.com/Keshav0375/FinAdvisor/issues/492"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Replace the first smoke check of `_deploy` with a real question check and prove rollback on a built demo env.

## Description
Why ([14.8](../../../arch/deep-dive/14-delivery-workflows.md#148-release-and-rollback)): E7-T20 ships `_deploy` with a first smoke check only; this ticket replaces the body of `scripts/smoke/deploy_check.py` and proves rollback live.

Build:
1. Smoke check, `scripts/smoke/deploy_check.py` (reuses the login and SSE code of E9-T2): in the demo, the seeded demo firm user. One fixed question through CloudFront that holds the run id and the step name, so the answer cache cannot serve it. It needs a `citation` and `done`, not `degraded`, and a new ledger row. The row is checked by the `smoke-ledger-check` run-task (definition in `jobs`, E7-T9), by `turn_id`, as `fa_app`, with the tenant of the smoke user (ASSUMPTION). Build its code `backend/src/ops/smoke_ledger_check.py` (name ASSUMPTION) and add the subcommand `jobs smoke-ledger-check` to `backend/src/entrypoint.py` (the `command` of the definition, E7-T9; the run passes `turn_id` and the tenant in the command override, ASSUMPTION); it only reads.
2. Live drill with `deploy-demo` on a built demo env: a bad image, the `skip_destroy` proof, a deploy of an earlier version id, `manifest=current`, and a reverted `secret_current` value. If the drill shows a difference from `docs/runbooks/release-and-rollback.md` (E7-T20), correct the runbook.

Out of scope: `_deploy`, `deploy-demo`, the rollback logic, the schema image file and the runbook text (E7-T20); image promotion, signing and verify (E8-T17); `deploy-prod` and alarm rollback (E8-T18).

## Acceptance criteria
- [ ] Given recorded runs with no `citation`, with `degraded`, or with no ledger row for the `turn_id`, then the smoke check fails (`tests/smoke/test_deploy_check.py::test_fail_cases`).
- [ ] Given two smoke questions that differ only in run id or step name, then their answer-cache keys differ after redaction and normalising (`backend/tests/test_smoke_cache_key.py::test_run_id_changes_key`).
- [ ] Given a migrated database with one ledger row, when `smoke_ledger_check` runs as `fa_app`, then it exits 0 for that `turn_id` and non-zero for an unknown one (`backend/tests/integration/test_smoke_ledger_check.py::test_row_found`).
- [ ] Given a built env, when `gh workflow run deploy-demo.yml -f env_id=<id> -f manifest=new:<run id of a bad api image> -f scope=all` with a bad api image (`jobs migrate` and `schema-check` pass, the `api` health check fails), then the run is red, `aws ecs describe-services` shows each service on the last good digest, `terraform plan` of `app` and `jobs` shows no changes, and `/v1/me` without a token returns 401. The PR records what `terraform plan` showed right after the automatic ECS rollback (provider behaviour is UNCONFIRMED) and the rollback time.
- [ ] Given that env after two good deploys, then `aws ecs list-task-definitions --status ACTIVE` still lists the older revisions (`skip_destroy`); after `env-down` it lists none for the env (output in the PR).
- [ ] Given `deploy-demo` with `manifest=<earlier version id>`, then the services run the digests of that version; with `manifest=current` each service has a new revision with the same digests (`aws ecs describe-task-definition` output in the PR).
- [ ] Given `secret_current` set back in git, then `terraform plan` shows new task definition revisions that read the old parameter name, and after `_deploy` the smoke check passes (demo drill, output in the PR).
