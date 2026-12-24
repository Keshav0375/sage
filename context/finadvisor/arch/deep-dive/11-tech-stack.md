> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
# finadvisor: tech stack (v3, AWS)

Binding. Source: [decision-v3](../../library/research/r5/decision-v3.md) (D1-D28, ADR-040 to ADR-053) and the AWS docs research [r5b synthesis](../../library/research/r5b/synthesis.md). The v2 GCP stack (Cloud Run, Cloud SQL, BigQuery, Identity Platform, GCS, Cloud Armor, Model Armor, Secret Manager, Confluent, Memorystore, Dagster) is history; it is superseded by ADR-040 to ADR-053 and lives in git.

Conventions. "Pin at implementation" = decision-v3 gives no version; the implementing ticket pins it in the lockfile or image digest and updates this table. No version here is guessed: versions in the column come from decision-v3, the v2 table (carried where the library is unchanged) or r5b. Everything installs from lockfiles; images are referenced by digest. Region us-east-1, AWS free plan, nothing paid beyond it and Langfuse Hobby (R5).

## 11.1 Runtime and application

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| Language (backend) | Python | 3.12 (as built); image by digest | ADR-040 | https://docs.python.org/3.12/ |
| Backend framework | FastAPI | 0.162 | ADR-040 | https://fastapi.tiangolo.com/ |
| SSE | `fastapi.sse` `EventSourceResponse`; 8 event types, `: ping` 15 s | with FastAPI 0.162 (alt: sse-starlette 3.6) | ADR-044 | https://fastapi.tiangolo.com/ |
| ASGI server | uvicorn, one process per container | pin at implementation | ADR-040 | https://www.uvicorn.org/ |
| Settings / schemas | pydantic, pydantic-settings | pin at implementation | ADR-040 | https://docs.pydantic.dev/latest/ |
| ORM / DB access | SQLAlchemy (asyncio), pool 5 | 2.1 | ADR-049 | https://docs.sqlalchemy.org/ |
| DB driver | asyncpg | 0.32 | ADR-049 | https://magicstack.github.io/asyncpg/current/ |
| Migrations | Alembic, run as `ecs run-task` of the api image (`migrate`) | 1.20 | ADR-040 | https://alembic.sqlalchemy.org/ |
| Logging | structured JSON logs with trace id, redacted | structlog (as built); pin at implementation | ADR-051 | https://www.structlog.org/ |
| HTTP client | httpx (Voyage is called over REST, not the `voyageai` package) | 0.28.1 | ADR-046 | https://www.python-httpx.org/ |
| AWS SDK | boto3 (S3 embedding cache) | 1.45.8 | ADR-046 | https://boto3.amazonaws.com/v1/documentation/api/latest/index.html |
| AWS mocks (test only) | moto with the `s3` extra | 5.2.7 | ADR-052 | https://docs.getmoto.org/ |
| Signature checks | cryptography (Ed25519 for the cell directory); imported directly, but only a transitive dependency (not declared in `pyproject.toml`) | 51.0.1 (lockfile) | ADR-049 | https://cryptography.io/ |
| Frontend | Vite + React 19 + TypeScript SPA on S3 behind CloudFront (OAC) | React 19 (19.3.1 seen in v2 evidence); Vite, TypeScript pin at implementation | ADR-041 | https://vite.dev/ , https://react.dev/ |
| Frontend tests | vitest, Playwright, eslint, tsc | pin at implementation | ADR-052 | https://vitest.dev/ , https://playwright.dev/ |

