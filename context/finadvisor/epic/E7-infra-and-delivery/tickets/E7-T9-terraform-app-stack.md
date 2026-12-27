---
key: "E7-T9"
title: "Terraform app: one ECS service, kong/api/worker task, ALB"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T6", "E7-T7", "E2-T14"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/04-components-and-responsibilities.md#42-alb-d22", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-040-aws-target-platform-on-the-free-plan", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain"]
issue: {"repo":"Keshav0375/FinAdvisor","number":368,"id":7043447243,"node_id":"I_kwDOSfd6OM8AAAABo9J5yw","url":"https://github.com/Keshav0375/FinAdvisor/issues/368"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the per-env `app` stack: one ECS Fargate ARM service with a four-container task (kong, api, worker, valkey) behind an ALB with idle timeout 300 s that accepts only CloudFront.

## Description
Why (14.4): "`app`: ONE service `app` (one Fargate ARM task, 1 vCPU / 2 GB: kong, api, worker, valkey) on the `core` cluster with its own 4-container task definition, drain 120 s, stop timeout 120 s, ALB, alarms". And 8.3: "ALB: security group allows only the CloudFront origin-facing prefix list; a listener rule requires the secret header from CloudFront (header value in SSM); any other request gets 403. Task: task SG inbound from the ALB SG only ... tasks sit in public subnets with a public IPv4 because there is no NAT."

Build `terraform/app/` (state `envs/<env_id>/app.tfstate`, reads `core` outputs by remote state):
1. Task definition `app`, `ARM64`, 1 vCPU / 2 GB, containers `kong` (image `fa-kong:<sha>` by digest, listener 8000, status 8100), `api` (127.0.0.1:API_PORT), `worker` (api image, worker command) and `valkey` (Valkey 8, the same image digest as the compose service of E2-T8), on localhost; env and `secrets` from SSM; ECS circuit breaker on with rollback.
   - `kong` `secrets`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`.
   - `api` and `worker` `secrets`: `KONG_LLM_API_KEY` (same SSM parameter), the Langfuse keys, the DB password. Environment: `KONG_LLM_BASE_URL=http://localhost:8000/llm`. No `OPENAI_API_KEY`: they call Kong on localhost and no code calls a provider. Both also get the secret `VALKEY_URL` (the SSM SecureString of E7-T6, `redis://localhost` in the demo). `DB_POOL_SIZE=5`.
   - `api` has an ECS container health check on `/readyz` (`http://127.0.0.1:API_PORT/readyz`), so an unready api makes the task unhealthy.
   - `valkey`: command `valkey-server --bind 127.0.0.1 --maxmemory 128mb --maxmemory-policy volatile-lru --save "" --appendonly no` (no disk, localhost only), no secrets, no port open to the ALB, `essential=false` (ASSUMPTION: a Valkey error never fails a turn, arch 04 4.13).
   - Every container has `stopTimeout=120`, and the target group has `deregistration_delay=120` (drain), because SIGTERM comes after the drain (ADR-063).
2. ECS service `app`, `desired_count=1`, public subnets, public IPv4, task SG ingress from the ALB SG only on 8000.
3. ALB (HTTP :80), idle timeout 300 s, target group to Kong :8000 with health check through Kong to `/healthz` (04.2: "Health check `/healthz`"); ALB SG ingress only from the `com.amazonaws.global.cloudfront.origin-facing` managed prefix list; listener default action fixed 403; the only forward rules require header `X-Origin-Verify` equal to the SSM value and a path of `/v1/*`, `/healthz` or `/readyz`. No rule forwards `/llm/*`.
4. Outputs: ALB DNS name, service name, task definition ARN (for rollback in E7-T18).

Out of scope: CloudFront (E7-T10), CloudWatch alarms and dashboards (E8), image build (E7-T11).

## Acceptance criteria
- [ ] Given the plan JSON, then exactly one `aws_ecs_service`, one task definition with 4 containers, `cpu=1024`, `memory=2048`, `runtime_platform.cpu_architecture=ARM64` and `idle_timeout=300` on the ALB (`tests/infra/test_app_plan.py::test_one_service_four_containers`, `::test_alb_idle_300`).
- [ ] Given the SG rules, then the ALB SG ingress source is only the CloudFront prefix list and the task SG ingress source is only the ALB SG (`test_app_plan.py::test_sg_chain`).
- [ ] Given the plan JSON, then only `kong` has `OPENAI_API_KEY`; `api` and `worker` have `KONG_LLM_API_KEY` and no `OPENAI_API_KEY`; `kong` has `KONG_OFFLINE_ROUTE_ENABLED=false`; `api` has a health check that calls `/readyz` (`test_app_plan.py::test_secret_split`, `::test_api_readyz_healthcheck`).
- [ ] Given the plan JSON, then the listener default action is a fixed 403, every forward rule requires `X-Origin-Verify` and matches only `/v1/*`, `/healthz` or `/readyz`, no rule forwards `/llm/*`, and the ALB SG source is only the CloudFront prefix list (`test_app_plan.py::test_llm_never_forwarded`).
- [ ] Given the plan JSON, then the `valkey` container has the command of item 1 and no secrets, `api` and `worker` have the secret `VALKEY_URL`, every container has `stopTimeout=120` and the target group `deregistration_delay=120` (`tests/infra/test_app_plan.py::test_valkey_and_drain`).
- [ ] Given a built env, then `aws elbv2 describe-target-health` reports the target `healthy` and `aws ecs describe-tasks` reports the `api` container `healthStatus=HEALTHY` (commands and output in the PR).
- [ ] Given a task image that fails its health check, then the ECS circuit breaker rolls the service back to the previous task definition (documented test in the PR using a deliberately bad digest).
