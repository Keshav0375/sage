---
key: "E7-T11"
title: "Terraform app: demo api and kong services"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T8", "E7-T9", "E7-T10", "E2-T16", "E4-T7"]
arch_refs: ["deep-dive/14-delivery-workflows.md#144-environments-and-iac", "deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/07-scaling-failure-modes-and-recovery.md#deploy-drain", "decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb", "decision-logs.md#adr-075-demo-runs-the-real-kong-path", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume"]
issue: {"repo":"Keshav0375/FinAdvisor","number":368,"id":7043447243,"node_id":"I_kwDOSfd6OM8AAAABo9J5yw","url":"https://github.com/Keshav0375/FinAdvisor/issues/368"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Create the demo `app` stack: the `api` service (`api`, `worker`, `valkey`) behind the public ALB and the `kong` service behind the internal ALB.

## Description
Why (14.4): "Demo: two services, one task [`api`, `worker`, `valkey`] (Fargate ARM, 1 vCPU / 2 GB) behind the public ALB, and `kong` (1 x 0.5 vCPU / 1 GB) behind the internal ALB on HTTP :80, so the demo tests the real Kong path." And (08 8.3): "user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI".

Security groups, task and execution roles and log groups come from `core` (E7-T7), and the target groups and ALB DNS names too (E7-T10). This ticket uses them.

### `terraform/app/` (state key `envs/<env_id>/app.tfstate`)
1. Image variables `kong_image`, `api_image`, `worker_image`, each `repo@sha256:...` (16.3). Variable `cognito_app_client_id`: the app client id output of `edge` (E7-T12); `deploy-backend.yml` passes it. Every task definition: `ARM64`, `skip_destroy = true`, every container `stopTimeout` 120, family `fa-<env_id>-<name>` (`api`, `kong`; `env-down` deregisters by family name). Secret ARNs use the version in the `core` output `secret_current`.
2. Task definition and service `api`: 1 vCPU / 2 GB, containers `api`, `worker`, `valkey` on localhost (`worker` has the `command` `["worker"]` on the image ENTRYPOINT, E4-T7), `desired_count` 1, public subnets with public IP, `api` security group, public target group.
   - `api` and `worker`: `readonlyRootFilesystem=true` with a writable `/tmp` volume (15.1). No `OPENAI_API_KEY`. Environment and secrets (the required settings of `backend/src/config.py`), exactly:

     | Containers | Environment | Secrets (SSM) |
     |---|---|---|
     | `api` and `worker` | `ENV_PROFILE=demo`, `ENV_ID`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_POOL_SIZE=5`, `DB_STATEMENT_TIMEOUT_MS=5000` (ASSUMPTION), `KONG_LLM_BASE_URL=http://<internal ALB DNS>/llm`, `PERSIST_BUCKET`, `LANGFUSE_ENABLED=true`, `LANGFUSE_HOST` | `DB_PASSWORD`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `VALKEY_URL` |
     | `api` adds | `DB_USER=fa_app`, `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION`, `API_WORKERS=1` (ASSUMPTION: one per vCPU) | none |
     | `worker` adds | `DB_USER=fa_worker`, `BRONZE_BUCKET`, `ATHENA_WORKGROUP` | none |

   - `api` has a container health check on `/readyz`.
   - `valkey`: the image digest of the compose service (E2-T10), `essential=false`, command `valkey-server --bind 127.0.0.1 --maxmemory 128mb --maxmemory-policy volatile-lru --save "" --appendonly no`, no secrets.
3. Task definition and service `kong`: 0.5 vCPU / 1 GB, `kong_image`, ports 8000 and 8100, writable volumes `/tmp` and `/var/run/kong` (15.1), `desired_count` 1, public subnets with public IP, `kong` security group, internal target group.
   - Secrets: `OPENAI_API_KEY` (chat project), `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `KONG_LLM_API_KEY_NEXT` when that parameter exists (the `core` output of its ARN is not empty).
   - Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `KONG_STATUS_LISTEN=0.0.0.0:8100`, `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` (ESTIMATE).
4. Both services: rolling deploy 100% / 200%, circuit breaker on with rollback.
5. Outputs: cluster, service names, task definition ARNs.

Out of scope: the ALBs (E7-T10), CloudFront and WAF (E7-T12), alarms, dashboards, ADOT, autoscaling and prod sizes (E8), drill task definitions (E7-T25), the sidecar fallback of ADR-075 (only if the destroy time of `env-down` measured in E9-T2 is over 25 min).

live run: E9-T2 (apply, target health, security group), E9-T5 (bad image, task stop).

## Tests
- Unit: none. The ticket is Terraform only.
- Integration: none. The ticket has no runtime code.
- Plan / workflow: `tests/infra/test_app_plan.py`

## Acceptance criteria
- [ ] Given the `app` plan JSON, then there are exactly two services `api` and `kong`; task sizes are 1024/2048 with containers `api`, `worker`, `valkey` and 512/1024 with `kong`; all are `ARM64`, `skip_destroy=true`, `stopTimeout=120`, circuit breaker with rollback; the `worker` container has `command` `["worker"]` and no `entryPoint`; the families are `fa-<env_id>-api` and `fa-<env_id>-kong` (`tests/infra/test_app_plan.py::test_two_services`).
- [ ] Given the `app` plan JSON, then only `kong` has `OPENAI_API_KEY`; `api` and `worker` have `KONG_LLM_API_KEY`, `VALKEY_URL` and a `KONG_LLM_BASE_URL` with the internal ALB DNS name; `valkey` has the command of item 2 and no secrets (`test_app_plan.py::test_secret_split`).
- [ ] Given the `app` plan JSON, then `kong` has `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000`, status listen `0.0.0.0:8100`, keepalive `125s`, offline route `false` (`test_app_plan.py::test_kong_env`); one changed image variable changes only its own container (`::test_image_per_service`).
- [ ] Given the `app` plan JSON, then the `api` service registers in the public target group with only the `api` security group, the `kong` service registers in the internal target group with only the `kong` security group, and the `api` health check calls `/readyz` (`tests/infra/test_app_plan.py::test_targets_and_security_groups`).
- [ ] Given the `app` plan JSON, then the `kong` container has no `command` and no `entryPoint`, so the image entrypoint gets the stop signal and runs `kong quit` (E7-T8), and `stopTimeout` is 120 (`tests/infra/test_app_plan.py::test_kong_stop`).
- [ ] Given the `app` plan JSON, then the environment and secret names and values of `api` and `worker` equal the table of item 2 (plus `RATE_LIMIT_USER_PER_MIN` once E7-T19 adds it), `ENV_ID` and the `cognito_app_client_id` value included; with `KONG_LLM_API_KEY_NEXT` set, the `kong` container has it (`tests/infra/test_app_plan.py::test_container_env`).
- [ ] Given the `app` plan JSON, then `api` and `worker` have `readonlyRootFilesystem=true` and a writable `/tmp`, and `kong` has writable volumes at `/tmp` and `/var/run/kong` (`test_app_plan.py::test_filesystems`).
- [ ] Given `terraform -chdir=terraform/app init -backend=false` and `validate`, then it exits 0, and the plan JSON of the `demo` profile is made with no AWS account (`tests/infra/test_app_plan.py::test_demo_profile_plan`).
