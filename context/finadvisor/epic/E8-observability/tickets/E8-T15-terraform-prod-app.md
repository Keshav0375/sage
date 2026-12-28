---
key: "E8-T15"
title: "Terraform prod app: three services in 2 zones with autoscaling"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T8", "E7-T11", "E8-T3", "E8-T13", "E8-T14"]
arch_refs: ["deep-dive/07-scaling-failure-modes-and-recovery.md#tasks-per-load-step-and-scaling-signal", "deep-dive/07-scaling-failure-modes-and-recovery.md#deploy-drain", "deep-dive/14-delivery-workflows.md#1441-prod-environment-d42-adr-059", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "decision-logs.md#adr-072-three-services-and-scaling-on-open-streams"]
issue: {"repo":"Keshav0375/FinAdvisor","number":500,"id":7315813986,"node_id":"I_kwDOSfd6OM8AAAABtA52Yg","url":"https://github.com/Keshav0375/FinAdvisor/issues/500"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The `app` stack with `profile=prod` runs the services `api`, `kong` and `worker` in 2 zones, and `api` scales on open streams, CPU and a working-day floor.

## Description
For: prod profile. The demo works without this ticket. Why (14.4.1): "three services `api`, `kong`, `worker`, each with its own roles, security group and deploy; spread over 2 zones; autoscaling ([07]) with a scheduled floor on working days; no Valkey container". "No task has a public IP".

| Service (Fargate ARM, vCPU/GB, ESTIMATE) | L1 | L2 | L3 |
|---|---|---|---|
| `api` size | 1/2 | 2/4 | 2/4 |
| `api` scheduled floor / off-hours | 2 / 2 | 4 / 2 | 12 / 2 |
| `api` maximum | 3 (ASSUMPTION) | 6 (ASSUMPTION) | 18 |
| `kong` size, minimum / maximum | 0.5/1, 2 / 2 (ASSUMPTION) | 1/2, 2 / 2 (ASSUMPTION) | 1/2, 2 / 6 |
| `worker` size, count (no autoscaling) | 0.5/1, 1 | 0.5/1, 2 | 0.5/1, 2 |

Build the `prod` values of `terraform/app/` (E7-T11 builds the demo). Variable `load_step` (`L1` default, `L2`, `L3`), changed by a commit (ASSUMPTION).
1. Three services and task definitions in the private app subnets, no public IP. Task roles, execution roles, security groups, target groups and log groups are `core` outputs (E8-T12, E8-T13, E8-T14). `api` registers in the public ALB target group, `kong` in the internal ALB target group.
2. Each service: rolling 100% / 200%, circuit breaker with rollback, `stopTimeout=120`. Deregistration (api 120 s, Kong 90 s) is set on the target groups in `core`.
3. One image variable each for `kong`, `api`, `worker` (`repo@sha256`). `skip_destroy = true` on every task definition. No `ignore_changes`.
4. `api` and `worker` (image `fa-api`): `KONG_LLM_BASE_URL=https://<kong_internal_name (E8-T11 output)>/llm`, `DB_POOL_SIZE=10` (per process), secrets `KONG_LLM_API_KEY`, Langfuse keys, the DB password of the role, `VALKEY_URL`, and `PERSIST_BUCKET` (the E8-T9 bucket). `worker` also has `BRONZE_BUCKET` and `ATHENA_WORKGROUP`. Secret ARNs use `secret_current` (a `core` output). No `OPENAI_API_KEY`. No `valkey` container. `ENV_PROFILE=prod`. Other settings as the demo.
5. `api` also: `API_WORKERS` = vCPU count, `RATE_LIMIT_FUSE_CHAT_PER_MIN=600`, `RATE_LIMIT_FUSE_RESUME_PER_MIN=600`, `RATE_LIMIT_FUSE_OTHER_PER_MIN=1200`, `ERASURE_REPLAY_SINCE` from variable `erasure_replay_since`, default empty (no check; the operator sets it on a restored environment before traffic is switched).
6. `kong` (image `fa-kong`): secrets `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, Langfuse keys, and `KONG_LLM_API_KEY_NEXT` only when that SSM parameter exists (rotation). `KONG_STATUS_LISTEN=0.0.0.0:8100`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000`, `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`, `LANGFUSE_HOST`.
7. Autoscaling. `api`: target tracking on `open_streams` (namespace `FinAdvisor`, dimension `env_id`, statistic Average, target 30 per process: 60 per 2 vCPU task and 30 per 1 vCPU task, divided by `API_WORKERS`; ESTIMATE, the load test E9-T10 sets the final value) and target tracking on CPU 50%. A scheduled action sets the floor Monday to Friday 07:00 to 19:00 and lowers it to 2 after (times and `business_timezone=America/New_York` are variables, ASSUMPTION). `kong`: CPU 50% (ESTIMATE). No scale-in protection. No policy on ALB request count.
8. FinAdvisor code: setting `API_WORKERS` (default 1) in `backend/src/config.py` and `.env.example` (add it if E2-T16 did not), used by `src/entrypoint.py::run_api` (today `workers=1` is fixed). The fuse of each process is the per-task value / `API_WORKERS`. The demo keeps 1.
9. An apply makes no `desired_count` change, with no `ignore_changes`; the build states the method in the PR.

Failure: a task that does not become healthy is rolled back by the circuit breaker. With one zone lost, the other tasks serve until new tasks start.

Out of scope: ALBs, certificates, roles (`core`), alarms (E8-T16), alarm rollback (E8-T18), metric emission (E8-T3). Live run: E9-T7.

## Tests
- Unit: `backend/tests/test_entrypoint.py`
- Integration: none. The fuse is in process; the change does not touch Postgres, Valkey, Kong or S3 code.
- Plan / workflow: `tests/infra/test_app_prod_plan.py`

## Acceptance criteria
- [ ] Given the prod plan JSON, then there are services `api`, `kong`, `worker` with one container each (plus a sidecar only if E8-T2 adds one), no `valkey`, subnets in 2 zones, `assign_public_ip=false`, 100/200, circuit breaker rollback and `stopTimeout=120`; the demo plan tests of E7-T11 still pass (`tests/infra/test_app_prod_plan.py::test_three_services`).
- [ ] Given the prod plan JSON, then only `kong` has `OPENAI_API_KEY`, `api` and `worker` have `ENV_PROFILE=prod`, `DB_POOL_SIZE=10` and `KONG_LLM_BASE_URL` with `https://` and `/llm` whose host equals `kong_internal_name`, `api` and `worker` have `PERSIST_BUCKET`, `worker` has `BRONZE_BUCKET` and `ATHENA_WORKGROUP`, secret ARNs use `secret_current`, `kong` has `KONG_LLM_API_KEY_NEXT` only when it exists, the items 5 and 6 values are set and `ERASURE_REPLAY_SINCE` is empty (`test_app_prod_plan.py::test_env_and_secrets`).
- [ ] Given `load_step` L1, L2, L3, then sizes, `API_WORKERS`, minimum, maximum and floor match the table (`test_app_prod_plan.py::test_load_steps`).
- [ ] Given the prod plan JSON, then `api` has two target tracking policies (`open_streams` Average 30, CPU 50) and two scheduled actions with the timezone, `kong` has one CPU policy, `worker` none, and there is no scale-in protection (`test_app_prod_plan.py::test_autoscaling`).
- [ ] Given `API_WORKERS=2`, then `run_api` starts uvicorn with 2 workers and each process has a chat fuse of 300; unset gives 1 worker and 600 (`backend/tests/test_entrypoint.py::test_api_workers`).
- [ ] Given the plan files, then each task definition has `skip_destroy = true` and the stack has no `ignore_changes` (`test_app_prod_plan.py::test_digest_ownership`).
- [ ] Given a running count higher than the minimum, when a second apply is planned, then the plan does not lower it (ESTIMATE, not proved on AWS; `test_app_prod_plan.py::test_apply_keeps_count`).