## 11.2 Data

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| Database | Amazon RDS for PostgreSQL `db.t4g.micro`, single-AZ, private subnets, 20 GB gp3, `backup_retention_period=0`, no log exports, no enhanced monitoring, no RDS Proxy | PG17 | ADR-040 (D19) | https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_PostgreSQL.html |
| Vector search | pgvector, HNSW m=16, ef_construction=64, ef_search=40; dim 1024 | 0.8.1 | ADR-040, ADR-046 (D12) | https://github.com/pgvector/pgvector |
| Full-text search | tsvector + GIN, RRF k=60 with HNSW | PG17 built-in | ADR-044 | https://www.postgresql.org/docs/17/textsearch.html |
| Tenancy | RLS ENABLE + FORCE on every table; roles `fa_owner`, `fa_app`, `fa_worker`, `fa_eval`; no partitions (deferred) | PG17 | ADR-049 | https://www.postgresql.org/docs/17/ddl-rowsecurity.html |
| Versioning | bitemporal `valid_range` + `system_range` (D13 `recorded_at`), `as_of` hard filter; `embedding_generations` + active pointer | PG17 range types | ADR-049 | [05](05-data-model-and-storage.md) |
| Answer cache | Postgres table, exact sha256 key, TTL 24 h; no Valkey / ElastiCache | n/a | ADR-048 | [05-1](05-1-rls-indexes-versioning-and-deletion.md) |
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
| LLM (answer) | Anthropic Messages API, native Citations (`search_result` blocks), streaming | `claude-sonnet-5-5` | ADR-043 (D2, D3) | https://platform.claude.com/docs/en/build-with-claude/citations |
| LLM (degrade tier, aux calls, contextual retrieval at ingest) | Anthropic | `claude-haiku-5-5` | ADR-043 | https://platform.claude.com/docs/en/about-claude/models |
| LLM (offline: golden-set generation, judge) | Anthropic Opus on Message Batches (50% off; ASSUMPTION: Batch support for Opus 5.5, carried from proposal B) | Opus 5.5, model id from config | ADR-043, ADR-050 | https://platform.claude.com/docs/en/build-with-claude/batch-processing |
| Last tier | retrieval-only passages, $0 | n/a | ADR-043 | [12](12-ai-system.md) |
| LLM client | in-process `llm_gateway`: one `LLMGateway.stream(GatewayRequest)`; Anthropic adapter live; Bedrock adapter stub, flag off; two `cache_control` breakpoints; budget guard, concurrency slot, breaker | Anthropic Python SDK, pin at implementation | ADR-043 (D4) | https://docs.anthropic.com/en/api/client-sdks |
| Embeddings | Voyage `voyage-4` family, dim 1024, `input_type` query/document; embedding cache sha256(chunk)+model | `voyage-4` (S-V1 confirms latency and free tier) | ADR-046 (D12) | https://docs.voyageai.com/docs/embeddings |
| Reranker | Voyage `rerank-3-lite` default, top 6 | `rerank-3-lite` | ADR-050 (A2 arm) | https://docs.voyageai.com/docs/reranker |
| PII | Microsoft Presidio in-process, spaCy `en_core_web_sm` (English only; DE/FR recall measured before any claim) | presidio-analyzer 2.2.366 (PyPI 2026-10-27, carried from v2, not rechecked) | ADR-045 | https://microsoft.github.io/presidio/ |
| Guards | injection heuristics, spotlighted results, ingest scan + quarantine, output verifiers (citation, numeric), PII-out scan; no Model Armor, no Cloud DLP, no hot-path ApplyGuardrail | in-app code | ADR-045 | [12.7](12-ai-system.md#127-guardrails-d6-adr-045) |
| Evaluation | Ragas (collections API), promptfoo (red team), own harness targets `local` and `env`; four-arm ladder A0-A3; replay-mode PR smoke (40 fixtures, 0 live calls) | pin at implementation | ADR-050 | https://docs.ragas.io/ , https://www.promptfoo.dev/ |

## 11.4 Edge, identity, secrets

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| CDN / TLS | Amazon CloudFront (HTTPS on `*.cloudfront.net`, OAC to the SPA bucket); fallback ALB HTTPS with imported self-signed cert if blocked (S-A1) | managed | ADR-041 (D22) | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/ |
| WAF | AWS WAF on CloudFront, 1 ACL, 2 rules, flag default on | managed | ADR-041 | https://docs.aws.amazon.com/waf/ |
| Load balancer | ALB, HTTP from CloudFront prefix list + secret header, idle timeout 300 s | managed | ADR-041 | https://docs.aws.amazon.com/elasticloadbalancing/latest/application/ |
| API gateway | Kong Gateway OSS, DB-less, inbound edge only: strip identity headers, rate limit, size limit, correlation id, no-buffer SSE; no ai-* or Enterprise plugins; does not verify JWTs; not on LLM egress | `kong:3.9.5` (bump from 3.9.4 in E7-T15; S-K1 confirms SSE no-buffer and OSS plugins) | ADR-041 (R4) | https://developer.konghq.com/gateway/ |
| Identity | Amazon Cognito one user pool, admin-created users, immutable `custom:tenant_id` + `custom:role`, managed login, Authorization-code + PKCE | managed | ADR-042 (D21) | https://docs.aws.amazon.com/cognito/latest/developerguide/ |
| JWT verify | in api: iss, aud, token_use, exp against cached JWKS | PyJWT with the `crypto` extra, 2.15.1 | ADR-042 | https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-verifying-a-jwt.html |
| Secrets | SSM Parameter Store SecureString, injected by ECS `secrets`, written at env-up, destroyed with env; no Secrets Manager | managed | ADR-040 (D23) | https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html |

## 11.5 Compute, network, IaC, delivery

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| Compute | ECS on Fargate, ARM64: ONE service `app`, one task 1 vCPU / 2 GB, containers `kong`, `api`, `worker` on localhost; ingest, migrate, eval-probe, drills = `ecs run-task` of the api image | Fargate platform latest; images by digest | ADR-040 (D18) | https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ |
| Registry | Amazon ECR (arm64 images), in the bootstrap stack | managed | ADR-052 | https://docs.aws.amazon.com/AmazonECR/latest/userguide/ |
| Network | VPC: 2 public + 2 private (RDS only) subnets, no NAT, S3 gateway endpoint, task SG inbound from ALB only, egress 443 plus 5432 to the RDS SG, RDS SG from task SG only | managed | ADR-040 (D20) | https://docs.aws.amazon.com/vpc/latest/userguide/ |
| IaC | Terraform with S3 native lockfile (`use_lockfile`); bootstrap stack persists, env stack created and destroyed | Terraform >= 1.11 (S3 locking GA 2025-02-27); AWS provider pin at implementation | ADR-052 (D25) | https://developer.hashicorp.com/terraform/language/backend/s3 |
| IaC checks | terraform fmt/validate, tflint, checkov | pin at implementation | ADR-052 (D17) | https://www.checkov.io/ |
| CI / CD | GitHub Actions, GitHub-hosted runners, OIDC to AWS roles; manual-dispatch order bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep | pin actions by SHA | ADR-052 (D25) | https://docs.github.com/actions |
| TTL reaper | GitHub cron (layer 1) + bootstrap Lambda with EventBridge at TTL+2h (layer 2, conditional on the free-plan spike) | managed | ADR-052 | https://docs.aws.amazon.com/lambda/ |
| Post-destroy sweep | Resource Groups Tagging API, Resource Explorer, direct API checks, aws-nuke dry-run, next-day Cost Explorer | aws-nuke pin at implementation | ADR-052 | https://github.com/ekristen/aws-nuke |

## 11.6 Observability and spend

| Layer | Technology | Version / tag | Why (ADR) | Official docs |
|---|---|---|---|---|
| LLM observability | Langfuse Cloud Hobby; Python SDK 5.x behind a wrapper (E0-T8); client-side unit counter; prompts Git-canonical, mirrored best-effort | langfuse 5.x (5.1.0 seen in v2 evidence); pin at implementation | ADR-051 (D24) | https://langfuse.com/docs |
| Traces | OpenTelemetry SDK, OTLP with SigV4 to X-Ray; fallback ADOT sidecar, then logs-only (S-O1) | pin at implementation | ADR-051 | https://opentelemetry.io/docs/ , https://docs.aws.amazon.com/xray/ |
| Metrics / logs | CloudWatch EMF (<= 10 metrics), JSON logs with trace id, 4 alarms | managed | ADR-051 | https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/ |
| Spend | 2 AWS Budgets (free); spend ledger = Postgres table, exported to the bootstrap bucket at env-down; hard stop of live LLM calls at $25/month | managed | ADR-051 | https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html |

## 11.7 Rejected or retired (history, not current)

| Item | Why | ADR |
|---|---|---|
| Aurora Serverless v2 | Free plan allows express configuration only (IAM-only, 1 GB) | ADR-040 |
| Redshift Serverless | Unavailable on the free plan | ADR-046 |
| Bedrock live route, Bedrock ApplyGuardrail on the hot path | Likely blocked, paid plan, streaming unconfirmed; adapter stub only | ADR-043, ADR-045 |
| Kong ai-proxy / Enterprise plugins, Kong on LLM egress | ai-* plugins drop `cache_control` and citations (r5b-A4); R4 | ADR-041 |
| Cohere Rerank 4 Fast | New data processor (ADR-038); rerank-3-lite is the default | ADR-050 |
| Valkey / ElastiCache, DynamoDB | Answer cache and spend ledger live in Postgres | ADR-048, ADR-051 |
| Dagster, Kafka runtime, Iceberg | Dropped or deferred; D28 outbox contract keeps the Kafka lane open | ADR-046, ADR-047 |
| Secrets Manager, RDS Proxy, NAT gateway | Cost on the free plan | ADR-040 |

Unverified items and spikes: see [10](10-open-questions.md) and [architecture part 6](../architecture.md#6-risks-and-unconfirmed-spikes).
