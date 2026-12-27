---
key: "E7-T15"
title: "TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T11", "E7-T3"]
arch_refs: ["deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/14-delivery-workflows.md#149-failure-modes", "deep-dive/14-delivery-workflows.md#1410-done-checks", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-052-delivery-dispatch-workflows-ttl-destroy-and-sweep", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "decision-logs.md#adr-059-two-profiles-demo-and-prod"]
issue: {"repo":"Keshav0375/FinAdvisor","number":373,"id":7043451977,"node_id":"I_kwDOSfd6OM8AAAABo9KMSQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/373"}
branch: null
pr: null
updated: "2026-12-26"
---
## Summary
Add the TTL reaper: a GitHub cron that dispatches `env-down` for any env past its TTL, and a bootstrap Lambda at TTL + 2 h only if E7-T3 enabled it.

## Description
Why (14.7): "Layer 1: GitHub `schedule` cron every 30 min reads `registry/` and dispatches `env-down` for any env past TTL (always). Layer 2: Bootstrap Lambda on an EventBridge schedule deletes the ECS service, ALB and RDS at TTL + 2 h, so a down GitHub still stops billing (only if Lambda and EventBridge pass the free-plan spike (dev 5); otherwise layer 1 + the two Budgets only)."

Prod account guard: both reaper layers first call `scripts/infra/guard.py::refuse_prod` with `infra/accounts.json` (E7-T10; the Lambda package carries a copy of the file). In the prod account they exit non-zero and dispatch or delete nothing.

Build:
1. `.github/workflows/ttl-reaper.yml`: `schedule: */30 * * * *` and dispatch; lists `registry/*.json` in the bootstrap bucket (`env-admin` role), and for each entry with status `building` or `up` and `now > created_at + ttl_hours` dispatches `env-down` with `env_id`. Pure decision logic in `scripts/infra/reaper.py::expired(entries, now)`.
2. Only if the E7-T3 ADR-052 addendum says `reaper_layer2 = enabled`: add to `terraform/bootstrap/` a Python Lambda (arm64) plus an EventBridge schedule (rate 30 min) that, for entries past TTL + 2 h and not `destroyed`, sets the ECS service desired count to 0 and deletes the ALB and RDS instance of that env by tag. Role scoped by tag. If `disabled`, add nothing and write that line in `terraform/README.md`.

Out of scope: the destroy logic itself (E7-T11).

## Acceptance criteria
- [ ] Given registry entries (one past TTL, one inside, one `destroyed`), when `expired()` runs, then only the first is returned (`tests/infra/test_reaper.py::test_expired_selection`).
- [ ] Given a real env created with `ttl_hours=1`, when the cron has run after 1 h, then `env-down` was dispatched by the reaper and the sweep is green (run links in the PR).
- [ ] Given `reaper_layer2 = enabled`, then the plan has one Lambda and one schedule rule, and the Lambda unit test deletes only resources tagged with an expired `env` (`tests/infra/test_reaper.py::test_lambda_scoped_by_tag`); given `disabled`, then the bootstrap plan has no Lambda.
- [ ] Given the prod account id, when the cron script or the Lambda handler runs with an expired entry, then nothing is dispatched or deleted and it fails (`tests/infra/test_reaper.py::test_refuses_prod`).
- [ ] Given the cron workflow, then it contains no AWS access key and uses the OIDC role (`test_workflows.py::test_reaper_oidc_only`).
