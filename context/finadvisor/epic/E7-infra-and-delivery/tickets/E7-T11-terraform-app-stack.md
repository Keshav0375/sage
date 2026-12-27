---
key: "E7-T11"
title: "Add both ALBs to core and the app stack with api and kong services"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T8", "E7-T10", "E2-T14"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/04-components-and-responsibilities.md#42-alb-d22", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/07-scaling-failure-modes-and-recovery.md#deploy-drain", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume"]
issue: {"repo":"Keshav0375/FinAdvisor","number":368,"id":7043447243,"node_id":"I_kwDOSfd6OM8AAAABo9J5yw","url":"https://github.com/Keshav0375/FinAdvisor/issues/368"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add the public and the internal ALB to `terraform/core/`, and create the demo `app` stack: the `api` service (`api`, `worker`, `valkey`) behind the public ALB and the `kong` service behind the internal ALB.

## Description
Why (14.4): "Demo: two services, one task [`api`, `worker`, `valkey`] (Fargate ARM, 1 vCPU / 2 GB) behind the public ALB, and `kong` (1 x 0.5 vCPU / 1 GB) behind the internal ALB on HTTP :80, so the demo tests the real Kong path." And (08 8.3): "user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI".

Security groups, task and execution roles and log groups come from `core` (E7-T6). This ticket uses them.

### ALBs, in `terraform/core/` (16.2)
1. Public ALB in the public subnets, demo listener HTTP :80, idle timeout 300 s, access log off. Target group to the `api` task on 8000, health check `/healthz`, `deregistration_delay` 120.
2. Listener rules: forward only when the path is `/v1/*`, `/healthz` or `/readyz` and the secret header matches. Header name `X-Origin-Verify` (ASSUMPTION). `core` makes the value, stores it as an SSM SecureString and outputs the name for `edge`.
3. Default action: fixed 404, `application/json`, body `{"error":{"code":"NOT_FOUND","message":"Not found","retryable":false}}`, no `request_id` (06 6.1). The public ALB has no Kong target.
4. Internal ALB (`internal = true`; in the demo in the public subnets, because the private subnets are for RDS only, ASSUMPTION), listener HTTP :80, idle 120 s. Target group to `kong` on 8000, health check port 8100 path `/status/ready`, `deregistration_delay` 90.
5. Variable `edge_mode` (E7-T1 result, default `cloudfront`). With `alb_https` the public ALB has an HTTPS :443 listener with an imported self-signed certificate and no secret-header rule; the source ranges are `demo_allowed_cidrs` (empty by default, on the security group). It forwards the API paths and the SPA paths `/`, `/index.html`, `/assets/*`, `/callback` to `api` (ASSUMPTION); the default stays the 404.
6. Outputs: both ALB DNS names, target group ARNs.

### `terraform/app/` (state key `envs/<env_id>/app.tfstate`)
7. Image variables `kong_image`, `api_image`, `worker_image`, each `repo@sha256:...` (16.3). Variable `cognito_app_client_id`: the app client id output of `edge` (E7-T12); `60-backend` passes it. Every task definition: `ARM64`, `skip_destroy = true`, every container `stopTimeout` 120.
8. Task definition and service `api`: 1 vCPU / 2 GB, containers `api`, `worker`, `valkey` on localhost (`worker` has the `command` `["worker"]` on the image ENTRYPOINT, E4-T7), `desired_count` 1, public subnets with public IP, `api` security group, public target group.
   - `api` and `worker`: `readonlyRootFilesystem=true` with a writable `/tmp` volume (15.1). No `OPENAI_API_KEY`. Environment and secrets (the required settings of `backend/src/config.py`), exactly:

     | Containers | Environment | Secrets (SSM) |
     |---|---|---|
     | `api` and `worker` | `ENV_PROFILE=demo`, `ENV_ID`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_POOL_SIZE=5`, `DB_STATEMENT_TIMEOUT_MS=5000` (ASSUMPTION), `KONG_LLM_BASE_URL=http://<internal ALB DNS>/llm`, `PERSIST_BUCKET`, `LANGFUSE_ENABLED=true`, `LANGFUSE_HOST` | `DB_PASSWORD`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `VALKEY_URL` |
     | `api` adds | `DB_USER=fa_app`, `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION`, `API_WORKERS=1` (ASSUMPTION: one per vCPU) | none |
     | `worker` adds | `DB_USER=fa_worker`, `BRONZE_BUCKET`, `ATHENA_WORKGROUP` | none |

   - `api` has a container health check on `/readyz`.
   - `valkey`: the image digest of the compose service (E2-T8), `essential=false`, command `valkey-server --bind 127.0.0.1 --maxmemory 128mb --maxmemory-policy volatile-lru --save "" --appendonly no`, no secrets.
9. Task definition and service `kong`: 0.5 vCPU / 1 GB, `kong_image`, ports 8000 and 8100, writable volumes `/tmp` and `/var/run/kong` (15.1), `desired_count` 1, public subnets with public IP, `kong` security group, internal target group.
   - Secrets: `OPENAI_API_KEY` (chat project), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`.
   - Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `KONG_STATUS_LISTEN=0.0.0.0:8100`, `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` (ESTIMATE).
10. Both services: rolling deploy 100% / 200%, circuit breaker on with rollback.
11. Outputs: cluster, service names, task definition ARNs.

Out of scope: CloudFront and WAF (E7-T12), alarms, dashboards, ADOT, autoscaling and prod sizes (E8), drill task definitions (E7-T24), the sidecar fallback of ADR-075 (only if the destroy time of E7-T16 is over 25 min).

## Acceptance criteria
- [ ] Given the `core` plan JSON, then there are two ALBs; the public listener is HTTP :80 with idle 300 and a default fixed 404 with the `NOT_FOUND` JSON; every forward rule needs `X-Origin-Verify` and matches only `/v1/*`, `/healthz`, `/readyz`; no public target group or rule leads to Kong (`tests/infra/test_alb_plan.py::test_public_alb`).
- [ ] Given the `core` plan JSON, then the internal ALB has `internal=true`, HTTP :80, idle 120, health check 8100 `/status/ready`, deregistration 90, and the public target group has `/healthz` and 120 (`test_alb_plan.py::test_internal_alb`).
- [ ] Given `edge_mode=alb_https`, then the public listener is 443 with an imported certificate, has no header condition and keeps the default 404 (`test_alb_plan.py::test_alb_https_mode`).
- [ ] Given the `app` plan JSON, then there are exactly two services `api` and `kong`; task sizes are 1024/2048 with containers `api`, `worker`, `valkey` and 512/1024 with `kong`; all are `ARM64`, `skip_destroy=true`, `stopTimeout=120`, circuit breaker with rollback; the `worker` container has `command` `["worker"]` and no `entryPoint` (`tests/infra/test_app_plan.py::test_two_services`).
- [ ] Given the `app` plan JSON, then only `kong` has `OPENAI_API_KEY`; `api` and `worker` have `KONG_LLM_API_KEY`, `VALKEY_URL` and a `KONG_LLM_BASE_URL` with the internal ALB DNS name; `valkey` has the command of item 8 and no secrets (`test_app_plan.py::test_secret_split`).
- [ ] Given the `app` plan JSON, then `kong` has `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000`, status listen `0.0.0.0:8100`, keepalive `125s`, offline route `false` (`test_app_plan.py::test_kong_env`); one changed image variable changes only its own container (`::test_image_per_service`).
- [ ] Given a built env (both tasks run on the free plan, UNCONFIRMED until now), then `aws elbv2 describe-target-health` shows both target groups `healthy`, and `curl http://<public ALB DNS>/v1/me` from a laptop times out or gets no 2xx (security group) (output in the PR).
- [ ] Given a built env, when a deploy with a bad `api` digest is applied, then the circuit breaker returns the service to the previous task definition; when the `kong` task is stopped, its log shows the stop signal and a clean `kong quit` (output in the PR).
- [ ] Given the `app` plan JSON, then the environment and secret names and values of `api` and `worker` equal the table of item 8 (plus `RATE_LIMIT_USER_PER_MIN` once E7-T19 adds it), `ENV_ID` and the `cognito_app_client_id` value included (`tests/infra/test_app_plan.py::test_container_env`).
- [ ] Given the `app` plan JSON, then `api` and `worker` have `readonlyRootFilesystem=true` and a writable `/tmp`, and `kong` has writable volumes at `/tmp` and `/var/run/kong` (`test_app_plan.py::test_filesystems`).
