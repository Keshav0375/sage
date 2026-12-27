# D5 skeptic: delivery-facts.md

Checked 2026-12-27 against live sources (AWS docs tools, WebFetch, curl of raw source). No Chrome.
Target: `delivery-facts.md`. This file does not edit it.

**Counts: 15 claims. OK 10, WRONG 4, UNSUPPORTED 0, UNCONFIRMED 1.**

URL short forms: ECS = https://docs.aws.amazon.com/AmazonECS/latest/developerguide ; ECSAPI = https://docs.aws.amazon.com/AmazonECS/latest/APIReference ;
ECR = https://docs.aws.amazon.com/AmazonECR/latest/userguide ; CF = https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide ;
ELB = https://docs.aws.amazon.com/elasticloadbalancing/latest/application ; WAF = https://docs.aws.amazon.com/waf/latest/developerguide

## WRONG

### W1. Service Connect is a path for api, worker and jobs (row 10, section 2) - WRONG by omission
- Source: ECS/service-connect-concepts-deploy.html. "Service Connect doesn't support the following: ... Standalone tasks". Also "Only the tasks that services create are supported."
- The design runs migrate, ingest, eval-probe and drills as `ecs run-task` (11-tech-stack.md 11.5; 06 6.5 "Run-task").
- Correction: add "Service Connect cannot be used by run-task jobs. Jobs need Cloud Map DNS, an internal ALB, or keep a Kong sidecar (inference)." Row 10 "Kong SG allows ... jobs" is only the network half.

