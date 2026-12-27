# Delivery facts: edge, internal Kong, images, rollback

Merged from D1-edge.md, D2-internal-gateway.md, D3-images-rollback.md. No new web research.
All web facts were read 2026-12-27. Checked by ae24442c737dedacc (D5-skeptic.md). "npd" = no page date. "(inference)" = reasoning, not a source. "UNCONF" = UNCONFIRMED.
Method limit: D1, D2, D3 mostly did not use Chrome. D2 WebFetch quotes are small-model extracts; check them live first.
URL short forms: CF = https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide ; ELB = https://docs.aws.amazon.com/elasticloadbalancing/latest/application ;
ECS = https://docs.aws.amazon.com/AmazonECS/latest/developerguide ; ECR = https://docs.aws.amazon.com/AmazonECR/latest/userguide ;
WAF = https://docs.aws.amazon.com/waf/latest/developerguide ; KONG = https://developer.konghq.com ; RP = https://repost.aws/knowledge-center

## 0. Short answers
**Q1, edge without Kong.** Each of the 10 jobs has a proposed owner: ALB rules, CloudFront, WAF, api code or security groups.
ALB has no documented way to remove a client request header. WAF can only add headers.
With default oversize handling (Continue), a 16 KB WAF size rule never blocks (inference).
No managed per-task rate fuse was found. SSE through CloudFront and ALB is not named by AWS, so test it (inference).

**Q2, internal Kong.** Five named sources use a central gateway service, not a per-app sidecar.
Service Connect has a 15 s default per-request timeout for HTTP. It would cut a 30-60 s stream (inference).
Service Connect does not support standalone tasks, so run-task jobs cannot use it.
Kong OSS 3.9.1 bundles only the `env` vault. The AWS vault needs Enterprise.

**Q3, images.** ECS signature checks are documented as a Lambda lifecycle hook. A native check for plain Fargate is UNCONF. The hook does not check run-task jobs (inference).
The ECR lifecycle page lists no protection for images in use. AWS says a purged image can cause pull errors on redeploy or scale-out.
So "keep 5" may drop the last good image (inference).

**Q4, rollback.** ECS circuit breaker returns to the last COMPLETED deployment. A first deploy stalls.
Kubernetes does not roll back a stalled Deployment by itself. No rollback restores data or a shut-down model.

## 1. Edge job table (all 10 jobs) and what is lost
Page date is npd unless the cell says otherwise. Read 2026-12-27.

