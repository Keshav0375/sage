> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
# finadvisor: tech stack (v3, AWS)

Binding. Source: [decision-v3](../../library/research/r5/decision-v3.md), [decision-v3.1](../../library/research/r5/decision-v3.1.md) and [decision-v3.2](../../library/research/r5/decision-v3.2.md) (D1-D50, with D41-D50 = ADR-058 to ADR-067), [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-077; ADR-040 to ADR-077), [decision-v3.4](../../library/research/r6/decision-v3.4-build-first-demo-last.md) (ADR-078, ADR-079) and the AWS docs research [r5b synthesis](../../library/research/r5b/synthesis.md). The v2 GCP stack (Cloud Run, Cloud SQL, BigQuery, Identity Platform, GCS, Cloud Armor, Model Armor, Secret Manager, Confluent, Memorystore, Dagster) is history; it is superseded by ADR-040 to ADR-053 and lives in git.

Conventions. "Pin at implementation" = decision-v3 gives no version; the implementing ticket pins it in the lockfile or image digest and updates this table. No version here is guessed: versions in the column come from decision-v3, the v2 table (carried where the library is unchanged) or r5b. Everything installs from lockfiles; images are referenced by digest. Region us-east-1. Two profiles ([ADR-059](../decision-logs.md#adr-059-two-profiles-demo-and-prod)): **demo** on the AWS free plan and Langfuse Hobby, nothing paid beyond them (R5); **prod** on a paid, separate AWS account (cost: [2.5](02-quality-attributes.md#25-cost-monthly-us-east-1)). A row without a profile holds for both.

## 11.1 Runtime and application

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| Language (backend) | Python | 3.12 (as built); image by digest | ADR-040 | https://docs.python.org/3.12/ |
| Backend framework | FastAPI | 0.168.1 | ADR-040. Native SSE uses `itemSchema` in OpenAPI ([17.4](17-frontend.md#174-api-contract)) | https://fastapi.tiangolo.com/ |
| SSE | `fastapi.sse` `EventSourceResponse`; 8 event types, `: ping` 15 s | with FastAPI 0.168.1 (alt: sse-starlette 3.6) | ADR-044, ADR-063 (resume from a Valkey stream) | https://fastapi.tiangolo.com/ |
| Edge jobs in the api | plain ASGI middleware (not `BaseHTTPMiddleware`): header strip, per-task request fuse, request id, access log; body limit by WAF plus Starlette `max_body_size` | Starlette >= 1.6.0 (FastAPI support UNCONFIRMED) | ADR-070 | https://www.starlette.io/ |
| ASGI server | uvicorn; demo: one process per container; prod: one api process per vCPU | pin at implementation | ADR-040 | https://www.uvicorn.org/ |
| Settings / schemas | pydantic, pydantic-settings | pin at implementation | ADR-040 | https://docs.pydantic.dev/latest/ |
| ORM / DB access | SQLAlchemy (asyncio), pool per process: demo 5, prod 10 | 2.1 | ADR-049 | https://docs.sqlalchemy.org/ |
| DB driver | asyncpg | 0.32 | ADR-049 | https://magicstack.github.io/asyncpg/current/ |
| Migrations | Alembic, run as `ecs run-task` of the api image (`migrate`) | 1.20 | ADR-040 | https://alembic.sqlalchemy.org/ |
| Logging | structured JSON logs with trace id, redacted | structlog (as built); pin at implementation | ADR-051 | https://www.structlog.org/ |
| HTTP client | httpx (version as built; model calls are OpenAI-compatible HTTP to Kong, 11.3) | 0.28.1 | ADR-046, ADR-054 | https://www.python-httpx.org/ |
| AWS SDK | boto3 (S3 embedding cache) | 1.45.8 | ADR-046 | https://boto3.amazonaws.com/v1/documentation/api/latest/index.html |
| AWS mocks (test only) | moto with the `s3` extra | 5.2.7 | ADR-052 | https://docs.getmoto.org/ |
| Signature checks | cryptography (Ed25519 for the cell directory); imported directly, but only a transitive dependency (not declared in `pyproject.toml`) | 51.0.1 (lockfile) | ADR-049 | https://cryptography.io/ |
| Frontend: build runtime | Node.js LTS | 26 | ADR-078 | https://nodejs.org/dist/index.json |
| Frontend: UI library | React | 19.3.1 | ADR-078 | https://www.npmjs.com/package/react |
| Frontend: language | TypeScript (not 7: `openapi-typescript` needs ^5, `typescript-eslint` needs < 6.1) | 5.9.3 | ADR-078 | https://www.npmjs.com/package/typescript |
| Frontend: build | Vite with `@vitejs/plugin-react` | 8.4.6; 6.4.0 | ADR-078 | https://www.npmjs.com/package/vite , https://www.npmjs.com/package/@vitejs/plugin-react |
| Frontend: routing | `react-router` | 8.5.5 | ADR-078 | https://www.npmjs.com/package/react-router |
| Frontend: server data | `@tanstack/react-query` | 5.108.11 | ADR-078 | https://www.npmjs.com/package/@tanstack/react-query |
| Frontend: API types and client | `openapi-typescript`; `openapi-fetch` | 7.13.0; 0.17.0 | ADR-078 | https://www.npmjs.com/package/openapi-typescript , https://www.npmjs.com/package/openapi-fetch |
| Frontend: SSE parser | `eventsource-parser` | 4.1.4 | ADR-078 | https://www.npmjs.com/package/eventsource-parser |
| Frontend: markdown | `react-markdown` | 10.1.0 | ADR-078 | https://www.npmjs.com/package/react-markdown |
| Frontend: page speed | `web-vitals` | 6.2.3 | ADR-078 | https://www.npmjs.com/package/web-vitals |
| Frontend: lint | ESLint with `typescript-eslint` | 10.17.0; 8.77.0 | ADR-078 | https://www.npmjs.com/package/eslint , https://www.npmjs.com/package/typescript-eslint |
| Frontend: unit and integration tests | vitest, `@vitest/coverage-v8`, `@testing-library/react` | 5.1.2; 5.1.2; 16.3.3 | ADR-078 | https://www.npmjs.com/package/vitest , https://www.npmjs.com/package/@testing-library/react |
| Frontend: accessibility tests | `axe-core`; `@axe-core/playwright` | pin at implementation; 4.14.1 | ADR-078 | https://www.npmjs.com/package/axe-core , https://www.npmjs.com/package/@axe-core/playwright |
| Frontend: browser tests | `@playwright/test` | 1.66.1 | ADR-078 | https://www.npmjs.com/package/@playwright/test |
| Contract check | oasdiff | 1.46.0 | ADR-078 | https://github.com/oasdiff/oasdiff/releases |
| Frontend: local container | `nginx/nginx-unprivileged`, local and CI only | stable 1.30, by digest | ADR-078 | https://github.com/nginx/docker-nginx-unprivileged |

## 11.2 Data

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| Database | Amazon RDS for PostgreSQL, private subnets, no RDS Proxy. demo: `db.t4g.micro`, single-AZ, 20 GB gp3, `backup_retention_period=0`, no log exports, no enhanced monitoring. prod: Multi-AZ, `db.t4g.medium` / `db.m7g.large` / `db.m7g.xlarge` (L1 / L2 / L3), 14 days PITR, deletion protection | PG17 | ADR-040 (D19), ADR-065 | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_PostgreSQL.html |
| Vector search | pgvector, HNSW m=16, ef_construction=64, ef_search=40; dim 1024 | 0.8.1 | ADR-040, ADR-046 (D12) | https://github.com/pgvector/pgvector |
| Full-text search | tsvector + GIN, RRF k=60 with HNSW | PG17 built-in | ADR-044 | https://www.postgresql.org/docs/17/textsearch.html |
| Tenancy | RLS ENABLE + FORCE on every table; roles `fa_owner`, `fa_app`, `fa_worker`, `fa_eval`; no partitions (deferred) | PG17 | ADR-049 | https://www.postgresql.org/docs/17/ddl-rowsecurity.html |
| Versioning | bitemporal `valid_range` + `system_range` (D13 `recorded_at`), `as_of` hard filter; `embedding_generations` + active pointer | PG17 range types | ADR-049 | [05](05-data-model-and-storage.md) |
| Valkey ("Redis" in this arch) | exactly three uses: answer cache, request limits, SSE resume stream. demo: container in compose and in the app task, no disk, `maxmemory 128mb`. prod: ElastiCache for Valkey, node-based, cluster mode off, primary + replica in 2 zones, `cache.t4g.micro` / `small` / `medium`, TLS, RBAC. Both: `volatile-lru`; client library pinned at implementation. `VALKEY_URL`: `rediss://` in prod, `redis://localhost` in demo | Valkey 8 | ADR-058 | https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/ |
| Answer cache | Valkey, exact sha256 key, TTL 24 h | n/a | ADR-058 (ADR-048 key fields stay) | [12.6](12-ai-system.md#126-caching-d4-d8-adr-048) |
| Outbox / jobs | `ingest_jobs`, `outbox`, `SKIP LOCKED`, relay in `worker`; D28 contract for a later Kafka lane | n/a | ADR-046 | [05](05-data-model-and-storage.md) |
| Object storage | Amazon S3: `bronze/` (immutable, sha256), `silver/`, `quarantine/`; bootstrap bucket (tf state + lockfile, evals, spend ledger, embedding + bronze caches); S3 gateway endpoint | managed | ADR-046 | https://docs.aws.amazon.com/AmazonS3/latest/userguide/ |
| Warehouse | Amazon Athena + AWS Glue catalog; gold `corpus_stats`, `eval_results`, `llm_usage`; plain Parquet (Iceberg deferred) | managed | ADR-046, ADR-047 | https://docs.aws.amazon.com/athena/ |
| Transformation | dbt Core with `dbt-athena`; dbt tests as contracts | pin at implementation | ADR-046 | https://docs.getdbt.com/ |
| Validation | Pandera on silver (pandas backend), `PANDERA_VALIDATION_DEPTH=SCHEMA_AND_DATA` | 0.35.0 (carried from v2) | ADR-046 | https://pandera.readthedocs.io/ |
| Document parsing | Docling | pin at implementation | ADR-046 | https://docling-project.github.io/docling/ |
| Orchestration | none: Postgres outbox + `worker` + GitHub workflows (Dagster dropped) | n/a | ADR-046 | n/a |

## 11.3 AI system

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| LLM (answer) | OpenAI chat completions through Kong `/llm/answer`, streamed strict JSON schema, `reasoning_effort=none` | `gpt-6.1-terra` | ADR-055, ADR-057 (D31, D37) | https://platform.openai.com/docs/models/gpt-6.1-terra |
| LLM (degrade tier; rerank, history summary, contextual prefix) | OpenAI through `/llm/degrade` and `/llm/aux`, effort `none` | `gpt-6-luna` | ADR-055 | https://platform.openai.com/docs/models/gpt-6-luna |
| LLM (offline: golden-set generation, judge calibration) | OpenAI through `/llm/offline`, effort `low`, standard rate (no Batch) | `gpt-6.2-sol`, model id from config | ADR-055 | https://platform.openai.com/docs/models |
| Last tier | retrieval-only passages, $0 | n/a | ADR-043 | [12](12-ai-system.md) |
| LLM client | in-process `llm_gateway`: one `LLMGateway.stream(GatewayRequest)`; OpenAI-compatible HTTP to Kong; route picked from the role; per-tenant budget reserve, 100 slots per process with a 2 s wait (memory guard), shed ladder, one retry on `/llm/answer` and `/llm/degrade` only (SDK and Kong retries off), breaker per process; prompt cache: request `prompt_cache_options: {"mode": "explicit"}` with `prompt_cache_breakpoint` on the last content part of the static policy (rerank and aux: explicit mode, no breakpoint), read `usage.prompt_tokens_details.cache_write_tokens` (Kong pass-through: E2-T1 must prove it) | library: pin at implementation | ADR-054 (D29, D33), ADR-060, ADR-062 | [12.1](12-ai-system.md#121-components-and-interfaces) |
| Embeddings | OpenAI `text-embedding-3-small`, `dimensions=1024`, through `/llm/embeddings`; embedding cache sha256(chunk)+model+dim; the client keeps its 3 calls (for a question, all fit in the 350 ms limit) | `text-embedding-3-small` (S-E1 confirms latency) | ADR-056 (D35) | https://platform.openai.com/docs/models/text-embedding-3-small , https://platform.openai.com/docs/guides/embeddings |
| Reranker | `gpt-6-luna` scores 15 candidates (`RERANK_CANDIDATES`; kept only if the eval holds against 30, else 30 cut to 300 tokens each) in one structured-output call, keep 6, through `/llm/aux`; p95 target < 700 ms, hard timeout 1,500 ms, no retry | `gpt-6-luna` (S-E1: latency and failure rate UNCONFIRMED) | ADR-056 (D36), ADR-060, ADR-061 | [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9) |
| PII | Microsoft Presidio in-process, spaCy `en_core_web_sm` (English only; DE/FR recall measured before any claim) | presidio-analyzer 2.2.366 (PyPI 2026-10-27, carried from v2, not rechecked) | ADR-045 | https://microsoft.github.io/presidio/ |
| Guards | injection heuristics, spotlighted results, ingest scan + quarantine, output verifiers (citation, numeric), PII-out scan; no Model Armor, no Cloud DLP, no hot-path ApplyGuardrail | in-app code | ADR-045 | [12.7](12-ai-system.md#127-guardrails-d6-adr-045) |
| Evaluation | Ragas (collections API), promptfoo (red team), own harness targets `local` and `env`; four-arm ladder A0-A3; replay-mode PR smoke (40 fixtures, 0 live calls) | pin at implementation | ADR-050 | https://docs.ragas.io/ , https://www.promptfoo.dev/ |

## 11.4 Edge, identity, secrets

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| CDN / TLS | Amazon CloudFront (OAC to the SPA bucket). demo: HTTPS on `*.cloudfront.net`; fallback ALB HTTPS with imported self-signed cert if blocked (S-A1). prod: own domain and ACM certificate. A CloudFront Function for deep links and a response headers policy ([17](17-frontend.md)) | managed | ADR-041 (D22) | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/ |
| WAF | AWS WAF on CloudFront, 1 ACL, flag default on. Both profiles have a 16 KB body size rule on `/v1/*` (oversize handling Match). prod also has a rate rule of 2,000 per 5 min per IP | managed | ADR-041, ADR-064, ADR-070 | https://docs.aws.amazon.com/waf/ |
| Load balancer | Public ALB to the api only: CloudFront prefix list + secret header, path allowlist with a fixed 404 default, idle 300 s; demo HTTP, prod HTTPS only, 2 zones. Internal ALB to Kong only: idle 120 s; demo HTTP :80, prod HTTPS with a certificate for our domain | managed | ADR-064, ADR-070, ADR-071 | https://docs.aws.amazon.com/elasticloadbalancing/latest/application/ |
| API gateway | Kong Gateway OSS, DB-less, its own internal service; `/llm/*` only, no user route (the api sends `X-FA-Trace-Sample: 1` or `0`, absent = 1; `key-auth`, `rate-limiting`, `ai-proxy`, custom Lua `langfuse-tracer`); no Enterprise plugins; does not verify JWTs ([06](06-interfaces-and-contracts.md)) | `kong:3.9.5` (bump from 3.9.4 in E7-T8; S-K1 confirms `ai-proxy` and plugin loading) | ADR-054, ADR-070, ADR-071 | https://developer.konghq.com/gateway/ , https://developer.konghq.com/plugins/ai-proxy/ |
| Identity | Amazon Cognito one user pool, admin-created users, immutable `custom:tenant_id` + `custom:role`, managed login, Authorization-code + PKCE | managed | ADR-042 (D21) | https://docs.aws.amazon.com/cognito/latest/developerguide/ |
| JWT verify | in api: iss, aud, token_use, exp against cached JWKS | PyJWT with the `crypto` extra, 2.15.1 | ADR-042 | https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-verifying-a-jwt.html |
| Secrets | SSM Parameter Store SecureString, injected by ECS `secrets`, written at env-up, destroyed with env; a rotated key gets a new parameter name ([08](08-security-and-privacy.md)); no Secrets Manager | managed | ADR-040 (D23) | https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html |

## 11.5 Compute, network, IaC, delivery

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| Compute | ECS on Fargate, ARM64. prod: three services `api`, `kong`, `worker` (`api` and `worker` run the `fa-api` image), each with its own roles, security group and deploy; `api` scales on `open_streams` and CPU ([07](07-scaling-failure-modes-and-recovery.md)). demo: one task [`api`, `worker`, `valkey`], 1 vCPU / 2 GB, plus the `kong` service (0.5 vCPU / 1 GB). Ingest, migrate, eval-probe, drills = `ecs run-task` of `fa-api`; ingest and eval-probe add a `kong` sidecar | Fargate platform latest; images by digest | ADR-068, ADR-071, ADR-072 | https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ |
| Registry and images | Amazon ECR, arm64 `fa-api` and `fa-kong`, repositories in the bootstrap stack; basic scan on push, SBOM and provenance; prod signs the promoted digest with ECR managed signing and the deploy job verifies it ([15](15-images-and-rollback.md)) | managed | ADR-052, ADR-073 | https://docs.aws.amazon.com/AmazonECR/latest/userguide/ |
| Network | prod: 2 zones; public subnets for the public ALB and one NAT gateway per zone; private app subnets for services, jobs and the internal ALB; private data subnets for RDS and Valkey; no task has a public IP; no interface endpoints. demo: public subnets with public IPs, no NAT, RDS private. Both: S3 gateway endpoint; one security group per role ([08](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)) | managed | ADR-068, ADR-071 | https://docs.aws.amazon.com/vpc/latest/userguide/ |
| IaC | Terraform with S3 native lockfile (`use_lockfile`); bootstrap stack persists, env stack created and destroyed; the GitHub Terraform provider manages rulesets and environments (`terraform/github/`); scope of all code: [16](16-everything-as-code.md) | Terraform >= 1.11 (S3 locking GA 2025-02-27); provider pins at implementation | ADR-052 (D25), ADR-077 | https://developer.hashicorp.com/terraform/language/backend/s3 , https://registry.terraform.io/providers/integrations/github/latest/docs |
| Kubernetes (not in the release path) | one plain kustomize base `deploy/k8s/`, run on a local `kind` cluster in CI; gates no product merge; no Helm, operator or GitOps | pin at implementation | ADR-069 | https://kind.sigs.k8s.io/ |
| IaC checks | terraform fmt/validate, tflint, checkov | pin at implementation | ADR-052 (D17) | https://www.checkov.io/ |
| CI / CD | GitHub Actions, GitHub-hosted runners, OIDC to AWS roles; manual-dispatch order bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep (demo). prod: `deploy-prod` with approval, rolling update and alarm rollback; load test with a stub OpenAI before each load step | pin actions by SHA | ADR-052 (D25), ADR-066 | https://docs.github.com/actions |
| TTL reaper (demo only; refuses the prod account) | GitHub cron (layer 1) + bootstrap Lambda with EventBridge at TTL+2h (layer 2, conditional on the free-plan spike) | managed | ADR-052 | https://docs.aws.amazon.com/lambda/ |
| Post-destroy sweep | Resource Groups Tagging API, Resource Explorer, direct API checks, aws-nuke dry-run, next-day Cost Explorer | aws-nuke pin at implementation | ADR-052 | https://github.com/ekristen/aws-nuke |

## 11.6 Observability and spend

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| LLM observability | Langfuse Cloud: demo Hobby; prod Core, sampled 10 / 10 / 2% by the same hash of the trace id in SDK and plugin. Python SDK 5.x behind a wrapper (E0-T8) for pipeline spans and scores; generations from the Kong `langfuse-tracer` plugin over OTLP HTTP/JSON; client-side unit counter; prompts Git-canonical, mirrored best-effort | langfuse 5.x (5.1.0 seen in v2 evidence); pin at implementation | ADR-051 (D24), ADR-054 (D34) | https://langfuse.com/docs , https://langfuse.com/integrations/native/opentelemetry |
| Traces | OpenTelemetry SDK, OTLP with SigV4 to X-Ray; fallback ADOT sidecar, then logs-only (S-O1) | pin at implementation | ADR-051 | https://opentelemetry.io/docs/ , https://docs.aws.amazon.com/xray/ |
| Metrics / logs | CloudWatch EMF (demo: <= 10 metrics; prod: `open_streams` drives api scaling), JSON logs with trace id. demo: 4 alarms. prod: logs 30 days, 15 custom metric names (with `open_streams`), 14 alarms (with Kong healthy < 2 and `/llm` errors) ([09](09-observability.md)) | managed | ADR-051, ADR-066, ADR-072 | https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/ |
| Spend | 2 AWS Budgets (free); spend ledger = Postgres table, exported to the bootstrap bucket at env-down; monthly budget per tenant in Postgres, reserve before and settle after (demo limits add up to $25); separate OpenAI projects for chat, ingest and evals | managed | ADR-051, ADR-062, ADR-067 | https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html |

## 11.7 Rejected or retired (history, not current)

| Item | Why | ADR |
|---|---|---|
| Aurora Serverless v2 | Free plan allows express configuration only (IAM-only, 1 GB) | ADR-040 |
| Redshift Serverless | Unavailable on the free plan | ADR-046 |
| Anthropic (LLM), Voyage (embeddings, rerank), Bedrock adapter stub | Removed: the only provider is OpenAI | ADR-055, ADR-056 (D30, D40) |
| Bedrock live route, Bedrock ApplyGuardrail on the hot path | Superseded in part: Bedrock is removed altogether (D30) | ADR-043, ADR-045, ADR-055 |
| Kong `ai-proxy-advanced`, `ai-rate-limiting-advanced` | Need a licence; one model per route and request-count `rate-limiting` instead. The old "no Kong on LLM egress" rule is superseded (D29) | ADR-054 |
| Cross-encoder reranker on the task CPU | Too slow on 1 vCPU: one CPU test, about 10 s for 20 passages with bge-reranker-v2-m3, about 1 s with MiniLM (https://raw.githubusercontent.com/zaidwhy/tiebreak/main/README.md ) | ADR-056 |
| OpenAI Batch and Files endpoints | Not used in v3.1: they would need `preserve` routes; offline cost is at the standard rate | ADR-054 |
| Cohere Rerank 4 Fast | New data processor (ADR-038); rerank is by `gpt-6-luna`, which replaced the earlier default | ADR-050, ADR-056 |
| DynamoDB | The spend ledger and budgets live in Postgres | ADR-051, ADR-062 |
| Dagster, Kafka runtime, Iceberg | Dropped or deferred; D28 outbox contract keeps the Kafka lane open | ADR-046, ADR-047 |
| Secrets Manager, RDS Proxy | Cost on the free plan (NAT: none in demo, see 11.5) | ADR-040 |
| EKS | One person on call; more operating work and cost for this load | ADR-068 |
| ECS Service Connect, Cloud Map for Kong | Default 15 s request timeout and no `run-task`; the app would have to retry itself | ADR-071 |
| MSW | A stream with delays must also work in Playwright, so the Node mock server is needed anyway ([17.14](17-frontend.md#1714-tests-and-coverage)) | ADR-078 |
| `eslint-plugin-jsx-a11y` | No support for ESLint 10 ([17.8](17-frontend.md#178-design-system-and-accessibility)) | ADR-078 |
| TypeScript 7 | `openapi-typescript` and `typescript-eslint` do not accept it | ADR-078 |
| zustand (global store) | The query cache and one reducer are enough ([17.15](17-frontend.md#1715-left-out-and-why)) | ADR-078 |

Unverified items and spikes: see [10](10-open-questions.md) and [architecture part 6](../architecture.md#6-risks-and-unconfirmed-spikes).
