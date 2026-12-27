---
key: "E8-T13"
title: "Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T9", "E8-T11", "E7-T7", "E8-T3", "E8-T10", "E8-T12"]
arch_refs: ["deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "decision-logs.md#adr-059-two-profiles-demo-and-prod", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain"]
issue: null
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The `app` stack with `profile=prod` runs equal tasks in 2 zones that scale on CPU and have a floor in working hours.

## Description
For: prod profile. The demo works without this ticket. Why (07 7.0): "CPU target 50% (ESTIMATE), plus a scheduled floor for 12 h on working days (1 h before to 1 h after the 10 business hours)... No scale-in protection: it blocks deploys. One api process per vCPU."

| Tasks (Fargate ARM, ESTIMATE) | L1 | L2 | L3 |
|---|---|---|---|
| Size | 1 vCPU / 2 GB | 2 vCPU / 4 GB | 2 vCPU / 4 GB |
| Peak floor / off-hours | 2 / 2 | 4 / 2 | 12 / 2 |
| Maximum | 3 (ASSUMPTION) | 6 (ASSUMPTION) | 18 |

Build the `prod` values of `terraform/app/` (`load_step` as E8-T11):
1. Task = `kong`, `api`, `worker`. No `valkey` container. `VALKEY_URL` from the E8-T11 parameter, `DB_POOL_SIZE=10` (per process), `API_WORKERS` = the vCPU count.
2. FinAdvisor code: add setting `API_WORKERS` (default 1) in `backend/src/config.py` and use it in `src/entrypoint.py::run_api` (today `workers=1` is fixed). The demo keeps 1.
3. Service in the public subnets of 2 zones (public IP for outbound, inbound from the ALB only). Circuit breaker with rollback, rolling 100% / 200%, `stopTimeout=120`, `deregistration_delay=120`.
4. Target tracking on service CPU 50%. A scheduled action raises the minimum to the peak floor Monday to Friday, 07:00 to 19:00, and lowers it to 2 after (times and `business_timezone=America/New_York` are variables, ASSUMPTION).
5. ALB in 2 zones: HTTPS 443 only, `certificate_arn` variable (required for prod; E8-T19 makes the certificate), CloudFront prefix list and `X-Origin-Verify` as E7-T9, no port 80.
6. Logs 30 days.
7. Erasure replay (E8-T8, E8-T7): the `api` task role can `s3:GetObject` on `erasure/replay-done/*` in the persist bucket (read only, no other write); `api` has `PERSIST_BUCKET` (the E8-T9 bucket) and `ERASURE_REPLAY_SINCE` from variable `erasure_replay_since`, default empty (no check). The operator sets it on a restored environment before traffic is switched.

If the load test (E8-T22) shows more than 250 ms CPU per turn, raise the L3 floor to 18.

Out of scope: certificate, CloudFront and WAF (E8-T19), alarms (E8-T14), deploy (E8-T16).

## Acceptance criteria
- [ ] Given the prod plan JSON, then the task has exactly `kong`, `api`, `worker`, `DB_POOL_SIZE=10` and secret `VALKEY_URL`; the demo test `test_app_plan.py::test_one_service_four_containers` still passes (`tests/infra/test_app_prod_plan.py::test_prod_task`).
- [ ] Given `load_step` L1, L2, L3, then task size, `API_WORKERS`, minimum, maximum and scheduled floor match the table (`test_app_prod_plan.py::test_load_steps`).
- [ ] Given the prod plan JSON, then there is one CPU target tracking policy at 50, two scheduled actions with the timezone, and no task scale-in protection (`test_app_prod_plan.py::test_autoscaling`).
- [ ] Given the prod plan JSON, then the service uses subnets in 2 zones, the only listener is 443 with the certificate, and a missing `certificate_arn` fails validation (`test_app_prod_plan.py::test_https_two_zones`).
- [ ] Given `API_WORKERS=2`, then `run_api` starts uvicorn with 2 workers; unset gives 1 (`backend/tests/unit/test_entrypoint.py::test_api_workers`).
- [ ] Given the prod plan JSON, then the `api` task role reads `erasure/replay-done/*` and cannot write it, and `api` has `PERSIST_BUCKET` and an empty `ERASURE_REPLAY_SINCE` by default (`test_app_prod_plan.py::test_erasure_replay_settings`).
- [ ] Given the first real deploy (E8-T16), then `aws ecs describe-tasks` shows healthy tasks in 2 availability zones (output in the PR).