| # | Job | Best new owner | Second layer | Documented limit | Evidence URL | What is lost |
|---|---|---|---|---|---|---|
| 1 | Path allowlist, 404 | ALB path rules, default fixed 404 | FastAPI router | 100 rules per ALB; 5 condition values per rule | ELB/rule-condition-types.html ; ELB/load-balancer-limits.html (npd) | One route file becomes IaC rules (inference) |
| 2 | Strip X-User-Id, X-Tenant-Id, X-Forwarded-User | CloudFront viewer-request Function or origin request policy | api middleware; identity from token only | ALB cannot do it (inference) | https://docs.aws.amazon.com/cloudfront/latest/APIReference/API_OriginRequestPolicyHeadersConfig.html ; CF/edge-function-restrictions-all.html (npd) | A direct ALB caller skips it (inference); the design covers this with the CloudFront prefix list and secret header (14.4 `edge`) |
| 3 | Strip inbound X-FA-* | CloudFront Function deleting each `x-fa-` header (inference) | api middleware | prefix match in origin request policy UNCONF | CF/edge-function-restrictions-all.html ; CF/cloudfront-function-restrictions.html (npd) | New code and tests at the edge |
| 4 | 16 KB body on /v1/* | WAF size constraint rule, scope /v1/, oversize handling Match (or inspection limit above 16 KB) | Starlette `max_body_size` (>= 1.6.0, 2026-08-08) | CloudFront inspects 16 KB default, 64 KB max | WAF/web-acl-setting-body-inspection-limit.html (npd) ; https://github.com/Kludex/starlette/pull/3431 | Little; custom 413 possible. With WAF off only Starlette remains |
| 5 | Fuse: chat 600, resume 600, rest 1,200 per min per task | api in-process per-task counter (inference) | WAF rate rules (not per task); uvicorn `--limit-concurrency` (503) | WAF windows 60/120/300/600 s; minimum 10 | WAF/waf-rule-statement-type-rate-based-high-level-settings.html ; https://www.uvicorn.org/settings/ (npd) | No managed per-task fuse; we own the code |
| 6 | X-Request-Id set and returned | api middleware (inference) | ALB `X-Amzn-Trace-Id`, CloudFront `X-Amz-Cf-Id` | none found | ELB/load-balancer-request-tracing.html (npd) | Blocked requests get no X-Request-Id (inference) |
| 7 | SSE, no buffering on chat | api with `: ping` 15 s, plus CloudFront and ALB timeouts | no buffering switch found | CloudFront 30 s between packets; ALB idle 60 s (design: 300 s) | CF/DownloadDistValuesOrigin.html ; RP/elb-fix-high-latency-on-alb (npd) | Explicit per-route switch; no AWS SSE statement |
| 8 | Access log whitelist to CloudWatch and S3 | api structured access log (inference) | CloudFront logging v2 field selection; WAF redaction | WAF redacts only UriPath, QueryString, SingleHeader, Method | CF/standard-logging.html ; https://docs.aws.amazon.com/sdk-for-cpp/latest/api/aws-cpp-sdk-wafv2/html/class_aws_1_1_w_a_f_v2_1_1_model_1_1_logging_configuration.html (npd) | ALB log has no documented field selection; it logs the full URL |
| 9 | /healthz, /readyz | ALB path rule to api target group | ALB health check calls api (inference) | counts in rule quota | ELB/rule-condition-types.html (npd) | Nothing |
| 10 | /llm/* not reachable from internet | Security groups: public ALB has no Kong target; Kong SG allows api, worker, jobs; network only, run-task jobs cannot use Service Connect (inference) | key-auth stays; ALB default 404 (inference) | loopback ip-restriction stops working | https://aws.amazon.com/blogs/compute/introducing-cloud-native-networking-for-ecs-containers/ (npd) ; P3-security.md gap b (SG rule set is derived, not quoted) | Loopback rule, replaced by SG rules |

### Limits and facts behind the table
- WAF body: ALB default 8 KB, CloudFront 16 KB, both up to 64 KB. Extra charge above default. WAF/web-acl-setting-body-inspection-limit.html (npd).
  - Conflict: RP/waf-explicit-allow-file-uploads and https://aws.amazon.com/blogs/networking-and-content-delivery/protect-mcp-endpoints-at-the-edge-with-amazon-cloudfront-and-aws-waf/ (both npd) say ALB is fixed at 8 KB. D1 takes the guide as current (inference).
- WAF price changes 2027-02-01: capacity and body inspection charges go; $0.01 per hour per resource, $0.60 per 1M requests; premium rule groups $5 per 1M requests. https://aws.amazon.com/waf/pricing/ (change date 2027-02-01).
- Oversize body: only contents within the limit are forwarded to WAF; rules have oversize handling. WAF/waf-oversize-request-components.html (npd).
  - Outside the console the default is Continue, so a "size > 16384" rule at the default limit never blocks (inference). Use Match, or raise the limit.
- Rate rules: "not intended for precise request-rate limiting"; delay usually below 30 s, can be minutes. WAF/waf-rule-statement-type-rate-based-caveats.html (npd).
- Rate keys: IP, header, cookie, query, method, ASN and combinations. WAF/waf-rule-statement-type-rate-based-aggregation-options.html (npd).
- Custom status 200-599 including 429. WAF/customizing-the-response-status-codes.html (npd).
- WAF can only add headers, prefixed `x-amzn-waf-`. WAF/customizing-the-incoming-request.html (npd).
- CloudFront Functions cannot read the body. CF/cloudfront-function-restrictions.html (npd). Size and compute limits UNCONF.
- CloudFront request path, query and headers max 32,768 bytes; URL 8,192. `Transfer-Encoding: chunked` is passed on as received. CF/RequestAndResponseBehaviorCustomOrigin.html (npd).
- CloudFront response timeout: 30 s default, also between packets. Completion timeout is unset by default. Origin keep-alive 5 s. CF/DownloadDistValuesOrigin.html (npd).
  - Maximum UNCONF: AWS sources conflict (60 s CDK CfnDistribution, 120 s Kotlin SDK, 180 s with quota CDK v1 and RP/cloudfront-custom-origin-response). No design effect while the 15 s ping holds.
- SSE is probably not compressed (inference). CF/ServingCompressedFiles.html (npd).
- Authorization forwarding with origin request policies is UNCONF. RP/cloudfront-authorization-header (npd).
- VPC origins allow an internal ALB. RP/cloudfront-vpc-origins (npd).
- ALB header changes are limited; rule transforms are host and URL rewrite. ELB/header-modification.html ; ELB/rule-transforms.html (npd).
- ALB `drop_invalid_header_fields` drops invalid names only. RP/elb-alb-drop-not-valid-headers (npd).
- ALB X-Forwarded-For modes: append (default), preserve, remove. ELB/x-forwarded-headers.html (npd).
- ALB limits: request line 16 K, one header 16 K, all headers 64 K. ELB/load-balancer-limits.html (npd). Body limit and buffering UNCONF.
- ALB idle timeout 1-4000 s, default 60. ELB/edit-load-balancer-attributes.html (npd).
- ALB can verify JWTs and do Cognito auth (an option, not one of the 10 jobs). ELB/listener-verify-jwt.html (npd).
- uvicorn `--forwarded-allow-ips` default 127.0.0.1; behind ALB use ALB subnets (inference). https://www.uvicorn.org/settings/ (npd).
- uvicorn keep-alive 5 s must exceed ALB idle (inference from RP/elb-fix-high-latency-on-alb, npd).
- Starlette open issue (2026-10-26): under `BaseHTTPMiddleware` oversize can give 400/500 and disconnect is not seen. https://github.com/Kludex/starlette/discussions/3743. FastAPI version support UNCONF.

### Lost without a user API gateway
- AWS: API Gateway adds usage plans, API keys and throttling. https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-usage-plans.html (npd).
- Counter: it "best fits API workloads"; 10 MB and 30 s limits (stated for HTTP APIs). RP/elb-access-private-application-load-balancer (npd).
- Against Kong at the edge: one declarative, testable file goes; rules split into IaC and middleware; local compose no longer matches prod (inference).

## 2. Internal Kong
### Who runs a gateway this way
- Cloudflare: all LLM requests go through AI Gateway. https://blog.cloudflare.com/internal-ai-engineering-stack/ (2026-04-20).
- WRITER: central gateway, multiple replicas. https://writer.com/engineering/rebuilding-ai-infrastructure-scale-llm-gateway/ (2025-12-11).
- Midas: LiteLLM behind a load balancer, one per environment. https://engineering.getmidas.com/scaling-llm-usage-with-litellm-monitoring-quotas-and-spend-management-04b7d818a782 (2026-02-03).
- Exowatt: one gateway holds the model credential; one small container (inference: not replicated). https://whitepapers.exowatt.com/papers/one-key-every-model-the-llm-gateway-behind-our-agents/ (2026-10-08).
- LiteLLM docs: at least two replicas across zones. https://docs.litellm.ai/docs/proxy/deploy/ha/overview (npd). Kong's own topology advice UNCONF (P4-kong.md).

### Ways for the api to reach Kong
| Way | Balancing and retries | Stream timeouts | TLS | Source (npd) |
|---|---|---|---|---|
| ECS Service Connect | round robin; 2 retries; 5+ failed connections in 30 s ejects 30-300 s | per request 15 s, idle 5 min (HTTP) | with AWS Private CA (P3-security.md) | ECS/service-connect-concepts-deploy.html |
| Cloud Map DNS | DNS records; app must retry itself | none in path (inference) | app's own | ECS/interconnecting-services.html |
| Internal ALB | round robin or least outstanding; deregistration 300 s | idle 60 s default, 1-4000 s | listener | ELB/edit-target-group-attributes.html ; ELB/edit-load-balancer-attributes.html |
| K8s ClusterIP | random backend per connection; no retries (inference) | none (inference) | app's own or mesh | https://kubernetes.io/docs/reference/networking/virtual-ips/ |

- Service Connect does not support standalone tasks (same page, npd). Jobs run by `ecs run-task` (migrate, ingest, eval-probe, drills) need Cloud Map DNS, an internal ALB or a kept Kong sidecar (inference).
- To keep long streams, set `perRequestTimeoutSeconds` on the Kong service to 0 or above the 60 s turn deadline. The appProtocol of a created Service Connect service cannot be changed.
- `perRequestTimeout` 0 turns it off. It applies only for HTTP/HTTP2/GRPC appProtocol. ECS/service-connect-concepts-deploy.html (npd). The proxy adds 256 CPU units and at least 64 MiB.
- If idle timeout is below per-request timeout, idle wins. https://docs.aws.amazon.com/AmazonECS/latest/APIReference/API_TimeoutConfiguration.html (npd).
- Long connections can load pods unevenly, mainly on HTTP/2. https://kubernetes.io/blog/2018/11/07/grpc-load-balancing-on-kubernetes-without-tears/ (2018-11-07, old).

### Kong settings
- Service defaults: connect, read, write 60,000 ms; retries 5. read_timeout is between two reads. KONG/gateway/entities/service/ (npd). A 60 s silent wait would hit it (inference).
- Re-send of a POST on retry is UNCONF. Use retries 0 or 1 (inference). `response_buffering` false on streams (P4-kong.md).
- Upstream keepalive: pool 512, 10,000 requests, idle 60. KONG/gateway/configuration/ (npd).
- `/status` = running; `/status/ready` = valid config, else 503. KONG/gateway/traffic-control/health-check-probes/ (npd).
- status_listen default 127.0.0.1:8007 in 3.9.1. https://raw.githubusercontent.com/Kong/kong/3.9.1/kong.conf.default (npd).
- `kong quit` sends SIGQUIT and drains; timeout 10 s then SIGTERM. `kong stop` does not drain. KONG/gateway/cli/reference/ (npd).
- Image: STOPSIGNAL SIGQUIT, USER kong, 3.9.5. https://raw.githubusercontent.com/Kong/docker-kong/master/ubuntu/Dockerfile (npd).
- Fargate stopTimeout default 30 s, max 120 s. https://docs.aws.amazon.com/sdk-for-python/v4/reference/clients/ecs/structures/ContainerDefinition/ (npd; P2). Does ECS honour STOPSIGNAL: UNCONF.

### DB-less config
- Loaded at start or by POST /config, which replaces everything, per node. KONG/gateway/db-less-mode/ (npd).
- lmdb_map_size default 2048m (KONG/gateway/configuration/); entities must also fit mem_cache_size, default 128m (db-less page).
- Memory growth after config pushes is reported, cause not confirmed (comment 2026-08-10, 3.9.1). https://github.com/Kong/kong/issues/13553
- Validate: `kong config parse` (CLI reference); `deck file validate` also checks references. KONG/deck/file/validate/ (npd).
- Rollout: new task with baked file, or push to every node (inference). No documented DB-less rollback: UNCONF.
- Upgrade: rolling, back up config first. KONG/gateway/upgrade/ (npd).

### Provider key and protection
- Only `env` vault bundled in OSS 3.9.1 and 3.9.5. https://raw.githubusercontent.com/Kong/kong/3.9.5/kong/constants.lua (npd).
- AWS Secrets Manager vault requires Enterprise. KONG/how-to/configure-aws-secrets-manager-as-a-vault-backend-with-vault-entity/ (npd).
- 3.9.1 rotates vault secrets (default 60 s). https://raw.githubusercontent.com/Kong/kong/3.9.1/kong/pdk/vault.lua (npd). With `env`, a new key still needs a new task (inference; P3-security.md).
- OpenAI: new key, update apps, then revoke old; separate projects and service accounts. https://developers.openai.com/api/docs/guides/production-best-practices (npd).
- Admin API listens on 127.0.0.1; `off` disables it (then no /config, inference). trusted_ips default none. KONG/gateway/configuration/ (npd).
- ip-restriction uses client IP. KONG/plugins/ip-restriction/ (npd). mtls-auth is Enterprise. KONG/plugins/mtls-auth/ (npd).

### Failure
- What callers see when Kong is down or restarting: UNCONF. Expect errors before first byte, broken stream after (inference).
- Failover works only before the first token; vendor advises fail closed for spend-bearing work. https://infro.io/blog/gateway-down-should-ai-traffic-fail-open-or-fail-closed (2026-11-04, weak).
- A personal blog advises a break-glass bypass. https://tianpan.co/blog/2026/05/14/ai-gateway-spof-blast-radius (2026-05-14, weak). No named company found using one.

## 3. Images
- Multi-stage, base pinned by digest, non-root. https://docs.docker.com/build/building/best-practices/ (npd).
- Base options: Distroless python3-debian13, `nonroot`, amd64 and arm64, no minor tags (https://raw.githubusercontent.com/GoogleContainerTools/distroless/main/README.md, npd).
  Chainguard free = latest only (https://www.chainguard.dev/docs/chainguard/containers/concepts/container-categories, npd).
  Docker Hardened Images: free community tier; paid from $5k/repo adds a fix SLA (https://www.docker.com/products/hardened-images/, npd). python slim support UNCONF.
- Read-only root: ECS `readonlyRootFilesystem` (https://docs.aws.amazon.com/securityhub/latest/userguide/ecs-controls.html, npd); it blocks ECS Exec (RP/ecs-error-execute-command, npd).
- K8s: `readOnlyRootFilesystem`, `allowPrivilegeEscalation`. https://kubernetes.io/docs/tasks/configure-pod-container/security-context/ (npd).
- Fargate: no dockerSecurityOptions, no tmpfs, only SYS_PTRACE can be added. ECS/fargate-tasks-services.html (npd). Capability drop ALL is allowed: https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-ecs-taskdefinition-kernelcapabilities.html (npd).
- Kong read-only needs writable /tmp and prefix /var/run/kong. KONG/gateway/install/docker-read-only/ (npd). On Fargate use bind-mount volumes (inference).
- ECR basic scan: OS packages, manual or on push. Enhanced (Inspector): OS and language, continuous option. ECR/image-scanning.html (npd).
- Enhanced re-scan window 7 days for accounts activated from 2026-10-15. https://docs.aws.amazon.com/inspector/latest/user/scanning-ecr.html (npd).
- Inspector $0.09 first scan, $0.01 rescan. https://aws.amazon.com/inspector/pricing/ (npd). Basic scan price UNCONF.
- Trivy compromise 2026-03: bad release and action tags force-pushed; digest pins unaffected; pin actions by SHA. https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23 (2026-03); https://docs.github.com/en/actions/reference/security/secure-use (npd).
- Provenance by default in build-push-action; SBOM needs `sbom: true`. https://docs.docker.com/build/ci/github-actions/attestations/ (npd).
- GitHub attestations: SLSA L2 (https://docs.github.com/en/actions/concepts/security/artifact-attestations, npd). Plan for private repos UNCONF.
- ECR managed signing is the recommended path. ECR/image-signing.html (npd).
- ECS verification: Lambda lifecycle hook at PRE_SCALE_UP. ECR/image-signing-verification.html ; https://aws.amazon.com/blogs/containers/streamline-container-image-signatures-with-amazon-ecr-managed-signing/ (npd).
  The hooks are for service deployments, so run-task jobs are not checked (inference; ECS/deployment-lifecycle-hooks.html, npd). `PRE_SCALE_UP` also works with rolling update (https://aws.amazon.com/blogs/containers/extending-deployment-pipelines-with-amazon-ecs-blue-green-deployments-and-lifecycle-hooks/, npd).
  A native check is documented only for Nitro confidential policy (ECS/ict-confidential-policy-configuration.html, npd).
- EKS: Kyverno or Gatekeeper with Ratify (https://docs.aws.amazon.com/eks/latest/userguide/image-verification.html, npd); sigstore policy-controller (https://docs.sigstore.dev/policy-controller/overview/, npd).
- Tag immutability with exclusion filters. ECR/image-tag-mutability.html (npd; the page contradicts itself on mixed tags).
- ECS resolves tags to digests for a deployment. ECS/deployment-type-ecs.html (npd).
- Replication: cross-account and cross-region; only new pushes; policies and immutability not copied. ECR/replication.html (npd). Same digest is inference; copy-by-digest UNCONF.
- Lifecycle: count, days since push, pull or transition; expire or archive within 24 h; count sorts by push time. ECR/LifecyclePolicies.html (npd).
- In-use images: no exception listed; a purged image can cause pull errors on redeploy or scale-out (https://docs.aws.amazon.com/eks/latest/best-practices/image-security.html, npd, EKS page). On ECS an expired digest breaks rollback and scale-out (inference).
- arm64: native runners `ubuntu-24.04-arm` (https://docs.github.com/en/actions/reference/runners/github-hosted-runners, npd); QEMU is much slower (https://docs.docker.com/build/building/multi-platform/, npd).

## 4. Rollback (ECS and EKS)
| Object | ECS: trigger and mechanism | EKS: trigger and mechanism | Documented time | Cannot roll back |
|---|---|---|---|---|
| api | circuit breaker or alarm to last COMPLETED; blue/green during bake; StopServiceDeployment; old task definition | `kubectl rollout undo`, Argo Rollouts, `helm rollback` | UNCONF | DB writes, secret values; ECS first deploy; K8s history beyond 10 |
| worker | breaker, alarm, operator (no LB health, inference) | as api | UNCONF | jobs already done |
| Kong image | as api, old digest (inference) | as api | UNCONF | changes outside the image or pod template |
| Kong config | baked: as image; `/config`: re-post old file (inference) | versioned ConfigMap name: undo (inference) | UNCONF | in-place ConfigMap edits; in-memory counters (inference) |
| SPA | old S3 folder or objects, then invalidate | same | "several minutes" | browser caches |
| schema | roll forward, expand/contract, or PITR to a new instance | same; helm does not undo a migration (inference) | UNCONF | dropped data (inference); writes after restore point |
| prompts and model ids | revert pinned version (inference) | same; Argo CD auto-sync refuses rollback, revert Git | UNCONF | a shut-down model |
| vector index | switch back to old generation (inference) | same | UNCONF | documents only in the new generation (inference) |

- Circuit breaker: threshold 50% of desired count, min 3, max 200 (defaults, changeable); no COMPLETED deployment = stalled. ECS/deployment-circuit-breaker.html (npd).
- Alarms go to last completed deployment; a throttled DescribeAlarms can miss one; ECS computes bake time. ECS/deployment-alarm-failure.html (npd).
- Blue/green keeps blue until bake ends. ECS/deployment-type-blue-green.html (npd). StopServiceDeployment ROLLBACK: ongoing deployments only. ECS/stop-service-deployment.html (npd).
- Secrets are read at container start (ECS/secrets-envvar-secrets-manager.html, npd). A plain ARN gets the latest value; version id or stage pins it (https://aws.amazon.com/blogs/containers/latest-updates-to-aws-fargate-for-amazon-ecs/, npd). So an old task definition reads the current value (inference). SSM version selector UNCONF.
- K8s: revisionHistoryLimit 10, progressDeadlineSeconds 600, no action on a stall but a status; revisions only on template change. https://kubernetes.io/docs/concepts/workloads/controllers/deployment/ (npd).
- `rollout undo` defaults to the last revision. https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_undo/ (npd).
- Argo CD: https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/ (npd). Argo Rollouts window: https://argo-rollouts.readthedocs.io/en/stable/features/rollback/ (npd). Helm history max 10: https://helm.sh/docs/helm/helm_rollback/ (2026-10-15).
- SPA: invalidation takes minutes (https://docs.aws.amazon.com/whitepapers/latest/build-static-websites-aws/controlling-how-long-amazon-s3-content-is-cached-by-amazon-cloudfront.html, npd); it does not clear browser caches (https://aws.amazon.com/blogs/networking-and-content-delivery/cost-optimizing-your-aws-architectures-by-utilizing-amazon-cloudfront-features/, npd).
- Schema: expand, migrate, contract (https://martinfowler.com/bliki/ParallelChange.html, 2014-05-13). Alembic autogenerate needs manual review (https://alembic.sqlalchemy.org/en/latest/autogenerate.html, npd).
- RDS PITR makes a new instance (https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html, npd). Blue/green switchover: no reverse described; explicit statement UNCONF (https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/blue-green-deployments-switching.html, npd).
- OpenAI notice: GA at least 6 months. Listed shutdowns: gpt-5 and gpt-5-mini 2026-12-11; gpt-4o and gpt-4.1 2027-01-14. https://developers.openai.com/api/docs/deprecations (npd; verify dates before use).
- `CREATE INDEX CONCURRENTLY` leaves an invalid index on failure. https://www.postgresql.org/docs/current/sql-createindex.html (npd). pgvector: https://raw.githubusercontent.com/pgvector/pgvector/master/README.md (npd).

## 5. Conflicts with the current design text (facts only)
These apply if the design moves to the split above. Some are not conflicts today. Files are in arch/deep-dive/.
- 06 6.5, 08 8.6, 11.4: Kong serves the user edge `/v1/*`. Q1 studies an edge without Kong.
- 06 6.5, 08 8.3, 11.5, 14.4: Kong runs on localhost or as a sidecar. Service Connect adds a hop with a 15 s default per-request timeout; 06 6.2 expects long SSE turns.
- 06 6.5, 11.5: migrate, ingest, eval-probe and drills are run-task. They cannot use Service Connect.
- 06 6.5, 08 8.3: `/llm/*` protection uses `ip-restriction` on loopback. It fails when Kong is a separate service (inference).
- 08 8.3: status listener on localhost. An outside probe of `/status/ready` needs another address (inference).
- 08 8.3: task SG inbound from ALB only. A separate Kong service needs api, worker and job access to Kong (inference).
- 14.4 and 14.5a: ECR repos "keep 5". The lifecycle page lists no protection for images in use (inference).
- 14.8: code, SPA and Kong config roll back by circuit breaker and alarm. The breaker covers ECS deployments, not S3 SPA files (inference).
- 14.8: demo redeploys an old image digest. Old task definitions still read current parameter values (inference; SSM behaviour UNCONF).
- 14.8 says no blue/green for `deploy-prod`; drain 120 s and stop timeout 120 s match the Fargate maximum (no conflict).

## 6. UNCONFIRMED
- Edge: CloudFront Function limits; CloudFront timeout maximum; ALB buffering, body limit; SSE support statement; header prefix match; Authorization forwarding; FastAPI `max_body_size` support; API Gateway validation and streaming.
- Kong: topology advice; current K8s doc on long connections; /config worker and memory behaviour; DB-less rollback doc; `deck file lint`; worker_shutdown_timeout; ECS STOPSIGNAL; POST retry; caller view when down; named bypass user; incident postmortem.
- Images: native Fargate signature check; replication digest and copy-by-digest; python slim support; basic scan price; attestation plan.
- Rollback: all rollback times; SSM version selector; RDS "no way back" wording and restore time; Alembic downgrade wording; SPA recipe; index generation pattern.

## 7. Skeptic verdicts and corrections
Checked by ae24442c737dedacc. File: D5-skeptic.md. 15 claims: OK 10, WRONG 4, UNSUPPORTED 0, UNCONFIRMED 1.
- W1: added that Service Connect does not serve run-task jobs (sections 0, 1 row 10, 2, 5).
- W2: the WAF 16 KB rule needs oversize Match or a higher inspection limit (sections 0, 1).
- W3: section 5 cites corrected to 11.5, 14.4 and 14.5a.
- W4: row 10 owner and second layer marked "(inference)".
- U1: CloudFront timeout maximum stays UNCONFIRMED (sections 1, 6).
- Additions to OK items: hook does not cover run-task (inference); ALB idle range resolved; ECR purge statement added; row 2, WAF price, Kong 3.9.5 and breaker defaults.
