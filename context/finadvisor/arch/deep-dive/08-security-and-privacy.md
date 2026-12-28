> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 8. Security and privacy (v3, AWS)

Rewrite for AWS per D6, D13, D18-D23, D27 and ADR-040, 041, 042, 045, 047, 049, amended by D29-D40 of [decision-v3.1](../../library/research/r5/decision-v3.1.md) (ADR-054 to ADR-057) and D41-D50 of [decision-v3.2](../../library/research/r5/decision-v3.2.md) (ADR-058 to ADR-067), and by [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-077). The v2 text (GCP: Identity Platform, Cloud Armor, Model Armor, Cloud DLP, Secret Manager, BigQuery, Kafka ACLs) is superseded and kept only as history in section 8.10. Intent: personal learning project, public corpus, 3 synthetic firms, no real clients, not an authorised firm (frame). Evidence: OWASP LLM Top 10 2025 https://genai.owasp.org/llm-top-10/ ; r5b-A3 (Presidio, Kong plugins); https://developer.konghq.com/plugins/ai-proxy/ (Kong `ai-proxy`); r5b-A1 (network, IAM, SSM).

### 8.1 OWASP LLM Top 10 (2025) mapping

| ID | Risk | v3 controls | Test |
|---|---|---|---|
| LLM01 | Prompt injection | Retrieved passages (`S1`..`S6`) are spotlighted as data ([12.7](12-ai-system.md#127-guardrails-d6-adr-045)); injection heuristics on input; ingest scan + `quarantine/` before indexing (8.6); no tool loop on the default path (D1), so no tool can be hijacked; the model never receives tenant, tier, jurisdiction or `as_of` as arguments; verifiers check every model-written quote | injection ASR set in the eval harness ([13](13-evaluation-and-llmops.md)) |
| LLM02 | Sensitive information disclosure | Presidio pseudonymize before embed, LLM, traces and logs; PII-out scan per sentence; RLS FORCE plus honeytoken per firm; redacted-only logs and traces (8.5) | PII and leak matrix; leak = 0 gate |
| LLM03 | Supply chain | lockfile installs, trivy, pip-audit, gitleaks in PR CI ([14.3](14-delivery-workflows.md#143-pr-ci-d17)); images by digest, signed and verified at prod deploy ([15](15-images-and-rollback.md)); model ids from config with a `model_retirement_days` CI check (PR CI and the evals workflow; not a runtime metric) | CI |
| LLM04 | Data and model poisoning | bronze immutable with sha256; ingest scan and quarantine; dbt tests as contracts (ADR-046); tenant-scoped writes (a tenant cannot write `public`) | write leak matrix; quarantine tests |
| LLM05 | Improper output handling | strict JSON schema + citation verifier (quote must be in the chunk) + numeric gate before release ([12.5](12-ai-system.md#125-verifiers-bound-to-model-written-quotes)); SPA renders sanitized markdown only; error codes, never exception text | verifier unit tests; vitest |
| LLM06 | Excessive agency | default path has no tools; the exploratory `AGENTIC_FOLLOWUP` arm (max 2 extra rounds) is flag-off and read-only; `fa_app` has no write on content tables | L0 grants test |
| LLM07 | System prompt leakage | no secrets or tenant data in prompts; volatile text last; assume the prompt is public | red team set |
| LLM08 | Vector and embedding weaknesses | RLS on chunks for both retrieval legs; every retrieval SQL carries `valid_range @> as_of` (CI check); PII scrub before embed; one active embedding generation per read | leak matrix; CI SQL check |
| LLM09 | Misinformation | retrieve-first; confidence gate refusal (costs the rerank call, about $0.001, ESTIMATE) and `sufficient=false` refusal (D7, D37); every claim cited; standing disclaimer (informational, no personalised advice; r5-Q3) | faithfulness >= 0.90, citation accuracy >= 0.95 gates |
| LLM10 | Unbounded consumption | three request limits (8.6); body limit on `/v1/*` (8.3 row 4); request-count rate limit and 1 MB body limit (ASSUMPTION) on `/llm/*`; `max_completion_tokens=1200`; per-stage timeouts; a monthly budget per tenant, reserved before the first paid call ([ADR-062](../decision-logs.md#adr-062-budget-per-tenant-with-reservations)); OpenAI project hard limit as the last stop (not instant); 2 AWS Budgets; Athena workgroup scan cap 1 GB | load test on replay mode; budget drill |

### 8.2 Authentication and identity (D21, ADR-042)

1. One Cognito user pool. Users are admin-created (no self sign-up). Immutable custom attributes `custom:tenant_id` and `custom:role` (`advisor`, `compliance`, `admin`, mirrored to `users.role`, [05](05-data-model-and-storage.md)). The app client is created or updated in the `edge` stack because its callback URLs need the CloudFront domain ([14.4](14-delivery-workflows.md#144-environments-and-iac)). Managed login with Authorization-code + PKCE; the SPA holds no client secret. Login and tokens in the browser: [17.7](17-frontend.md#177-login-and-tokens). Refresh token rotation is on; the refresh token life is 1 day (ASSUMPTION). Callback and logout addresses are registered for each environment.
2. The `api` verifies `iss`, `aud`, `token_use`, `exp` (required, no leeway; `iat` is not checked) and signature against a cached JWKS (https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-verifying-a-token.html). Kong gets no user request and verifies no JWT (D21). The cache has a refresh on unknown `kid`.
3. Middleware reads `custom:tenant_id`, maps `sub` to `users.idp_sub`, loads tier, jurisdictions and role from `users` (short cache; the TTL bounds revocation; `custom:role` never authorizes), compares `tenants.home_cell` with `use1-a` (421 on mismatch, D27), then sets transaction-local settings ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)). Tokens carry identity only; entitlements come from the DB.
4. Unknown tenant or user is `UNAUTHENTICATED`; no tenant-discovery endpoint exists in v3 (single pool, claim-based).
5. No multi-login and no identity merge in v3 (D27). The claim name and "same email in two tenants" are checked in spike S-C2; the answer does not change v3 (one firm per user).
6. Client-supplied identity headers are stripped at the edge; identity comes from the token only ([8.3](#83-network-and-iam-d18-d19-d20-d22)).

### 8.3 Network and IAM (D18, D19, D20, D22)

Request path ([ADR-070](../decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only)): user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI; SSE returns on the same path. Platform: ECS Fargate ARM ([ADR-068](../decision-logs.md#adr-068-platform-is-ecs-fargate-arm-not-eks)), services `api`, `kong`, `worker` ([ADR-072](../decision-logs.md#adr-072-three-services-and-scaling-on-open-streams)).

| Surface | Control |
|---|---|
| Internet | CloudFront only (demo: HTTPS on `*.cloudfront.net`; prod: own domain); WAF managed rules on CloudFront, flag `waf_enabled` default on: `AWSManagedRulesCommonRuleSet` with `SizeRestrictions_BODY` in count mode and `AWSManagedRulesKnownBadInputsRuleSet` (both ASSUMPTION); with the size rule the demo has 3 rules, and prod adds the rate rule (our size rule, row 4 below, limits the body). Demo fallback only, if CloudFront is blocked: the public ALB's HTTPS listener with an imported self-signed certificate (in `core`) accepts the addresses of `demo_allowed_cidrs` (empty by default) on 443, with no secret-header rule |
| Browser | A CloudFront response headers policy with a CSP on the default behavior and `/v1/*` (values in [17.9](17-frontend.md#179-security-headers-csp-sanitizing)). No custom error responses |
| Public ALB | demo: HTTP listener (CloudFront to ALB is not encrypted). prod: HTTPS only, ACM certificate (CloudFront [does not accept a self-signed one](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-https-cloudfront-to-custom-origin.html)). Both: security group allows only the CloudFront origin-facing prefix list (exception: the demo fallback above); a listener rule requires the secret header from CloudFront (`core` makes the value and stores it in SSM; `edge` reads it); path rules allow only the public paths, default fixed 404; idle timeout 300 s (api keep-alive 305 s) |
| Prod network | public subnets: public ALB and one NAT gateway per zone (2 zones). Private app subnets: services, jobs, internal ALB. Private data subnets: RDS and Valkey. S3 gateway endpoint. No task has a public IP. No interface endpoints |
| Demo network | public subnets with public IPs, no NAT; one task `[api, worker, valkey]` and a `kong` service behind the internal ALB ([ADR-075](../decision-logs.md#adr-075-demo-runs-the-real-kong-path)). Fallback if the destroy cap fails: a Kong sidecar in the one task and no internal ALB |
| Internal ALB | HTTPS with a certificate for our domain in prod, HTTP :80 in demo (no domain); ALB to Kong is HTTP inside the VPC (ASSUMPTION: acceptable); idle 120 s |
| Valkey | demo: localhost only. prod: ElastiCache for Valkey in private subnets, TLS required, encryption at rest, RBAC user, ingress from the api, worker and job SGs only ([ADR-058](../decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume)) |
| AWS accounts | prod is a separate account without destroy tools; the TTL reaper and destroy workflows refuse the prod account id ([ADR-059](../decision-logs.md#adr-059-two-profiles-demo-and-prod)) |
| Kong | own DB-less service, internal only, `/llm/*` only ([ADR-071](../decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb), 8.6); no admin API; status listener on 8100 for the internal ALB health check |
| RDS | private subnets (shared only with Valkey in prod), SG ingress from the api, worker and job SGs only, no public access, TLS enforced (`rds.force_ssl=1`, UNCONFIRMED on the free plan, falls back to `sslmode=require` in the client), pgvector 0.8.1. The budget tables `tenant_budget` and `budget_reservation` have RLS and narrow grants, and the extra `fa_worker` grants (`turn_events`, `erasure_ledger`, retention deletes) come with their tickets ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)); pool sizes are in [07](07-scaling-failure-modes-and-recovery.md#database-size-and-connections) |
| S3 | gateway endpoint; Block Public Access on; bucket policies deny non-TLS; bootstrap bucket versioned |
| LLM egress | api, worker (online judge) or job -> internal ALB -> Kong -> OpenAI over 443; ingest and eval-probe jobs -> their Kong sidecar; no code calls a provider directly (D29, ADR-054) |
| `/llm/*` routes (`answer`, `degrade`, `aux`, `offline`, `embeddings`) | not reachable from the internet: the public ALB has no Kong target and the Kong ALB is internal; `key-auth` with `hide_credentials: true`, so the consumer key is not sent to OpenAI ([6.5](06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054)) |
| CI to AWS | GitHub OIDC. Demo account: `plan-ro`, `env-admin`, `eval-rw`. Prod account: `plan-ro`, `prod-deploy`. The drift plan uses `plan-ro`, one per account; trust policy pins repo and branch/environment; no long-lived keys |

Security groups:

| Security group | Inbound | Outbound |
|---|---|---|
| public ALB | 443 (demo 80) from the CloudFront prefix list; demo fallback only: 443 from `demo_allowed_cidrs` | api:8000 |
| api | 8000 from the public ALB | internal ALB 443 (demo 80), RDS 5432, Valkey 6379, 443 |
| worker and jobs | none | as api; ingest and eval-probe also 443 to OpenAI through their sidecar |
| internal ALB | 443 (demo 80) from api, worker, jobs | Kong 8000 and 8100 |
| kong | 8000, 8100 from the internal ALB | 443; with `load_test=true` only, also the stub port (E8-T24) |
| RDS, Valkey | from api, worker, jobs | none |

Demo: the one shared task uses the `api` security group. It covers `api`, `worker` and `valkey`, because Valkey is on localhost.

Edge jobs and their owners ([ADR-070](../decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only)):

| # | Job | Owner | Second layer or note |
|---|---|---|---|
| 1 | Path allowlist, 404 | public ALB path rules, default fixed 404 | FastAPI router |
| 2 | Strip `X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User` | api middleware | identity comes from the token only |
| 3 | Strip inbound `X-FA-*` | api middleware; the api builds `/llm` headers from scratch | test: a forged `X-FA-Tenant-Hash` does not reach the tracer |
| 4 | 16 KB body limit on `/v1/*` | WAF size rule with oversize handling `Match` (`Continue` never blocks) | Starlette `max_body_size` >= 1.6.0; FastAPI support UNCONFIRMED |
| 5 | Fuse: `chat` 600, `chat-resume` 600, all other `/v1/` routes together 1,200 per minute per task (ESTIMATE; E8-T24 checks them) | api in-process counter; each process limits to the per-task value / `API_WORKERS` | prod only: WAF 2,000 per 5 min per IP, not precise |
| 6 | `X-Request-Id` | api middleware | requests that the edge blocks get none |
| 7 | SSE without buffering | api sends `: ping` every 15 s | CloudFront 30 s between packets, public ALB idle 300 s. AWS names no SSE support: test end to end |
| 8 | Access log whitelist | api structured log | CloudFront standard logs v2 with field selection, no query strings if the log format permits it, to an S3 log bucket of `core`, kept 30 days (ASSUMPTION); ALB access log off (it logs the full URL) |
| 9 | `/healthz`, `/readyz` | public ALB rule to the api target group | ALB health check on the api |
| 10 | `/llm/*` not reachable from the internet | security groups: the public ALB has no Kong target, the Kong ALB is internal | `key-auth` stays; there is no loopback `ip-restriction` rule |

The api also drops inbound `traceparent` ([09 9.1](09-observability.md#91-tracing)). The CloudFront `/v1/*` policy forwards `Authorization`, `Idempotency-Key`, `Last-Event-ID` and `CloudFront-Viewer-Address`.

Header removal is plain ASGI middleware in the api, not a CloudFront Function and not `BaseHTTPMiddleware`. The same code runs in compose, `kind`, demo and prod. Cost of this design: the route and limit rules are split between Terraform (ALB, WAF) and api code, and local compose has no ALB or WAF.

IAM roles (least privilege). All task and execution roles are in `core` ([14.4](14-delivery-workflows.md#144-environments-and-iac)). Each service (`api`, `kong`, `worker`) has its own task role, execution role, security group and deploy. The demo runs `api` and `worker` in one task, so it does not test separate roles.

| Role | Grants |
|---|---|
| task execution role (one per service and job family) | ECR pull, CloudWatch Logs write to `/fa/<env_id>/*`, read of the SSM parameters named in that task definition's `secrets` |
| `kong` task role | no AWS API grants |
| `api` task role | S3 read on `silver/`; `xray:PutTraceSegments` (X-Ray write), `cloudwatch:PutMetricData` (EMF is via logs, so likely none); no S3 write |
| `worker` task role; `ingest` job task role (same grants) | `xray:PutTraceSegments` (X-Ray write, `worker` only); S3 read/write on `bronze/`, `silver/`, `quarantine/`, `events/`, `gold/`, `athena-results/`; write of erasure tombstones under `erasure/tombstones/` ([07](07-scaling-failure-modes-and-recovery.md#backup-restore-and-tombstone-replay)); Athena and Glue on the env workgroup; read/write on the persist caches |
| erasure run-task role | the worker grants plus S3 `DeleteObjectVersion` and `ListBucketVersions` on the env data bucket, and `DeleteObject`, `DeleteObjectVersion` and `ListBucketVersions` on the cache prefixes of the persist bucket (`embeddings/`, `bronze-cache/`) |
| job roles (`migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger import, which also exports, `smoke-ledger-check`) | each job family has its own task role and execution role; S3: ledger import gets and puts `ledger/*` and `langfuse-units/*`, the reindex drill gets and puts `embeddings/*`, `eval-probe` has no S3 grant, the erasure drill as in its row above; a role that reads an object that may not exist also has `s3:ListBucket`; `smoke-ledger-check` only reads, as `fa_app`, with the tenant context of the smoke user's tenant (ASSUMPTION); only `migrate`, `seed`, `tenant-create` and `user-create` read the `fa_owner` password ([05 5.4](05-data-model-and-storage.md#54-roles-d13)) |
| `seed` task role | `cognito-idp:AdminCreateUser`, `AdminSetUserPassword` and `AdminGetUser` (a rerun reads the `sub`) on the env pool |
| `ops-prod` job roles | the ops jobs have their own task role; `tenant-create` and `user-create` follow the `seed` rules (DB roles: [05 5.4](05-data-model-and-storage.md#54-roles-d13)); `restore` grants: E8-T22; `user-create` has `cognito-idp:AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser` and `ListUsers` on the prod pool |
| `schema-check` schedule role (prod, EventBridge) | `ecs:RunTask` for the `schema-check` definition and `iam:PassRole` for its two roles, nothing else |
| demo shared task role | the union of `api` and `worker` |
| `eval-rw` (OIDC) | `ecs:RunTask` and `ecs:DescribeTasks` for the `eval-probe` and ledger-import definitions of the env, `iam:PassRole` for their roles, read of their logs, of `envs/*/env-report.json` (it holds the env outputs that `eval-run` needs, no secret) and of the smoke user; `cognito-idp:AdminInitiateAuth` on env user pools and `ssm:GetParameter` on the smoke user password (the eval run logs in); no read of Terraform state, because it holds secrets; write `evals/` and the ledger export |
| `plan-ro` (OIDC) | read only, plus state read; `ecr:StartImageScan` for `weekly-digest` (ASSUMPTION, [15.4](15-images-and-rollback.md#154-retention-and-weekly-check)) |
| `prod-deploy` (OIDC) | apply `dns-prod`, `core`, `edge`, `jobs`, `app`; run the prod jobs; `iam:PassRole` for the named roles; demo ECR read; prod ECR push, sign and verify; state, manifest and SPA objects; CloudFront invalidation; read of the smoke user password in SSM |
| `env-admin` (OIDC) | create and destroy resources tagged `env=<id>`; scoped by a tag condition where the service supports it (ASSUMPTION: not all services do; the sweep is the backstop); also writes state, the manifest and the ledger in the bootstrap bucket, pushes to ECR, writes to the SPA bucket and invalidates CloudFront |

### 8.4 Secrets and keys (D23)

SSM Parameter Store SecureString holds the OpenAI keys (separate projects with their own limits for chat, ingest and evals, [ADR-067](../decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals)), `VALKEY_URL` (one SecureString with user and password), the Kong consumer key, the Langfuse keys, the DB password per role, the CloudFront secret header, the smoke user password, the RDS master password and `ERASURE_HASH_SALT`. An OpenAI key lives only in Kong containers, the service and the job sidecars (Kong `env` vault reference); `api`, `worker` and jobs have no provider key, only the Kong consumer key `KONG_LLM_API_KEY`. Except the secret header, which `core` makes (8.3), demo values are written at `env-up` from GitHub environment secrets and removed with the env; prod values (same exception) come from the GitHub `prod` environment secrets; both are injected by the ECS `secrets` field. No Secrets Manager (D23). Terraform marks them sensitive; state lives in the encrypted bootstrap bucket. The Settings class has no secret defaults and refuses to boot on a missing value (E0-T3, done). Gitleaks runs in CI.

**Key rotation** ([ADR-071](../decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb)). A new key needs new tasks, because Kong OSS has only the `env` vault.
- OpenAI key: write the new key under a new SSM parameter name (for example `.../openai/v2`), register a new task definition, start new tasks, verify. An old task definition reads the current value of its parameter, so it still reads its old key.
- A rotation adds the `v2` parameter. `v1` stays in Terraform, and the execution role may read both, for the 7-day rollback window (ASSUMPTION). A second change then removes `v1`, and after it the old key is revoked. A leaked key skips the window: it is revoked at once; old task definition revisions then no longer work, and that is accepted.
- Consumer key (`KONG_LLM_API_KEY`): Kong accepts two credentials for one consumer; the second is `KONG_LLM_API_KEY_NEXT` (kong containers, optional). Deploy Kong, then the callers, and remove the old one after the 7-day window. The same parameter rule holds for this key (inference; test in compose) and for the ingest and eval sidecar keys.
- Workflow of a rotation: `infra-prod` adds the parameter (`core`), then `_deploy` with `current`. For the consumer key, Kong accepts both keys first, then the callers change.

KMS: no customer-managed keys (B section 5, `core`: "KMS none"); SSM SecureString uses the AWS-managed `aws/ssm` key, S3 uses SSE-S3, RDS storage encryption uses the AWS-managed key (ASSUMPTION: RDS free-plan encryption setting is on by default for new instances; verify in the `infra.yml` plan). No per-subject keys, so crypto-shredding is not a v3 erasure mechanism (ADR-047). A customer-managed key costs money (R5), so it is deferred.

### 8.5 Leak-path controls

| Leak path | Control |
|---|---|
| Cross-tenant read or write; write into `public` | RLS ENABLE + FORCE on every table; policies by role; four roles `fa_owner`, `fa_app`, `fa_worker`, `fa_eval`; `fa_app` has no write on content; leak matrix in PR CI and on the `env` target ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)) |
| Startup with a superuser, BYPASSRLS or owner role, or a table without FORCE RLS | startup and `/readyz` assertions refuse to run ([05](05-data-model-and-storage.md)) |
| Worker reads across tenants | the worker handles one tenant at a time: it lists the tenant ids, then opens one short transaction per tenant with `app.tenant_id` set; no policy sees all tenants. Its `messages` and `turn_events` policies (SELECT, UPDATE, DELETE) match the tenant only, not `app.user_id` |
| Settings leaking across pooled requests | transaction-local `set_config(..., true)`; no `SET ROLE`; unset raises (fail closed) |
| Advisor raises own tier or role | `users` UPDATE by `admin` only; `tenant_id` immutable; leak-matrix case |
| Cached answer across tenants, tiers or after an ACL change | Valkey key `fa:ac:{tenant_id}:{sha256}`, tenant from the verified token, hash fields as in [12.6](12-ai-system.md#126-caching-d4-d8-adr-048); every hit re-reads the cited passages under RLS and re-runs the verifiers; 24 h TTL; purge on erase (8.9) |
| Data leak through Valkey (`fa:rl:`, `fa:turn:` keys) | keys hold only uuids, a hash and a minute, never a question, name, email, IP or token; a stream gets an event only after the verifiers released it; resume first reads the turn row in Postgres under RLS |
| Wrong cell | principal returns 421; the tenant lookup is the only query before it, no content query (D27) |
| SECURITY DEFINER abuse | only `erase_subject()`; CI fails on any other |
| PII in logs and traces | JSON logs with `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`; no bodies, queries, prompts, exception text; SQL parameter capture off; Langfuse `capture_input`/`capture_output` off on sensitive spans and `mask_otel_spans` ([09](09-observability.md#91-tracing)); `user_hash` is SHA-256 of `users.id`, first 16 hex characters, unsalted |
| Tokens or bodies in access logs | api structured log with a field whitelist, CloudFront field selection, public ALB access log off (8.3 row 8); Kong access log whitelist for `/llm` calls (no `Authorization`, bodies or query strings); Kong limits by service, so it stores no token or IP as a rate-limit key |
| Prompt, passage or answer text in model traces | the `langfuse-tracer` plugin exports ids, token counts, cost, latency, status and a hashed tenant; it never exports prompt, passage or answer text (D34) |
| Browser forges `X-FA-*` headers; internal headers reach OpenAI | the api strips inbound `X-FA-*` and builds `/llm` headers from scratch (8.3 row 3); `langfuse-tracer` removes them before the call goes upstream |
| Athena or gold bypass of RLS | gold tables hold counts, hashes and redacted fields only; the dbt role has no access to Postgres; workgroup scan cap 1 GB |
| Browser error reports hold user text | only the fields of the whitelist in [17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces) are sent; no message text |
| Tampered or poisoned ingest | bronze immutable with sha256; quarantine path (8.6) |
| Honeytoken surfacing across firms | per-firm honeytoken strings; any cross-firm appearance fails the release gate (D10, [13.6](13-evaluation-and-llmops.md#136-release-gate)) |

### 8.6 Edge without Kong, ingest scan and the numeric gate

**Edge and Kong (D22, D29, D33, D34, [ADR-070](../decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only), [ADR-071](../decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb)).** The api is the edge; its jobs and owners are in 8.3. Kong is internal and serves `/llm/*` only: Kong 3.9.5 OSS, DB-less, free plugins plus one custom plugin, no Enterprise plugin. The route and plugin contract is in [6.5](06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054). The one exception to it is the S-K1 fallback for embeddings (a plain Kong service whose `request-transformer` adds the key). `ai-prompt-guard` can now load but is not adopted: the prompt guard and PII scrub are in-app (D6). Which plugins load unlicensed is checked by spike S-K1 and `kong config parse` in CI. The v2 `file-log` to BigQuery audit is replaced by CloudWatch/S3 (ADR-041).

**Request limits, three levels** ([ADR-064](../decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin), amended by ADR-070). The fuse runs before the token check, so it does not trust a client key; by IP one office would share a limit.

| Level | Limit | Purpose |
|---|---|---|
| WAF (prod only) | value in 8.3 row 5 | stops one abusive source |
| api, in-process fuse | per task and route group, values in 8.3 row 5 (ESTIMATE; E8-T24 checks them) | a fuse |
| api, after the token check | `RATE_LIMIT_USER_PER_MIN=6` (120 only in a demo environment during the end-to-end quality run, ASSUMPTION); `RATE_LIMIT_TENANT_PER_MIN=120` (default); counted in Valkey (`fa:rl:`) | the real user and tenant limit; 429 with `Retry-After` |

The limit after the token check fails open when Valkey is down. One-minute windows allow up to 2x at a window edge; accepted, because the budget limits money. Kong's `/llm` rate limit is a loop guard only ([6.5](06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054)).

**Ingest scan (ADR-045).** (a) Parse-time sanitiser: drops script and style, comments, hidden text, zero-width and bidi characters, long base64 runs; diff count recorded per document. (b) Deterministic pattern list: instruction-override phrases, role markers, tool-call syntax, URLs outside an allow-list. (c) Presidio PII scan. A failing version is `quarantined`, its bytes go to `quarantine/`, no chunk is written, and an operator `release` or `reject` is recorded. After a `release`, the next ingest run indexes that version without the scan (ASSUMPTION); after a `reject`, no run indexes it. The v2 Model Armor document screening step is gone (ADR-045).

**Query time.** Presidio pseudonymize input (fail closed); injection heuristics; results spotlighted; sentence-gated release. Verifiers, numeric gate and PII-out scan are in [12.5](12-ai-system.md#125-verifiers-bound-to-model-written-quotes). The numeric gate is a regex check that every number in a sentence appears in the quotes of that sentence's citations; its false-reject rate is measured in the eval harness (v2 proposed <= 3%, a measured value is still open).

Presidio "may not find all" PII (r5b-A3); DE/FR recall is unmeasured and the corpus is mostly EN (US/EU/UK public sources), so no claim is made beyond the PII test set.

### 8.7 Data egress and the demo posture

- One external model processor: OpenAI (D38). Prompt (answer, degrade, summary, contextual prefix, offline), rerank and embedding (ingest and query) text leaves AWS to OpenAI, always through Kong. Presidio still runs first. Langfuse Cloud receives traces (ids, hashes, redacted text from the api SDK spans; no prompt, passage or answer text from the plugin) and CloudWatch/X-Ray stay in the account. All data is public documents and synthetic firm documents; there is no real client data (frame, R5).
- `tenants.llm_egress_ack` is a column on `tenants` ([05](05-data-model-and-storage.md); default false, true for demo tenants): private text leaves only when true. It is acceptance, not a residency claim.
- Provider retention is outside the erasure promise (OpenAI; terms UNCONFIRMED; `store: false` is sent, UNCONFIRMED through Kong). No EU-only or residency claim is made; one region (us-east-1) and one cell (D27).
- The standing disclaimer ("informational only, no personalised advice; not an authorised firm") is in STATIC_POLICY and the UI footer (r5-Q3).

### 8.8 Role policy and licence footers

Application roles come from `users.role` (`custom:role` never authorizes): `advisor` (answer, citations, own conversations), `compliance` (advisor rights plus the quarantine summary, never raw quarantined text), `admin` (user and tier administration through the API, no answer tools). Because the default path has no tools (D1), the v2 role x tool matrix reduces to role x endpoint x output field, kept as data in the api and tested by a generated matrix test (ASSUMPTION: the v2 `policy.py` idea carries; the table is set in the tickets).

Licence footers carried from v2 (not cloud-specific; ADR-036 licence part is not superseded): the footer is built from the document's `licence_class` and a missing footer blocks release. Licence classes (D10): `us_gov` (eCFR, S2: unofficial compilation, not authentic), `eu_consolidated_ccby`, `esma_transformed`, `ogl`, `sec_filing` (S1) and `synthetic` (firm documents) (ASSUMPTION on both names and strings: `sec_filing` = "Source: SEC EDGAR, filed by the fund. Not investment advice."; `synthetic` = "Synthetic demo document. Not a real firm document.") (wording of the first four is in the v2 text, ADR-026; `ogl_fca`, `publisher` and `private_demo` classes are dropped: FCA is not a source, R3). Source terms: FINRA terms forbid bulk copy (source dropped).

### 8.9 Erasure (D13, D14, ADR-047)

The mechanism and the probe are in [05-1](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047): a tombstone (hashes only) to versioned S3 **before** erasing, `erasure_ledger` first, `erase_subject()`, S3 object and version deletion, Parquet rewrite and gold rebuild, persist-cache deletion, one `erasure_proof` row. Security properties: the ledger holds salted hashes, never content; the write guard reads the ledger uncached; `erase_subject()` is EXECUTE-granted only to `fa_worker`; the proof row records per-store results.

**Valkey purge** (both profiles): erasure writes a `cache.purge` row to the outbox, with its own aggregate so it does not delay other events. The worker deletes `fa:ac:{tenant}:*` and `fa:turn:{tenant}:*` by SCAN (all tenants for a public document), at once and again when the row is 2 min old, to catch running turns. After the second delete it scans again and sets `published_at` only when no key is left; after a crash or a Valkey error the row stays open and the delete runs again. The proof job only waits for `published_at`; it never connects to Valkey ([ADR-058](../decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume)).

**Replay after a restore** (prod): newer tombstones are replayed and `/readyz` stays red until done ([07](07-scaling-failure-modes-and-recovery.md#backup-restore-and-tombstone-replay), [ADR-065](../decision-logs.md#adr-065-recovery-backups-and-erasure-replay)). Erased data can live in prod backups for up to 14 days: tell customers. The demo has no backups (D19).

Not claimed: provider retention (OpenAI, UNCONFIRMED); signed receipts and canary drill (deferred, ADR-047).

**Langfuse erasure: OPEN.** Langfuse Cloud keeps traces for 30 days of access and holds ids and hashes only. Whether a best-effort delete by trace id works on Hobby is UNCONFIRMED; decision-v3 leaves it open (05-1 5.15 item 6, 09.7). Until resolved, the erasure promise excludes Langfuse; the control is data minimisation (no document text in traces) and the 30-day window. Listed in architecture section 6.

### 8.10 Open and superseded

Open (for architecture section 6): Langfuse trace delete (8.9); RDS TLS enforcement and encryption defaults on the free plan; `env-admin` tag-condition coverage; Kong unlicensed plugin set and custom plugin loading (S-K1); OpenAI retention terms; numeric-gate false-reject rate; Presidio DE/FR recall; Cognito claim behaviour (S-C2); CloudFront availability (S-A1).

Superseded (v2, GCP): Identity Platform tenants and `firebase.tenant`, `X-Serverless-Authorization`, Cloud Run invoker rules, Cloud Armor, Cloud SQL private IP via PSC, Direct VPC egress, Secret Manager, Workload Identity Federation, Model Armor screening, Cloud DLP, BigQuery authorized views and `maximum_bytes_billed`, Kafka ACLs and DLQ rules, per-cell Langfuse accounts, FCA purge fan-out through Kafka, tombstone sweeps and `erasure-replay`, multi-login (ADR-032). Replaced by ADR-040, 041, 042, 045, 046, 047, 049.

### 8.11 Config keys, failure modes and done-checks

Config keys (typed `Settings`, no secret defaults; values set in the owning ticket, none invented here):

| Key | Meaning |
|---|---|
| `waf_enabled` (Terraform var; env `WAF_ENABLED`) | WAF on CloudFront, default on (D22) |
| `RATE_LIMIT_FUSE_CHAT_PER_MIN`, `RATE_LIMIT_FUSE_RESUME_PER_MIN`, `RATE_LIMIT_FUSE_OTHER_PER_MIN` | api fuse: 600, 600, 1,200 per task (8.3 row 5) |
| `request_max_bytes` | body limit, 16 KB (8.3 row 4) |
| `demo_allowed_cidrs` (Terraform var) | source addresses of the demo CloudFront fallback; empty by default (8.3) |
| `VALKEY_URL` (one SSM SecureString, user and password) | `rediss://` in prod, `redis://localhost` in demo (8.3) |
| `RATE_LIMIT_USER_PER_MIN`, `RATE_LIMIT_TENANT_PER_MIN` | api request limits, 6 and 120 (8.6) |
| `RATE_LIMIT_CLIENT_EVENTS_PER_MIN` | client events per user per minute, 10 (ASSUMPTION; [17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces)) |
| `KONG_LLM_API_KEY` (secret, api, worker, jobs and kong), `KONG_LLM_API_KEY_NEXT` (secret, kong only, optional), `OPENAI_API_KEY` (secret, kong only) | model egress keys ([12.10](12-ai-system.md#1210-config-keys-v31-target)) |
| `home_cell` | `use1-a`; 421 on mismatch (D27) |
| `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION`, `COGNITO_JWKS_URL`; `JWKS_CACHE_TTL_S`, `JWKS_STALE_TTL_S`, `JWKS_REFRESH_COOLDOWN_S`, `JWKS_TIMEOUT_S`, `JWKS_FETCH_ATTEMPTS`, `JWKS_RETRY_BACKOFF_S`; `PRINCIPAL_CACHE_TTL_S`, `PRINCIPAL_CACHE_MAX_ENTRIES` | JWT verification (8.2) |
| `presidio_fail_mode` | `closed` for input and ingest (8.6) |
| `model_retirement_days` | CI check window (8.1) |

Failure modes:

| Failure | Behaviour |
|---|---|
| JWKS fetch fails | keep last good keys 1 h, then 503 (no usable JWKS is not a 401) |
| Presidio error on input | reject `GUARD_ERROR` (fail closed) |
| Ingest scan hit | version `quarantined`, bytes to `quarantine/`, no chunk written |
| Startup finds superuser, BYPASSRLS, owner role or a table without FORCE RLS | api refuses to start; `/readyz` red |
| `/llm/*` call without the consumer key | rejected by Kong; no provider call |
| Wrong cell | 421; the tenant lookup is the only query before it, no content query |
| SSM parameter missing | task fails to start; `env-up` auto `env-down` |
| Valkey down | api request limits fail open with an alarm; other uses in [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery) |
| Erasure replay running after a restore | `/readyz` red |
| Honeytoken from another firm appears in an answer | release gate fails |

Done-checks (for the planner):
- Leak matrix (read, write, `public` write, cache) passes in PR CI and on the `env` target with 0 leaks.
- Grants test: `fa_app` has no write on content tables; `erase_subject()` is EXECUTE for `fa_worker` only.
- No long-lived AWS key in GitHub secrets; OIDC trust pins repo and environment.
- Sweep finds no public RDS, no open public ALB SG rule beyond the CloudFront prefix list.
- Prod: Valkey is private and refuses a connection without TLS and the RBAC user; destroy tools refuse the prod account id.
- The `cache.purge` row gets `published_at` only when a scan finds no key; the erasure proof waits for it; a restore drill replays the tombstones.
- Plan test: the public ALB has no Kong target and its default action is a fixed 404; a forged `X-FA-Tenant-Hash` does not reach the tracer; the `api` and `worker` containers have no `OPENAI_API_KEY`.
- Injection and PII sets run in the eval harness and report ASR and PII recall ([13](13-evaluation-and-llmops.md)).
- gitleaks, trivy and pip-audit green; `model_retirement_days` check green.
- The headers of [17.9](17-frontend.md#179-security-headers-csp-sanitizing) are present on `/`, on a deep link and on a missing asset.
