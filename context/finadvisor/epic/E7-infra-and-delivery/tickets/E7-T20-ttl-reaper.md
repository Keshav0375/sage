---
key: "E7-T20"
title: "TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T17", "E7-T2"]
arch_refs: ["deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "decision-logs.md#adr-059-two-profiles-demo-and-prod"]
issue: {"repo":"Keshav0375/FinAdvisor","number":373,"id":7043451977,"node_id":"I_kwDOSfd6OM8AAAABo9KMSQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/373"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the TTL reaper: a GitHub cron that dispatches `env-down` for any env past its TTL, and a bootstrap Lambda at TTL + 2 h only if E7-T2 enabled it.

## Description
Why ([14.7](../../../arch/deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25)): "1 | GitHub `schedule` cron every 30 min reads `registry/` and dispatches `env-down` for any env past TTL | always. 2 | Bootstrap Lambda on an EventBridge schedule sets every ECS service of the env to 0, and deletes all its ALBs (by the `env` tag) and RDS at TTL + 2 h, so a down GitHub still stops billing | only if Lambda and EventBridge pass the free-plan spike". A forgotten env costs about $0.19 an hour (ESTIMATE).

Prod account guard: both reaper layers first call `scripts/infra/guard.py::refuse_prod` with `infra/accounts.json` (E7-T13; the Lambda package carries a copy of the file). In the prod account they exit non-zero and dispatch or delete nothing.

Build:
1. `.github/workflows/ttl-reaper.yml`: `schedule: */30 * * * *` and dispatch; lists `registry/*.json` in the bootstrap bucket (`env-admin` role), and for each entry with status `building` or `up` and `now > created_at + ttl_hours` dispatches `env-down` with `env_id`. Pure decision logic in `scripts/infra/reaper.py::expired(entries, now)`.
2. Only if the E7-T2 ADR-052 addendum says `reaper_layer2 = enabled`: add to `terraform/bootstrap/` a Python Lambda (arm64) plus an EventBridge schedule (rate 30 min) that, for entries past TTL + 2 h and not `destroyed`, sets the desired count of every ECS service of the env to 0 and deletes all its ALBs (public and internal) and its RDS instance, found by the `env` tag. Role scoped by tag. It is part of `bootstrap`; the apply is in E9-T2. If `disabled`, add nothing and write that line in `terraform/README.md`.

Out of scope: the destroy logic itself (E7-T17).

live run: E9-T5.

## Tests
- Unit: `tests/infra/test_reaper.py`
- Integration: `tests/infra/test_reaper.py` (registry in moto S3, stubbed AWS calls)
- Plan / workflow: `tests/infra/test_reaper.py`, `tests/infra/test_workflows.py`

## Acceptance criteria
- [ ] Given registry entries (one past TTL, one inside, one `destroyed`), when `expired()` runs, then only the first is returned (`tests/infra/test_reaper.py::test_expired_selection`).
- [ ] Given a moto registry with an entry of `ttl_hours=1` created 2 h ago and a stubbed `gh`, when the cron script runs, then it dispatches `env-down` once with that `env_id`; for an entry inside its TTL it dispatches nothing (`tests/infra/test_reaper.py::test_cron_dispatches_env_down`).
- [ ] Given `ttl-reaper.yml`, then it has the schedule `*/30 * * * *` and a manual dispatch, the permission to dispatch `env-down`, a concurrency group and a time limit (`tests/infra/test_workflows.py::test_reaper_schedule`).
- [ ] Given `reaper_layer2 = enabled`, then the bootstrap plan has one Lambda and one schedule rule (`tests/infra/test_reaper.py::test_plan_layer2`), and with two ECS services, two ALBs and two RDS instances where one env is expired, the handler stops and deletes only that env's (`::test_lambda_scoped_by_tag`, two of each per env).
- [ ] Given `reaper_layer2 = disabled`, then the bootstrap plan has no Lambda and `grep -c reaper_layer2 terraform/README.md` is at least 1 (`tests/infra/test_reaper.py::test_plan_without_layer2`).
- [ ] Given the prod account id, when the cron script or the Lambda handler runs with an expired entry, then nothing is dispatched or deleted and it fails (`tests/infra/test_reaper.py::test_refuses_prod`).
- [ ] Given the cron workflow, then it has no AWS access key and uses the OIDC role (`tests/infra/test_workflows.py::test_reaper_oidc_only`).