### W2. Row 4: "WAF size constraint rule, scope /v1/" for a 16 KB limit - WRONG as written
- Sources: WAF/waf-oversize-request-components.html. Only the first 16 KB of a body reach WAF on CloudFront. "Outside the console, the default option is Continue" (inspect only what is inside the limit).
- So a rule "body size > 16384" with the default inspection limit and Continue never sees more than 16,384 bytes. It never blocks (inference from the two quotes).
- Correction: "set oversize handling to Match (block), or raise the inspection limit above 16 KB". With WAF flag off, only Starlette `max_body_size` remains (checked: merged and released in 1.6.0 on 2026-08-08, https://github.com/Kludex/starlette/pull/3431 , https://pypi.org/pypi/starlette/json).

### W3. Section 5 design section numbers - WRONG (3 of the cited numbers)
All files exist in arch/deep-dive. Contents checked by grep.

| Cited | Exists | Says what section 5 says | Correct cite |
|---|---|---|---|
| 11.4 | yes (11-tech-stack.md) | yes, Kong serves `/v1/*` | keep |
| 11.6 | yes | no: observability and spend; no localhost or sidecar | 11.5 (containers on localhost, Kong sidecar) |
| 14.1 | yes | no: principles table; no Kong | 14.4 (`core` and `app` rows) |
| 14.4 | yes | yes, "ECR repos (keep 5)" | keep |
| 14.6 | yes | no: env-down and sweep; no "keep 5" | 14.5a (bootstrap row, 14-delivery-workflows.md:102) |

06 6.2, 06 6.5, 08 8.3, 08 8.6 and 14.8 match.

### W4. Inference marks on rows 3, 6, 10 - rows 3 and 6 OK, row 10 WRONG
- Row 3 owner "(inference)" and row 6 owner "(inference)": marked.
- Row 10: the owner cell "Security groups: ... Kong SG allows api, worker, jobs" has no "(inference)". Only the evidence cell says "SG rule set is derived, not quoted". D1-edge.md marks it "(inference from it)".
- Correction: add "(inference)" to the row 10 owner and second-layer cells.

## UNCONFIRMED

### U1. CloudFront origin timeout: 30 s default, also between packets; maximum
- Default 30 s and the between-packets rule: OK (CF/DownloadDistValuesOrigin.html). Completion timeout unset = no maximum: OK.
- Maximum: stays UNCONFIRMED. AWS sources conflict: 60 s (CDK CfnDistribution), 120 s (Kotlin SDK), 180 s with a quota (CDK v1; https://repost.aws/knowledge-center/cloudfront-custom-origin-response).
- No design effect while the 15 s `: ping` (06 6.2) holds.

## OK (some need an addition)

1. **Edge table has all 10 jobs.** Rows 1-10 match worker A's list.
2. **Service Connect 15 s default per request; `0` turns it off.** ECS/service-connect-concepts-deploy.html: time "waiting for the upstream to respond with a complete response per request... default is 15 seconds". "Complete response" means a 30-60 s stream is cut; this is nearly direct, not only inference.
   - How to change: `serviceConnectConfiguration.services[].timeout.perRequestTimeoutSeconds` = 0, or above `TURN_DEADLINE_S=60` (ECSAPI/API_ServiceConnectService.html, API_TimeoutConfiguration.html). Set it on the Kong service (the one that publishes the endpoint). Needs `appProtocol` http/http2/grpc. HTTP `idleTimeout` stays 5 min.
   - Add to "cannot roll back": "you can't change the appProtocol" of a created Service Connect service.
3. **Kong OSS key sources.** `local vaults = { "env" }` in both 3.9.1 and 3.9.5 (the design pins 3.9.5): https://raw.githubusercontent.com/Kong/kong/3.9.5/kong/constants.lua . AWS vault how-to: "requires Kong Gateway Enterprise" (on-prem). Rotation interval default 60 s, `KONG_VAULT_ROTATION_INTERVAL` (kong/pdk/vault.lua 3.9.1). Env of a running process does not change, so a new key needs a new task (inference). A `POST /config` with a new value would also work, but the design has no admin API.
4. **Kong service defaults 60000 ms x3, retries 5, read_timeout between reads; `/status/ready` 503 until valid config.** https://developer.konghq.com/gateway/entities/service/ ; https://developer.konghq.com/gateway/traffic-control/health-check-probes/
5. **WAF limits.** CloudFront 16 KB default, ALB 8 KB, both to 64 KB; rate windows 60/120/300/600 s, minimum 10 (WAF/web-acl-setting-body-inspection-limit.html, WAF/waf-rule-statement-type-rate-based-high-level-settings.html). 2027-02-01 price change OK (https://aws.amazon.com/waf/pricing/); add that premium rule groups then cost $5 per 1M requests.
6. **ALB.** Request line 16 K, one header 16 K, headers 64 K (ELB/load-balancer-limits.html). Header modification covers TLS header rename and response headers only, so no client header removal (ELB/header-modification.html). Idle 1-4000 s, default 60 (ELB/edit-load-balancer-attributes.html): remove "ALB idle maximum" from section 6. Row 2 addition: the design already locks the ALB to the CloudFront prefix list plus a secret header (14.4 `edge`), so "a direct ALB caller skips it" is covered in this design.
7. **ECR lifecycle against rollback.** The lifecycle page lists no in-use exception (ECR/LifecyclePolicies.html). Correction: "explicit statement UNCONF" can be resolved. https://docs.aws.amazon.com/eks/latest/best-practices/image-security.html : "If the image for long running application is purged from ECR, it can cause an image pull errors when the application is redeployed or scaled horizontally." ECS reuses the resolved digest for later tasks (ECS/deployment-type-ecs.html), so an expired digest breaks rollback and scale-out (inference). "Keep 5" counts pushes, not deploys.
8. **Image signing enforcement.** ECS: Lambda lifecycle hook; `PRE_SCALE_UP` works with rolling update too (https://aws.amazon.com/blogs/containers/extending-deployment-pipelines-with-amazon-ecs-blue-green-deployments-and-lifecycle-hooks/), so it fits the design with no blue/green. EKS: Kyverno or Gatekeeper + Ratify (https://docs.aws.amazon.com/eks/latest/userguide/image-verification.html). Add: the hooks are for service deployments, so run-task jobs (migrate, ingest, drills) are not checked (inference; ECS/deployment-lifecycle-hooks.html).
9. **Circuit breaker returns to last COMPLETED, else stalls; Kubernetes takes no action on a stalled Deployment except a status condition.** ECS/deployment-circuit-breaker.html; https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ . Small correction: 50%, min 3, max 200 is the default and can be changed (`thresholdConfiguration`, `resetOnHealthyTask`).
10. **What cannot be rolled back: secret values and retired models.** ECS injects secrets at container start; Secrets Manager default is `AWSCURRENT` (ECS/secrets-envvar-secrets-manager.html). The ECS SSM page shows name or ARN only, no version selector (ECS/secrets-envvar-ssm-paramstore.html): stays UNCONF. OpenAI dates match (https://developers.openai.com/api/docs/deprecations); the 2026-12-11 gpt-5 and gpt-5-mini date has already passed.

## Hidden assumptions
- Jobs can reach a central Kong the same way services do. They cannot through Service Connect.
- A deploy-time hook means every running image was verified. Run-task is outside it.
- The last good image is among the last 5 pushes.
- WAF sees the whole body.

## Most dangerous problem
A move to a central Kong over Service Connect would leave the run-task jobs (migrate, ingest, eval-probe) with no route to Kong, and delivery-facts.md does not say this.

## Not checked
uvicorn flags, scan and SBOM prices, distroless/Chainguard/DHI tiers, Trivy incident, Argo and Helm limits, pgvector, RDS blue/green, the five named gateway users.
