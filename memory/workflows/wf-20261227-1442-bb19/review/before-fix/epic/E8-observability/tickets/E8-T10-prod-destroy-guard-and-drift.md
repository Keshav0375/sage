---
key: "E8-T10"
title: "Add the prod destroy guard and drift check"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E8-T9", "E7-T4", "E7-T17"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#146-env-down-and-sweep-d25", "deep-dive/14-delivery-workflows.md#147-ttl-and-spend-guard-d24-d25", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":495,"id":7315810260,"node_id":"I_kwDOSfd6OM8AAAABtA5n1A","url":"https://github.com/Keshav0375/FinAdvisor/issues/495"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
No demo destroy tool can act in the prod account, and a drift run shows each difference between prod and the code.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "`env-down`, `sweep` and the reapers refuse to run when the account id is the prod account." ADR-059: "a separate AWS account without destroy tools".

Build:
1. Commit `prod_account_id: null` in `infra/accounts.json` (E7-T13). Build the guard code: with a 12-digit `prod_account_id`, `scripts/infra/guard.py::refuse_prod` stops `env-up`, `env-down`, `sweep`, `cost-check` and both reapers. Test it with a test copy of the file.
2. Drift: add the prod part to the drift workflow of E7-T4, with the prod `plan-ro`. It plans `bootstrap`, `dns-prod`, `core`, `edge`, and `jobs` and `app` only when `releases/prod.json` exists (their digests come from it). A stack that was never applied is skipped (ASSUMPTION). A difference makes the job red.

Failure: a wrong account id stops the workflow before any AWS write; a difference makes the drift job red and changes nothing.

Out of scope: the account, roles, IAM Deny and image repos (E8-T9); fixing a difference. Live run: E9-T7 (also the real prod account id and the reaper Lambda rebuild, if E7-T20 made one).

## Tests
- Unit: none. The guard code exists; its tests are under Plan / workflow.
- Integration: none. No code touches Postgres, Valkey, Kong or S3.
- Plan / workflow: `tests/infra/test_guard.py`, `tests/infra/test_drift_workflow.py`

## Acceptance criteria
- [ ] Given `infra/accounts.json`, then `prod_account_id` is `null` or a 12-digit string; given a copy of the file with a 12-digit prod id, `refuse_prod` with that id exits non-zero (`tests/infra/test_guard.py::test_committed_prod_id`).
- [ ] Given the drift workflow and no `releases/prod.json`, then its prod job uses `plan-ro`, needs no approval and plans neither `jobs` nor `app`; it plans with `-detailed-exitcode`, so a difference makes the job red (`tests/infra/test_drift_workflow.py::test_prod_part`).
- [ ] Given a stubbed `aws` CLI whose `get-caller-identity` returns the prod id of a test copy of `infra/accounts.json`, when `env-down` runs, then it exits non-zero and makes no other AWS call (`tests/infra/test_guard.py::test_env_down_stops_in_prod`).
