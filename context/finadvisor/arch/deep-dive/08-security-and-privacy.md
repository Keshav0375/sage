> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 8. Security and privacy (v3, AWS)

Rewrite for AWS per D6, D13, D18-D23, D27 and ADR-040, 041, 042, 045, 047, 049, amended by D29-D39 of [decision-v3.1](../../library/research/r5/decision-v3.1.md) (ADR-054 to ADR-057). The v2 text (GCP: Identity Platform, Cloud Armor, Model Armor, Cloud DLP, Secret Manager, BigQuery, Kafka ACLs) is superseded and kept only as history in section 8.10. Intent: personal learning project, public corpus, 3 synthetic firms, no real clients, not an authorised firm (frame). Evidence: OWASP LLM Top 10 2025 https://genai.owasp.org/llm-top-10/ ; r5b-A3 (Presidio, Kong plugins); https://developer.konghq.com/plugins/ai-proxy/ (Kong `ai-proxy`); r5b-A1 (network, IAM, SSM).

### 8.1 OWASP LLM Top 10 (2025) mapping

| ID | Risk | v3 controls | Test |
|---|---|---|---|
| LLM01 | Prompt injection | Retrieved passages (`S1`..`S6`) are spotlighted as data ([12.7](12-ai-system.md#127-guardrails-d6-adr-045)); injection heuristics on input; ingest scan + `quarantine/` before indexing (8.6); no tool loop on the default path (D1), so no tool can be hijacked; the model never receives tenant, tier, jurisdiction or `as_of` as arguments; verifiers check every model-written quote | injection ASR set in the eval harness ([13](13-evaluation-and-llmops.md)) |
| LLM02 | Sensitive information disclosure | Presidio pseudonymize before embed, LLM, traces and logs; PII-out scan per sentence; RLS FORCE plus honeytoken per firm; redacted-only logs and traces (8.5) | PII and leak matrix; leak = 0 gate |
| LLM03 | Supply chain | lockfile installs, trivy, pip-audit, gitleaks in PR CI ([14.3](14-delivery-workflows.md#143-pr-ci-d17)); images by digest; model ids from config with a `model_retirement_days` CI check (PR CI and the evals workflow; not a runtime metric) | CI |
| LLM04 | Data and model poisoning | bronze immutable with sha256; ingest scan and quarantine; dbt tests as contracts (ADR-046); tenant-scoped writes (a tenant cannot write `public`) | write leak matrix; quarantine tests |
| LLM05 | Improper output handling | strict JSON schema + citation verifier (quote must be in the chunk) + numeric gate before release ([12.5](12-ai-system.md#125-verifiers-bound-to-model-written-quotes)); SPA renders sanitized markdown only; error codes, never exception text | verifier unit tests; vitest |
| LLM06 | Excessive agency | default path has no tools; the exploratory `AGENTIC_FOLLOWUP` arm (max 2 extra rounds) is flag-off and read-only; `fa_app` has no write on content tables | L0 grants test |
| LLM07 | System prompt leakage | no secrets or tenant data in prompts; volatile text last; assume the prompt is public | red team set |
| LLM08 | Vector and embedding weaknesses | RLS on chunks for both retrieval legs; every retrieval SQL carries `valid_range @> as_of` (CI check); PII scrub before embed; one active embedding generation per read | leak matrix; CI SQL check |
| LLM09 | Misinformation | retrieve-first; confidence gate refusal (costs the rerank call, about $0.002, ESTIMATE) and `sufficient=false` refusal (D7, D37); every claim cited; standing disclaimer (informational, no personalised advice; r5-Q3) | faithfulness >= 0.90, citation accuracy >= 0.95 gates |
| LLM10 | Unbounded consumption | Kong rate and size limits on `/v1/*`; request-count rate limit and 1 MB body limit (ASSUMPTION) on `/llm/*`; `max_completion_tokens=1200`; per-stage timeouts; LLM hard stop at $25/month (D24); 2 AWS Budgets; Athena workgroup scan cap 1 GB | load test on replay mode; budget drill |

### 8.2 Authentication and identity (D21, ADR-042)

1. One Cognito user pool. Users are admin-created (no self sign-up). Immutable custom attributes `custom:tenant_id` and `custom:role` (`advisor`, `compliance`, `admin`, mirrored to `users.role`, [05](05-data-model-and-storage.md)). The app client is created or updated in the `edge` stack because its callback URLs need the CloudFront domain ([14.4](14-delivery-workflows.md#144-environments-and-iac)). Managed login with Authorization-code + PKCE; the SPA holds no client secret.
2. The `api` verifies `iss`, `aud`, `token_use`, `exp` (required, no leeway; `iat` is not checked) and signature against a cached JWKS (https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-verifying-a-token.html). Kong does not verify JWTs (D21). The cache has a refresh on unknown `kid`.
3. Middleware reads `custom:tenant_id`, maps `sub` to `users.idp_sub`, loads tier, jurisdictions and role from `users` (short cache; the TTL bounds revocation; `custom:role` never authorizes), compares `tenants.home_cell` with `use1-a` (421 on mismatch, D27), then sets transaction-local settings ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)). Tokens carry identity only; entitlements come from the DB.
4. Unknown tenant or user is `UNAUTHENTICATED`; no tenant-discovery endpoint exists in v3 (single pool, claim-based).
5. No multi-login and no identity merge in v3 (D27). The claim name and "same email in two tenants" are checked in spike S-C2; the answer does not change v3 (one firm per user).
6. Kong strips client-supplied identity headers (`X-User-Id`, `X-Tenant-Id`, any `X-Forwarded-User`); the api never reads them.

### 8.3 Network and IAM (D18, D19, D20, D22)

| Surface | Control |
|---|---|
| Internet | CloudFront only (HTTPS on `*.cloudfront.net`); WAF managed rules on CloudFront, flag `waf_enabled` default on. Fallback if CloudFront is blocked: ALB HTTPS with an imported self-signed certificate |
| ALB | HTTP listener; security group allows only the CloudFront origin-facing prefix list; a listener rule requires the secret header from CloudFront (header value in SSM); any other request gets 403 |
| Task | one Fargate ARM task (kong, api, worker on localhost); task SG inbound from the ALB SG only; egress 443 plus 5432 to the RDS SG; tasks sit in public subnets with a public IPv4 because there is no NAT (D20), but nothing inbound is reachable except from the ALB SG |
| Kong | one DB-less container: inbound edge (`/v1/*`) and model egress (`/llm/*`, D29, D33); no admin API, status listener on localhost |
| RDS | private subnets (the only users of them), SG ingress from the task SG only, no public access, TLS enforced (`rds.force_ssl=1`, UNCONFIRMED on the free plan, falls back to `sslmode=require` in the client), pgvector 0.8.1, async pool 5 |
| S3 | gateway endpoint; Block Public Access on; bucket policies deny non-TLS; bootstrap bucket versioned |
| LLM egress | api, worker (online judge) or job -> Kong (localhost) -> OpenAI over 443; no code calls a provider directly (D29, ADR-054); Ollama is local development only (`OLLAMA_ENABLED=false` in AWS) |
| `/llm/*` routes (`answer`, `degrade`, `aux`, `offline`, `local`, `embeddings`) | not reachable from the internet: ALB listener rules forward only the public paths; `ip-restriction` allows loopback (and the compose network locally); `key-auth` with `hide_credentials: true`, so the consumer key is not sent to OpenAI. Test: `/llm/answer` through the ALB, also with a forged `X-Forwarded-For: 127.0.0.1`, returns 403/404 |
| CI to AWS | GitHub OIDC, three roles: plan-ro, env-admin, eval-rw; trust policy pins repo and branch/environment; no long-lived keys |

IAM roles (least privilege, one per process):

| Role | Grants |
|---|---|
| task execution role | ECR pull, CloudWatch Logs write to `/fa/<env_id>/*`, read of the SSM parameters named in the task definition `secrets` |
| `api` task role | S3 read on `silver/`; `xray:PutTraceSegments`, `cloudwatch:PutMetricData` (EMF is via logs, so likely none); no S3 write |
| `worker` / ingest run-task role | S3 read/write on `bronze/`, `silver/`, `quarantine/`, `events/`; Athena and Glue on the env workgroup; read/write on the persist caches |
| erasure run-task role | the worker grants plus S3 `DeleteObjectVersion` on the env buckets |
| `eval-rw` (OIDC) | write `evals/` in the bootstrap bucket; invoke nothing else |
| `env-admin` (OIDC) | create and destroy resources tagged `env=<id>`; scoped by a tag condition where the service supports it (ASSUMPTION: not all services do; the sweep is the backstop) |

### 8.4 Secrets and keys (D23)

SSM Parameter Store SecureString holds the OpenAI key, the Kong consumer key, the Langfuse keys, the DB password per role and the CloudFront secret header. The OpenAI key lives only in Kong (Kong `env` vault reference); `api`, `worker` and jobs have no provider key, only the Kong consumer key `KONG_LLM_API_KEY`. Values are written at `env-up` from GitHub environment secrets and injected by the ECS `secrets` field; they are removed with the env. No Secrets Manager (D23). Terraform marks them sensitive; state lives in the encrypted bootstrap bucket. The Settings class has no secret defaults and refuses to boot on a missing value (E0-T3, done). Gitleaks runs in CI.

KMS: no customer-managed keys (B section 5, `core`: "KMS none"); SSM SecureString uses the AWS-managed `aws/ssm` key, S3 uses SSE-S3, RDS storage encryption uses the AWS-managed key (ASSUMPTION: RDS free-plan encryption setting is on by default for new instances; verify in the `30-infra` plan). No per-subject keys, so crypto-shredding is not a v3 erasure mechanism (ADR-047). A customer-managed key costs money (R5), so it is deferred.

### 8.5 Leak-path controls

| Leak path | Control |
|---|---|
| Cross-tenant read or write; write into `public` | RLS ENABLE + FORCE on every table; policies by role; four roles `fa_owner`, `fa_app`, `fa_worker`, `fa_eval`; `fa_app` has no write on content; leak matrix in PR CI and on the `env` target ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)) |
| Startup with a superuser, BYPASSRLS or owner role, or a table without FORCE RLS | startup and `/readyz` assertions refuse to run ([05](05-data-model-and-storage.md)) |
| Settings leaking across pooled requests | transaction-local `set_config(..., true)`; no `SET ROLE`; unset raises (fail closed) |
| Advisor raises own tier or role | `users` UPDATE by `admin` only; `tenant_id` immutable; leak-matrix case |
| Cached answer across tenants, tiers or after an ACL change | `answer_cache` key carries tenant, tier set, jurisdictions, `acl_version`, `corpus_epoch` of the own and of the public tenant, `as_of`, `embed_gen`, `prompt_version`, model (no conversation history); hit re-verifies under RLS (D8, ADR-048); purge on erase |
| Wrong cell | principal returns 421; the tenant lookup is the only query before it, no content query (D27) |
| SECURITY DEFINER abuse | only `erase_subject()`; CI fails on any other |
| PII in logs and traces | JSON logs with `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`; no bodies, queries, prompts, exception text; SQL parameter capture off; Langfuse `capture_input`/`capture_output` off on sensitive spans and `mask_otel_spans` ([09](09-observability.md#91-tracing)); `user_hash` is SHA-256 of `users.id`, first 16 hex characters, unsalted |
| Tokens or bodies in gateway logs | Kong access log whitelist (no `Authorization`, bodies or query strings); rate-limit key is `sha256` of the client IP or token, never the raw token |
| Prompt, passage or answer text in model traces | the `langfuse-tracer` plugin exports ids, token counts, cost, latency, status and a hashed tenant; it never exports prompt, passage or answer text (D34) |
| Browser forges `X-FA-*` headers; internal headers reach OpenAI | Kong strips `X-FA-*` from inbound edge (`/v1/*`) traffic; `langfuse-tracer` removes them before the call goes upstream |
| Athena or gold bypass of RLS | gold tables hold counts, hashes and redacted fields only; the dbt role has no access to Postgres; workgroup scan cap 1 GB |
| Tampered or poisoned ingest | bronze immutable with sha256; quarantine path (8.6) |
| Honeytoken surfacing across firms | per-firm honeytoken strings; any cross-firm appearance fails the release gate (D10, [13.6](13-evaluation-and-llmops.md#136-release-gate)) |

### 8.6 Kong at the edge, ingest scan and the numeric gate

**Kong (D22, D29, D33, D34).** Kong 3.9.5 OSS, DB-less, free plugins plus one custom plugin, no Enterprise plugin. Edge (`/v1/*`): `request-transformer` or `pre-function` (strip client identity headers and `X-FA-*`), `rate-limiting` (local policy; one task, so no shared store), `request-size-limiting`, `correlation-id`; response buffering off for SSE (`: ping` every 15 s, ALB idle 300 s). Egress (`/llm/*`): `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`, `langfuse-tracer`; the edge size limit and `request-transformer` do not apply there (the one exception is the S-K1 fallback for embeddings: a plain Kong service whose `request-transformer` adds the key). `ai-prompt-guard` can now load but is not adopted: the prompt guard and PII scrub are in-app (D6). Which plugins load unlicensed is checked by spike S-K1 and `kong config parse` in CI. The v2 `file-log` to BigQuery audit is replaced by CloudWatch/S3 (ADR-041).

**Ingest scan (ADR-045).** (a) Parse-time sanitiser: drops script and style, comments, hidden text, zero-width and bidi characters, long base64 runs; diff count recorded per document. (b) Deterministic pattern list: instruction-override phrases, role markers, tool-call syntax, URLs outside an allow-list. (c) Presidio PII scan. A failing version is `quarantined`, its bytes go to `quarantine/`, no chunk is written, and an operator `release` or `reject` is recorded. The v2 Model Armor document screening step is gone (ADR-045).

**Query time.** Presidio pseudonymize input (fail closed); injection heuristics; results spotlighted; sentence-gated release. Verifiers, numeric gate and PII-out scan are in [12.5](12-ai-system.md#125-verifiers-bound-to-model-written-quotes). The numeric gate is a regex check that every number in a sentence appears in the quotes of that sentence's citations; its false-reject rate is measured in the eval harness (v2 proposed <= 3%, a measured value is still open).

Presidio "may not find all" PII (r5b-A3); DE/FR recall is unmeasured and the corpus is mostly EN (US/EU/UK public sources), so no claim is made beyond the PII test set.

### 8.7 Data egress and the demo posture

- One external model processor: OpenAI (D38). Prompt (answer, degrade, summary, contextual prefix, offline), rerank and embedding (ingest and query) text leaves AWS to OpenAI, always through Kong. Presidio still runs first. Langfuse Cloud receives traces (ids, hashes, redacted text from the api SDK spans; no prompt, passage or answer text from the plugin) and CloudWatch/X-Ray stay in the account. All data is public documents and synthetic firm documents; there is no real client data (frame, R5).
- `tenants.llm_egress_ack` is a column on `tenants` ([05](05-data-model-and-storage.md); default false, true for demo tenants): private text leaves only when true. It is acceptance, not a residency claim.
- Provider retention is outside the erasure promise (OpenAI; terms UNCONFIRMED; `store: false` is sent, UNCONFIRMED through Kong). No EU-only or residency claim is made; one region (us-east-1) and one cell (D27).
- The standing disclaimer ("informational only, no personalised advice; not an authorised firm") is in STATIC_POLICY and the UI footer (r5-Q3).

### 8.8 Role policy and licence footers

Application roles come from `users.role` (`custom:role` never authorizes): `advisor` (answer, citations, own conversations), `compliance` (advisor rights plus the quarantine summary, never raw quarantined text), `admin` (user and tier administration through the API, no answer tools). Because the default path has no tools (D1), the v2 role x tool matrix reduces to role x endpoint x output field, kept as data in the api and tested by a generated matrix test (ASSUMPTION: the v2 `policy.py` idea carries; the table is set in the tickets).

Licence footers carried from v2 (not cloud-specific; ADR-036 licence part is not superseded): the footer is built from the document's `licence_class` and a missing footer blocks release. Classes in the public corpus (D10): `us_gov` (eCFR, S2: unofficial compilation, not authentic), `eu_consolidated_ccby`, `esma_transformed`, `ogl` (wording in the v2 text, ADR-026; `ogl_fca`, `publisher` and `private_demo` classes are dropped: FCA is not a source, R3). Source terms: FINRA terms forbid bulk copy (source dropped).

### 8.9 Erasure (D13, D14, ADR-047)

The mechanism and the probe are in [05-1](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047): `erasure_ledger` first, `erase_subject()`, S3 object and version deletion, Parquet rewrite and gold rebuild, persist-cache deletion, one `erasure_proof` row. Security properties: the ledger holds salted hashes, never content; the write guard reads the ledger uncached; `erase_subject()` is EXECUTE-granted only to `fa_worker`; the proof row records per-store results.

Not claimed: provider retention (OpenAI, UNCONFIRMED); Postgres backups (retention 0, none exist, D19); signed receipts, canary drill and ledger replay (deferred, ADR-047).

**Langfuse erasure: OPEN.** Langfuse Cloud keeps traces for 30 days of access and holds ids and hashes only. Whether a best-effort delete by trace id works on Hobby is UNCONFIRMED; decision-v3 leaves it open (05-1 5.15 item 6, 09.7). Until resolved, the erasure promise excludes Langfuse; the control is data minimisation (no document text in traces) and the 30-day window. Listed in architecture section 6.

### 8.10 Open and superseded

Open (for architecture section 6): Langfuse trace delete (8.9); RDS TLS enforcement and encryption defaults on the free plan; `env-admin` tag-condition coverage; Kong unlicensed plugin set and custom plugin loading (S-K1); OpenAI retention terms; numeric-gate false-reject rate; Presidio DE/FR recall; Cognito claim behaviour (S-C2); CloudFront availability (S-A1).

Superseded (v2, GCP): Identity Platform tenants and `firebase.tenant`, `X-Serverless-Authorization`, Cloud Run invoker rules, Cloud Armor, Cloud SQL private IP via PSC, Direct VPC egress, Secret Manager, Workload Identity Federation, Model Armor screening, Cloud DLP, BigQuery authorized views and `maximum_bytes_billed`, Kafka ACLs and DLQ rules, per-cell Langfuse accounts, FCA purge fan-out through Kafka, tombstone sweeps and `erasure-replay`, multi-login (ADR-032). Replaced by ADR-040, 041, 042, 045, 046, 047, 049.

### 8.11 Config keys, failure modes and done-checks

Config keys (typed `Settings`, no secret defaults; values set in the owning ticket, none invented here):

| Key | Meaning |
|---|---|
| `waf_enabled` (Terraform var; env `WAF_ENABLED`) | WAF on CloudFront, default on (D22) |
| `rate_limit_per_min`, `request_max_bytes` | Kong rate and size limits (values in [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)) |
| `KONG_LLM_API_KEY` (secret, api, worker, jobs and kong), `OPENAI_API_KEY` (secret, kong only) | model egress keys ([12.10](12-ai-system.md#1210-config-keys-v31-target)) |
| `home_cell` | `use1-a`; 421 on mismatch (D27) |
| `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION`, `COGNITO_JWKS_URL`; `JWKS_CACHE_TTL_S`, `JWKS_STALE_TTL_S`, `JWKS_REFRESH_COOLDOWN_S`, `JWKS_TIMEOUT_S`, `JWKS_FETCH_ATTEMPTS`, `JWKS_RETRY_BACKOFF_S`; `PRINCIPAL_CACHE_TTL_S`, `PRINCIPAL_CACHE_MAX_ENTRIES` | JWT verification (8.2) |
| `presidio_fail_mode` | `closed` for input and ingest (8.6) |
| `llm_monthly_hard_stop_usd` (env `LLM_MONTHLY_HARD_STOP_USD`) | 25 (D24) |
| `model_retirement_days` | CI check window (8.1) |

Failure modes:

| Failure | Behaviour |
|---|---|
| JWKS fetch fails | keep last good keys 1 h, then 503 (no usable JWKS is not a 401) |
| Presidio error on input | reject `GUARD_ERROR` (fail closed) |
| Ingest scan hit | version `quarantined`, bytes to `quarantine/`, no chunk written |
| Startup finds superuser, BYPASSRLS, owner role or a table without FORCE RLS | api refuses to start; `/readyz` red |
| `/llm/*` call without the consumer key or from a disallowed address | rejected by Kong; no provider call |
| Wrong cell | 421; the tenant lookup is the only query before it, no content query |
| SSM parameter missing | task fails to start; `env-up` auto `env-down` |
| Honeytoken from another firm appears in an answer | release gate fails |

Done-checks (for the planner):
- Leak matrix (read, write, `public` write, cache) passes in PR CI and on the `env` target with 0 leaks.
- Grants test: `fa_app` has no write on content tables; `erase_subject()` is EXECUTE for `fa_worker` only.
- No long-lived AWS key in GitHub secrets; OIDC trust pins repo and environment.
- Sweep finds no public RDS, no open ALB SG rule beyond the CloudFront prefix list.
- `/llm/answer` through the ALB, also with a forged `X-Forwarded-For: 127.0.0.1`, returns 403/404; the `api` and `worker` containers have no `OPENAI_API_KEY`.
- Injection and PII sets run in the eval harness and report ASR and PII recall ([13](13-evaluation-and-llmops.md)).
- gitleaks, trivy and pip-audit green; `model_retirement_days` check green.
