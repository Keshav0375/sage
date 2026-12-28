---
key: "E7-T10"
title: "Terraform core: both ALBs, listeners and rules"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/04-components-and-responsibilities.md#42-alb-d22", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/07-scaling-failure-modes-and-recovery.md#deploy-drain", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb", "decision-logs.md#adr-075-demo-runs-the-real-kong-path"]
issue: {"repo":"Keshav0375/FinAdvisor","number":489,"id":7315805777,"node_id":"I_kwDOSfd6OM8AAAABtA5WUQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/489"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the public and the internal ALB, their listeners, rules and target groups to `terraform/core/`.

## Description
Why (08 8.3): "user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI". The ALBs are in `core`, so that `edge` and `app` can both use them.

The security groups come from E7-T7. Build in `terraform/core/` (16.2):
1. Public ALB in the public subnets, demo listener HTTP :80, idle timeout 300 s, access log off. Target group to the `api` task on 8000, health check `/healthz`, `deregistration_delay` 120.
2. Listener rules: forward only when the path is `/v1/*`, `/healthz` or `/readyz` and the secret header matches. Header name `X-Origin-Verify` (ASSUMPTION). `core` makes the value, stores it as an SSM SecureString and outputs the name for `edge`.
3. Default action: fixed 404, `application/json`, body `{"error":{"code":"NOT_FOUND","message":"Not found","retryable":false}}`, no `request_id` (06 6.1). The public ALB has no Kong target.
4. Internal ALB (`internal = true`; in the demo in the public subnets, because the private subnets are for RDS only, ASSUMPTION), listener HTTP :80, idle 120 s. Target group to `kong` on 8000, health check port 8100 path `/status/ready`, `deregistration_delay` 90.
5. Variable `edge_mode` (declared in E7-T7; result of E7-T1, default `cloudfront`). With `alb_https` the public ALB has an HTTPS :443 listener with an imported self-signed certificate and no secret-header rule; the source ranges are `demo_allowed_cidrs` (empty by default, on the security group). It forwards the API paths and the SPA paths `/`, `/index.html`, `/assets/*`, `/callback` to `api` (ASSUMPTION); the default stays the 404.
6. Outputs: both ALB DNS names, target group ARNs.

Out of scope: services and task definitions (E7-T11), CloudFront and WAF (E7-T12), the HTTPS listeners of prod (E8-T14). The first apply on AWS; live run: E9-T2.

## Tests
- Unit: none. Terraform only.
- Integration: none. ALBs, listeners and target groups only; no code connects to Postgres, Valkey, Kong or S3.
- Plan / workflow: `tests/infra/test_alb_plan.py`.

## Acceptance criteria
- [ ] Given the `core` plan JSON, then there are two ALBs; the public listener is HTTP :80 with idle 300 and a default fixed 404 with the `NOT_FOUND` JSON; every forward rule needs `X-Origin-Verify` and matches only `/v1/*`, `/healthz`, `/readyz`; no public target group or rule leads to Kong (`tests/infra/test_alb_plan.py::test_public_alb`).
- [ ] Given the `core` plan JSON, then the internal ALB has `internal=true`, HTTP :80, idle 120, health check 8100 `/status/ready`, deregistration 90, and the public target group has `/healthz` and 120 (`test_alb_plan.py::test_internal_alb`).
- [ ] Given `edge_mode=alb_https`, then the public listener is 443 with an imported certificate, has no header condition and keeps the default 404 (`test_alb_plan.py::test_alb_https_mode`).
- [ ] Given `terraform -chdir=terraform/core validate`, then it exits 0.
