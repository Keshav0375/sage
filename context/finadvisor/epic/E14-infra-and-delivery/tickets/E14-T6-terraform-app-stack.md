---
key: "E14-T6"
title: "Terraform app: one ECS service, kong/api/worker task, ALB"
epic: "E14"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E14-T5", "E2-T5"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/04-components-and-responsibilities.md#42-alb-d22", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "decision-logs.md#adr-040", "decision-logs.md#adr-041"]
issue: {"repo":"Keshav0375/FinAdvisor","number":368,"id":7043447243,"node_id":"I_kwDOSfd6OM8AAAABo9J5yw","url":"https://github.com/Keshav0375/FinAdvisor/issues/368"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Create the per-env `app` stack: one ECS Fargate ARM service with a three-container task (kong, api, worker) behind an ALB with idle timeout 300 s that accepts only CloudFront.

## Description
Why (14.4): "`app`: ONE service `app` (one Fargate ARM task, 1 vCPU / 2 GB: kong, api, worker) on the `core` cluster with its own 3-container task definition, ALB, alarms." And 8.3: "ALB: security group allows only the CloudFront origin-facing prefix list; a listener rule requires the secret header from CloudFront (header value in SSM); any other request gets 403. Task: task SG inbound from the ALB SG only ... tasks sit in public subnets with a public IPv4 because there is no NAT."

Build `terraform/app/` (state `envs/<env_id>/app.tfstate`, reads `core` outputs by remote state):
1. Task definition `app`, `ARM64`, 1 vCPU / 2 GB, containers `kong` (image `fa-kong:<sha>` by digest, listener 8000, status 8100), `api` (127.0.0.1:API_PORT) and `worker` (api image, worker command), on localhost; env and `secrets` from SSM; ECS circuit breaker on with rollback.
2. ECS service `app`, `desired_count=1`, public subnets, public IPv4, task SG ingress from the ALB SG only on 8000.
3. ALB (HTTP :80), idle timeout 300 s, target group to Kong :8000 with health check through Kong to `/healthz` (04.2: "Health check `/healthz`"); ALB SG ingress only from the `com.amazonaws.global.cloudfront.origin-facing` managed prefix list; listener default action fixed 403, a rule forwarding only when header `X-Origin-Verify` equals the SSM value.
4. Outputs: ALB DNS name, service name, task definition ARN (for rollback in E14-T14).
Kong never proxies `/v1/messages`; LLM egress is direct from the api.

Out of scope: CloudFront (E14-T7), CloudWatch alarms and dashboards (E20), image build (E14-T8).

## Acceptance criteria
- [ ] Given the plan JSON, then exactly one `aws_ecs_service`, one task definition with 3 containers, `cpu=1024`, `memory=2048`, `runtime_platform.cpu_architecture=ARM64` and `idle_timeout=300` on the ALB (`tests/infra/test_app_plan.py::test_one_service_three_containers`, `::test_alb_idle_300`).
- [ ] Given the SG rules, then the ALB SG ingress source is only the CloudFront prefix list and the task SG ingress source is only the ALB SG (`test_app_plan.py::test_sg_chain`).
- [ ] Given a built env, when `curl http://<alb_dns>/healthz` is sent without the secret header, then it returns 403; with the header it returns 200 (command and output in the PR; also asserted by `80-smoke` in E14-T11); the 403 check uses `/healthz`.
- [ ] Given a task image that fails its health check, then the ECS circuit breaker rolls the service back to the previous task definition (documented test in the PR using a deliberately bad digest).
