# v2 ticket map (v2 to v3)

Date 2026-12-15. Maps every old v2 ticket to its v3 fate (plan.md P9, ADR-053). Nothing here is published to GitHub.

- Rows: 315 (15 in E0, 300 across v2-E1-E13 incl. the moved E7-T7, E7-T12, E3-T1)
- keep 18 | merge-into 191 | close 106
- Extra file: the 316th file is `_v2/E7-evaluation/tickets/_superseded/E7-T4-grow-the-golden-set-to-about-300-curated-cases.md` (key v2-E7-T4, status todo; a superseded duplicate-key ticket, not counted as a ticket; v2-E7-T4 has no live row). The epic.md files (14) and `_v2/README.md` are outside the ticket folders.
- Keep = same key carried into v3 (15 E0 tickets, E7-T7, E7-T12, E3-T1). Merge-into ids are v3 ticket keys from plan.md section 3.

| old key | old title | old status | decision | new id | reason |
|---|---|---|---|---|---|
| E0-T1 | Spike: confirm Langfuse Cloud accepts SDK 5.x with masking | done | keep | E0-T1 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T2 | Build the backend image from poetry.lock with dev and runtime stages | done | keep | E0-T2 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T3 | One typed config that fails boot on missing secrets | done | keep | E0-T3 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T4 | Add a retired-model check for configured model ids | done | keep | E0-T4 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T5 | Add /healthz and /readyz with database and model checks | done | keep | E0-T5 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T6 | Remove LiteLLM and Kong wiring; call Anthropic directly | done | keep | E0-T6 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T7 | Remove LiteLLM and Kong resources from Terraform | done | keep | E0-T7 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T8 | Replace Langfuse v2 tracing with an SDK 5.x wrapper | in_progress | keep | E0-T8 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T9 | Alembic baseline from schema.sql and the migrate entrypoint | done | keep | E0-T9 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T10 | Add vitest and a frontend dev image | done | keep | E0-T10 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T11 | Rewrite docker compose with healthchecks and env-driven host ports | done | keep | E0-T11 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T12 | Split unit and integration tests and add a dependency start script | done | keep | E0-T12 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T13 | Rewrite CI: lockfile installs, service containers, all checks | in_progress | keep | E0-T13 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T14 | Add trivy, gitleaks and pip-audit jobs that fail the PR | todo | keep | E0-T14 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| E0-T15 | Add test helpers: VCR replay, race harness, Kafka-off | done | keep | E0-T15 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| v2-E1-T1 | Spike: verify Identity Platform tenant claim and billing | todo | merge-into | E1-T12 | same-email/tenant claim spike now S-C2 on Cognito |
| v2-E1-T2 | Spike: LIST-partition pruning and planner cost at 52 partitions | todo | close | - | LIST partitions not planned in v3 (plan s8) |
| v2-E1-T3 | Bootstrap DB roles and the separate dagster database | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T4 | Migration: tenants and advisors tables | todo | merge-into | E1-T2 | tables folded into v3 migrations (no LIST partitions) |
| v2-E1-T5 | Migration: content tables with LIST-partitioned chunks | todo | merge-into | E1-T2 | tables folded into v3 migrations (no LIST partitions) |
| v2-E1-T6 | Migration: conversation, message and cache tables | todo | merge-into | E1-T2 | tables folded into v3 migrations (no LIST partitions) |
| v2-E1-T7 | Migration: ACL, eval, outbox, dedupe and tenant_usage tables | todo | merge-into | E1-T2 | tables folded into v3 migrations (no LIST partitions) |
| v2-E1-T8 | RLS v2 policies and grants for content tables | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T9 | RLS for tenants and advisors, and fa_tenant_lookup | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T10 | RLS and grants for activity, pipeline and usage tables | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T11 | Tenant onboarding and advisor seeding in the migrate job | todo | merge-into | E4-T10 | tenant seeding becomes the synthetic firms overlay |
| v2-E1-T12 | Maintenance job: messages partitions and expired-row purge | todo | close | - | LIST partitions not planned in v3 (plan s8) |
| v2-E1-T13 | auth module: tenant-aware ID token verification | todo | merge-into | E1-T4 | JWT verify and principal on Cognito |
| v2-E1-T14 | principal: entitlement cache and tenant-scoped transactions | todo | merge-into | E1-T4 | JWT verify and principal on Cognito |
| v2-E1-T15 | Wire identity into the API: 401 and cross-tenant isolation | todo | merge-into | E1-T4 | JWT verify and principal on Cognito |
| v2-E1-T16 | Tenant discovery endpoint GET /v1/tenants/{slug} | todo | close | - | tenant discovery endpoint dropped; single Cognito pool, no multi-login |
| v2-E1-T17 | CI schema assertions: SECURITY DEFINER, raw_content, tenant_id | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T18 | Startup and readiness role and RLS assertions | todo | merge-into | E8-T7 | startup/readiness role and RLS checks are /readyz v3 |
| v2-E1-T19 | L0 leak matrix part 1: cross-tenant reads, writes, FK probes | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T20 | L0 leak matrix part 2: partitions, pooling, pruning, CI gate | todo | merge-into | E1-T3 | roles, RLS and leak matrix in the four-roles ticket |
| v2-E1-T21 | IdP tenant provisioning script | todo | close | - | GCP-only, no AWS equivalent (Identity Platform provisioning) |
| v2-E1-T22 | Spike: same email in two Identity Platform tenants | todo | merge-into | E1-T12 | same-email/tenant claim spike now S-C2 on Cognito |
| v2-E1-T23 | Migration: pseudonym_map, pseudonym_id columns and RLS | todo | close | - | pseudonym_map dropped; no real client data in v3 (plan s8) |
| v2-E2-T1 | Spike: X-RL-Key keying and Valkey keys on Kong 3.9.4 | done | close | - | done in v2; spike result is history only (Kong 3.9.4 Valkey / Cloud Armor) |
| v2-E2-T2 | Spike: ai-proxy preserve egress to api.anthropic.com | done | close | - | done in v2; Kong ai-* plugins not planned in v3 (plan s8) |
| v2-E2-T3 | Stub chat-api service for gateway tests | done | close | - | done in v2; code kept |
| v2-E2-T4 | Terraform: gateway network (PGA, run.app private zone) | done | close | - | done in v2; GCP-only network terraform, superseded by ADR-040 |
| E7-T7 | Kong 3.9.5 image and DB-less kong.yml | in_progress | keep | E7-T8 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| v2-E2-T6 | Spike: private-DNS run.app egress without Cloud NAT | todo | close | - | GCP-only, no AWS equivalent (run.app DNS, serverless auth, Cloud Armor, Logging sink) |
| v2-E2-T7 | Spike: X-Serverless-Authorization passthrough | todo | close | - | GCP-only, no AWS equivalent (run.app DNS, serverless auth, Cloud Armor, Logging sink) |
| v2-E2-T8 | Terraform: external ALB, URL map, serverless NEG | todo | merge-into | E7-T10 | external ALB, now the ALBs in core |
| v2-E2-T9 | Spike: SSE pass-through ALB to Kong to chat-api | todo | merge-into | E2-T1 | SSE no-buffer spike is S-K1 |
| v2-E2-T10 | Spike: Cloud Armor cost from the billing catalog | done | close | - | done in v2; spike result is history only (Kong 3.9.4 Valkey / Cloud Armor) |
| v2-E2-T11 | Compose: Kong 3.9.4, Valkey and the stub | todo | merge-into | E7-T8 | Kong image and DB-less kong.yml (no Valkey, header strip, rate limit) |
| v2-E2-T12 | kong.yml routes (incl. /resolve), header stripping, CORS, size limit | todo | merge-into | E7-T8 | Kong image and DB-less kong.yml (no Valkey, header strip, rate limit) |
| v2-E2-T13 | pre-function: Google ID token and X-RL-Key | todo | close | - | GCP-only, no AWS equivalent (Google ID token, X-RL-Key) |
| v2-E2-T14 | Rate limits per IP and per session on Valkey | todo | merge-into | E7-T8 | Kong image and DB-less kong.yml (no Valkey, header strip, rate limit) |
| v2-E2-T15 | Observability plugins and file-log audit whitelist | todo | merge-into | E7-T8 | Kong image and DB-less kong.yml (no Valkey, header strip, rate limit) |
| v2-E2-T16 | CI: kong config parse, deck validation, forbidden-plugin guard | todo | merge-into | E7-T5 | kong config parse/validation in PR CI deltas |
| v2-E2-T17 | Gateway smoke tests (curl/deck) in compose and CI | todo | merge-into | E9-T2 | gateway smoke through ALB in skeleton smoke |
| v2-E2-T18 | Terraform: Cloud Armor policy on the ALB backend service | todo | close | - | GCP-only, no AWS equivalent (run.app DNS, serverless auth, Cloud Armor, Logging sink) |
| v2-E2-T19 | Cloud Logging sink to BigQuery gateway_audit | todo | close | - | GCP-only, no AWS equivalent (run.app DNS, serverless auth, Cloud Armor, Logging sink) |
| v2-E2-T20 | llm-egress route (conditional on the egress spike) | todo | close | - | Kong ai-* egress route not planned (plan s8) |
| v2-E2-T21 | Cloud acceptance: full gateway through the ALB | todo | merge-into | E9-T2 | gateway smoke through ALB in skeleton smoke |
| v2-E2-T22 | Spike: ALB host rules for per-cell hostnames | todo | close | - | per-cell hostnames: cells runtime not planned |
| v2-E3-T1 | Spike: Voyage rerank latency, TPM and tier | todo | merge-into | E1-T1 | Voyage spike (rerank folded in) |
| v2-E3-T2 | Spike: pgvector iterative scan with RLS and partitions | todo | merge-into | E1-T6 | hybrid retrieval SQL, as_of filter and Retriever schema |
| v2-E3-T3 | Voyage embeddings: voyage-4 with query/document input_type | todo | merge-into | E1-T5 | Voyage embed client |
| v2-E3-T4 | Migration: halfvec, FTS and HNSW indexes on chunks | todo | merge-into | E1-T2 | halfvec/FTS/HNSW in v3 migrations |
| v2-E3-T5 | RetrievalService.search: hybrid dense + FTS with RRF and as_of | todo | merge-into | E1-T6 | hybrid retrieval SQL, as_of filter and Retriever schema |
| v2-E3-T6 | Rerank with timeout and RRF fallback | todo | merge-into | E1-T7 | rerank with RRF fallback |
| v2-E3-T7 | CRAG-style confidence gate | todo | merge-into | E1-T8 | confidence gate |
| v2-E3-T8 | Parent expansion, fetch_chunks and server-side staleness | todo | merge-into | E1-T6 | hybrid retrieval SQL, as_of filter and Retriever schema |
| v2-E3-T9 | retrieve pipeline (as_of), search_firm_kb tool and metrics | todo | merge-into | E2-T10 | retrieve step of the fixed answer workflow |
| v2-E3-T10 | Reimplement lookup_product_factsheet on RetrievalService | todo | close | - | agent tools (factsheet, suitability lookup) not planned; agentic arm is later lane |
| v2-E3-T11 | Reimplement lookup_suitability_rule on RetrievalService | todo | close | - | agent tools (factsheet, suitability lookup) not planned; agentic arm is later lane |
| v2-E3-T12 | Enforce RetrievalService as sole content-table accessor | todo | merge-into | E1-T6 | hybrid retrieval SQL, as_of filter and Retriever schema |
| v2-E3-T13 | Answer cache: table, versioned key and store | todo | merge-into | E1-T9 | Postgres answer cache |
| v2-E3-T14 | Answer cache lookup: verifier re-run and eligibility | todo | merge-into | E1-T9 | Postgres answer cache |
| v2-E3-T15 | Answer cache purge by document and by expiry | todo | merge-into | E1-T9 | Postgres answer cache |
| v2-E3-T16 | Retrieval benchmark and rerank ablation on 10k chunks | todo | merge-into | E5-T10 | rerank ablation is the A0-A3 ladder |
| v2-E3-T17 | CI check: SQL on chunks and document_versions has as_of predicate | todo | merge-into | E1-T6 | hybrid retrieval SQL, as_of filter and Retriever schema |
| v2-E3-T18 | As-of boundary-day test (#9) for retrieve | todo | merge-into | E1-T6 | hybrid retrieval SQL, as_of filter and Retriever schema |
| v2-E4-T1 | Spike: Model Armor latency from Cloud Run region, fallback rates | todo | close | - | Model Armor not planned (plan s8) |
| v2-E4-T2 | Spike: Presidio latency and recall on synthetic corpus | todo | merge-into | E6-T2 | Presidio input guard |
| v2-E4-T3 | Spike: Sonnet 5.5 prompt-cache hit behaviour with versioned tools | todo | merge-into | E2-T5 | llm_gateway streaming adapter and cache_control |
| v2-E4-T4 | v2-E4 settings keys and the stable error-code mapping | todo | merge-into | E2-T10 | answer workflow and SSE mapper |
| v2-E4-T5 | LLMClient: streaming, timeouts, jittered retries, config-only models | todo | merge-into | E2-T5 | llm_gateway streaming adapter and cache_control |
| v2-E4-T6 | LLMClient: breaker, fallback gating, model-retirement guard | todo | merge-into | E2-T11 | breaker, tier degrade, concurrency and rate limits |
| v2-E4-T7 | LLMClient: prompt caching, versioned tools, model retirement check | todo | merge-into | E2-T5 | llm_gateway streaming adapter and cache_control |
| v2-E4-T8 | Guard-in: input cap and Presidio pseudonymization | todo | merge-into | E6-T2 | Presidio input guard |
| v2-E4-T9 | Model Armor client behind a flag with in-process fallback | todo | close | - | Model Armor not planned (plan s8) |
| v2-E4-T10 | Tool dispatcher: JSON tool_result, validation, max iterations | todo | close | - | agent tool loop/tools not planned; fixed answer workflow in v3 |
| v2-E4-T11 | CitationVerifier with original-text compare and as-of check | todo | merge-into | E6-T1 | citation verifier |
| v2-E4-T12 | Sentence-buffered output PII redaction | todo | merge-into | E6-T4 | sentence-buffered PII-out scan |
| v2-E4-T13 | turn_events store and SSE v2 event encoding | todo | merge-into | E2-T10 | answer workflow and SSE mapper |
| v2-E4-T14 | POST /v1/chat with Idempotency-Key and replay | todo | merge-into | E2-T10 | answer workflow and SSE mapper |
| v2-E4-T15 | GET /v1/chat/{turn_id}/events resume and TURN_INTERRUPTED | todo | close | - | not in v3 scope (resume events, condensation, admin/ACL APIs, entitlement re-read) |
| v2-E4-T16 | Conversations and messages persistence with history window | todo | merge-into | E1-T2 | messages table in v3 migrations |
| v2-E4-T17 | Follow-up condensation with Haiku | todo | close | - | not in v3 scope (resume events, condensation, admin/ACL APIs, entitlement re-read) |
| v2-E4-T18 | Orchestrator pre-LLM stages: as_of, cache, screen+embed, gate | todo | merge-into | E2-T10 | answer workflow and SSE mapper |
| v2-E4-T19 | Orchestrator LLM loop: streaming, tools, release checks, nonce | todo | merge-into | E2-T10 | answer workflow and SSE mapper |
| v2-E4-T20 | escalate_to_compliance persistence and GET /v1/escalations | todo | merge-into | E6-T7 | refusal, role policy and licence footers |
| v2-E4-T21 | Outbox writer and turn-persist transaction (no text events) | todo | merge-into | E4-T7 | outbox relay |
| v2-E4-T22 | Per-tenant token budget and concurrency limits | todo | merge-into | E2-T11 | breaker, tier degrade, concurrency and rate limits |
| v2-E4-T23 | Admin: PATCH /v1/admin/advisors/{id} | todo | close | - | not in v3 scope (resume events, condensation, admin/ACL APIs, entitlement re-read) |
| v2-E4-T24 | Admin: ACL change requests with status endpoint | todo | close | - | not in v3 scope (resume events, condensation, admin/ACL APIs, entitlement re-read) |
| v2-E4-T25 | Leak tests: PII never reaches Voyage, Anthropic, logs, Langfuse | todo | merge-into | E6-T6 | PII leak eval sets |
| v2-E4-T26 | Integration tests: resume, idempotency, fallback, guard flag | todo | merge-into | E2-T11 | breaker, tier degrade, concurrency and rate limits |
| v2-E4-T27 | TTFT benchmark to first complete sentence, 10k-chunk corpus | todo | merge-into | E7-T18 | latency in release gate / eval-run |
| v2-E4-T28 | Numeric grounding gate per sentence, locale-aware | todo | merge-into | E6-T3 | numeric gate |
| v2-E4-T29 | Compliance checks: licence footer, jurisdiction label, staleness | todo | merge-into | E6-T7 | refusal, role policy and licence footers |
| v2-E4-T30 | Role policy table policy.py with default deny and CI matrix | todo | merge-into | E6-T7 | refusal, role policy and licence footers |
| v2-E4-T31 | Entitlement re-read before each step and before done | todo | close | - | not in v3 scope (resume events, condensation, admin/ACL APIs, entitlement re-read) |
| v2-E4-T32 | llm_egress_ack enforcement on the LLM prompt path | todo | merge-into | E1-T2 | llm_egress_ack column on tenants |
| v2-E4-T33 | Deterministic calc tool with grounded inputs | todo | close | - | agent tool loop/tools not planned; fixed answer workflow in v3 |
| v2-E4-T34 | Structured fund-facts lookup tool over fund_rr_facts and KID fee rows | todo | close | - | agent tool loop/tools not planned; fixed answer workflow in v3 |
| v2-E5-T1 | Spike: confirm Confluent Basic idle cost | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T2 | Spike: partition counts and retention per topic | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T3 | Local compose: Kafka KRaft and Schema Registry | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T4 | Envelope and event payload models with JSON Schema | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T5 | Register schemas in Schema Registry and gate breaking changes | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T6 | Idempotent producer with traceparent and PUBLIC/FCA guard | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T7 | Consumer framework: dedupe, tenant transaction, envelope check | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T8 | Consumer retries and redacted DLQ publishing | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T9 | Worker entrypoint with WORKER_ROLES dispatch | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T10 | outbox-relay worker role | todo | merge-into | E4-T7 | outbox relay worker (SKIP LOCKED) |
| v2-E5-T11 | acl-applier worker role (polls acl_change_requests) | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T12 | Integration tests: chat and ACL survive a Kafka outage | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T13 | Terraform: Confluent cluster, accounts, keys, ACLs, topics | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T14 | bq-sink worker role | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E5-T15 | Uncached sink-guard helper for the erasure ledger | todo | close | - | Kafka runtime not planned (plan s8, ADR-053) |
| v2-E6-T1 | Spike: Docling on EDGAR 497K HTML and inline XBRL | todo | merge-into | E4-T6 | 497K HTML parse folded into S1 connector |
| v2-E6-T2 | Scaffold the ETL package and daemon-less Dagster | todo | close | - | Dagster not planned (plan s8) |
| v2-E6-T3 | Synthetic per-tenant corpus generator | todo | merge-into | E4-T10 | synthetic firms overlay |
| v2-E6-T4 | Bronze asset: GCS by sha256, register documents, publish | todo | merge-into | E4-T3 | bronze/silver layers and connector base |
| v2-E6-T5 | Silver transform: Docling parse, Presidio scrub, chunking | todo | merge-into | E4-T3 | bronze/silver layers and connector base |
| v2-E6-T6 | Pandera validation, ingest_rejects and versioned silver Parquet | todo | merge-into | E4-T8 | Pandera silver validation |
| v2-E6-T7 | silver worker role: consume bronze, emit silver, guard writes | todo | merge-into | E4-T3 | bronze/silver layers and connector base |
| v2-E6-T8 | contextualizer: Haiku headers (default off), guarded sink | todo | close | - | contextualizer, suitability extraction, voyage-context-4 not in v3 |
| v2-E6-T9 | Suitability-rule extraction, validation and lookup | todo | close | - | contextualizer, suitability extraction, voyage-context-4 not in v3 |
| v2-E6-T10 | indexer: atomic per-document publish and lock order | todo | merge-into | E4-T2 | ingest run-task, atomic publish and replay |
| v2-E6-T11 | Replay, parser-bump and ACL-change tests with zero embed calls | todo | merge-into | E4-T2 | ingest run-task, atomic publish and replay |
| v2-E6-T12 | Dagster partitions and the etl job entrypoint | todo | close | - | Dagster not planned (plan s8) |
| v2-E6-T13 | etl-public: in-process EDGAR 497K pipeline as fa_etl_public | todo | merge-into | E4-T6 | S1 SEC 497K connector |
| v2-E6-T14 | Raw-text scan test across documents, chunks, events, BigQuery | todo | merge-into | E6-T5 | ingest scan into quarantine |
| v2-E6-T15 | dbt project and Postgres gold models as fa_dbt | todo | merge-into | E4-T9 | dbt-athena gold (Postgres/BigQuery marts replaced) |
| v2-E6-T16 | CI assertions: tenant tables RLS and no dbt full rebuild | todo | merge-into | E7-T5 | CI checks in PR CI v3 deltas |
| v2-E6-T17 | BigQuery dataset: partitioned tables, views, 48 h time travel | todo | merge-into | E4-T9 | dbt-athena gold (Postgres/BigQuery marts replaced) |
| v2-E6-T18 | dbt-bigquery marts and the ingest_events feed | todo | merge-into | E4-T9 | dbt-athena gold (Postgres/BigQuery marts replaced) |
| v2-E6-T19 | BigQuery isolation, byte-cap and time-travel acceptance test | todo | close | - | GCP-only, no AWS equivalent (BigQuery isolation) |
| v2-E6-T20 | Ingest scan stage and quarantine in the silver worker | todo | merge-into | E6-T5 | ingest scan into quarantine |
| v2-E6-T21 | indexer embed stage: chunk identity and vector reuse | todo | merge-into | E1-T5 | sha256 embedding cache = vector reuse |
| v2-E6-T22 | voyage-context-4 contextualized chunk embeddings as an eval-only generation | todo | close | - | contextualizer, suitability extraction, voyage-context-4 not in v3 |
| v2-E7-T1 | Spike: calibrate the Haiku judge against ~30 human labels | todo | merge-into | E5-T9 | judge calibration |
| v2-E7-T2 | Define the golden-set schema and loader with clusters and splits | todo | merge-into | E5-T3 | golden schema, validator, golden-gen |
| v2-E7-T3 | Add adversarial, refusal and leak-probe cases to the golden set | todo | merge-into | E5-T3 | golden schema, validator, golden-gen |
| v2-E7-T5 | Build the eval job entrypoint, Langfuse datasets and run record | todo | merge-into | E5-T1 | replay harness and PR smoke |
| v2-E7-T6 | Implement L1 retrieval metrics: recall@k, MRR and nDCG | todo | merge-into | E5-T10 | ladder run A0-A3 |
| v2-E7-T7 | Spike: run the four confirmatory ablation arms with Holm | todo | merge-into | E5-T10 | ladder run A0-A3 |
| v2-E7-T8 | Implement L2 Ragas runner with CI lower bounds | todo | merge-into | E5-T10 | ladder run A0-A3 |
| v2-E7-T9 | Implement L3 refusal, tier, jurisdiction and cross-tenant runner | todo | merge-into | E7-T18 | release gate and eval-run workflow |
| v2-E7-T10 | Add the gate evaluator with thresholds and recall baseline | todo | merge-into | E7-T18 | release gate and eval-run workflow |
| v2-E7-T11 | Wire the path-filtered PR eval job in CI | todo | merge-into | E5-T1 | replay harness and PR smoke |
| v2-E7-T12 | Prove the gate with four deliberate-regression test PRs | todo | merge-into | E7-T18 | release gate and eval-run workflow |
| v2-E7-T13 | Add the weekly full eval run with CI lower bounds | todo | merge-into | E7-T18 | release gate and eval-run workflow |
| v2-E7-T14 | Full eval on the fallback model gates LLM_FALLBACK_ENABLED | todo | merge-into | E7-T18 | release gate and eval-run workflow |
| v2-E7-T15 | Add the promptfoo red-team job | todo | merge-into | E6-T6 | injection ASR and PII eval sets |
| v2-E7-T16 | Emit eval.sample.v1 outbox rows and thumbs feedback events | todo | merge-into | E5-T12 | online sampling and judge |
| v2-E7-T17 | Implement the eval-judge worker role | todo | merge-into | E5-T12 | online sampling and judge |
| v2-E7-T18 | Verify eval-judge end to end with RLS on eval_scores | todo | merge-into | E5-T12 | online sampling and judge |
| v2-E7-T19 | Keshav labels the 30-item pilot with the labelling CLI | todo | merge-into | E5-T7 | human judge labels |
| v2-E7-T20 | Keshav labels items 31 to 60 to complete tranche 1 | todo | merge-into | E5-T7 | human judge labels |
| v2-E7-T21 | Keshav labels tranche 2 (140 items) and the intra-rater check | todo | merge-into | E5-T7 | human judge labels |
| v2-E7-T22 | Add the golden_stats cluster-rule and split check | todo | merge-into | E5-T3 | golden schema, validator, golden-gen |
| v2-E7-T23 | Cluster-level statistics: permutation, exact McNemar and Holm | todo | merge-into | E5-T8 | stats module (paired, cluster, Holm) |
| v2-E7-T24 | Freeze the pre-registration of the four confirmatory arms | todo | merge-into | E7-T18 | release gate and eval-run workflow |
| v2-E7-T25 | PII guardrail eval: openpii-1.5m and Gretel finance sets | todo | merge-into | E6-T6 | injection ASR and PII eval sets |
| v2-E7-T26 | Injection guardrail eval: gandalf, deepset smoke and LLMail-Inject | todo | merge-into | E6-T6 | injection ASR and PII eval sets |
| v2-E7-T27 | Compute and record the detectable effect from the pilot | todo | merge-into | E5-T8 | stats module (paired, cluster, Holm) |
| E3-T1 | Replace Next.js 14 with a Vite React 19 TS scaffold | done | keep | E3-T1 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| v2-E8-T2 | Add tenant discovery at /t/<slug> | todo | close | - | tenant discovery / firm switcher: multi-login not planned |
| v2-E8-T3 | Add Identity Platform tenant sign-in with in-memory token | todo | merge-into | E3-T5 | Cognito PKCE login |
| v2-E8-T4 | Map API error codes to UI states with 401 and 429 handling | todo | merge-into | E3-T9 | degraded/refusal UI and footers |
| v2-E8-T5 | Build fetch-based SSE client with resume and idempotency | todo | merge-into | E3-T7 | SSE client |
| v2-E8-T6 | Render the streamed turn with meta notice and refusal | todo | merge-into | E3-T8 | cited answer UI |
| v2-E8-T7 | Render sanitized markdown, citations with excerpts and stale badges | todo | merge-into | E3-T8 | cited answer UI |
| v2-E8-T8 | Add conversation history list, load and delete | todo | close | - | history, feedback, as-of chip, quarantine UI not in v3 (plan s8) |
| v2-E8-T9 | Add thumbs feedback on assistant messages | todo | close | - | history, feedback, as-of chip, quarantine UI not in v3 (plan s8) |
| v2-E8-T10 | Set up Playwright and an auditable test harness for the SPA | todo | merge-into | E3-T13 | Playwright specs |
| v2-E8-T11 | Add Playwright specs for sign-in, streamed cited answer and feedback | todo | merge-into | E3-T13 | Playwright specs |
| v2-E8-T12 | Add Playwright specs for resume, 429, 401 and XSS safety | todo | merge-into | E3-T13 | Playwright specs |
| v2-E8-T13 | Add the as-of chip and the echoed parsed date | todo | close | - | history, feedback, as-of chip, quarantine UI not in v3 (plan s8) |
| v2-E8-T14 | Add the firm switcher with one session per firm | todo | close | - | tenant discovery / firm switcher: multi-login not planned |
| v2-E8-T15 | Render licence footers and label private_demo sources | todo | merge-into | E3-T9 | degraded/refusal UI and footers |
| v2-E8-T16 | Add Playwright specs for firm switching, 421, as-of and footers | todo | close | - | tenant discovery / firm switcher: multi-login not planned |
| v2-E8-T17 | Add the quarantine summary view for the compliance role | todo | close | - | history, feedback, as-of chip, quarantine UI not in v3 (plan s8) |
| E7-T12 | Structured JSON logging with redaction processor | blocked | keep | E7-T17 | carried into v3 plan section 3 (E0/E7/E8/E3) |
| v2-E9-T2 | OpenTelemetry bootstrap for chat-api and workers | todo | merge-into | E8-T2 | OTel tracing to X-Ray |
| v2-E9-T3 | Instrument the chat turn with the named spans | todo | merge-into | E8-T2 | OTel tracing to X-Ray |
| v2-E9-T4 | Link consumer spans to producer spans over Kafka headers | todo | close | - | Kafka header trace links; Kafka not planned |
| v2-E9-T5 | Shared metrics module and 9.2 metric registry | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T6 | Emit chat latency, cache, budget, DB pool and LLM cost metrics | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T7 | Emit event-pipeline and partition health metrics | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T8 | Complete /readyz with the 9.4 checks | todo | merge-into | E8-T7 | /readyz v3 |
| v2-E9-T9 | Leak test for logs, spans and metrics | todo | merge-into | E7-T17 | log redaction (leak test belongs with logging) |
| v2-E9-T10 | End-to-end trace test across Kong, API, DB and LLM | todo | merge-into | E8-T2 | OTel tracing to X-Ray |
| v2-E9-T11 | Terraform: log-based metrics and notification channel | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T12 | Terraform: four Cloud Monitoring dashboards | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T13 | Terraform: availability and latency SLOs with burn-rate alerts | todo | merge-into | E8-T4 | alarms, SLOs and drill |
| v2-E9-T14 | Terraform: chat and retrieval alert policies | todo | merge-into | E8-T4 | alarms, SLOs and drill |
| v2-E9-T15 | Terraform: event pipeline and partition alert policies | todo | close | - | alerts for Kafka/reconciliation/canary/connector features not planned in v3 |
| v2-E9-T16 | Terraform: monthly budget alerts on GCP billing and LLM cost | todo | merge-into | E7-T3 | 2 AWS Budgets in bootstrap |
| v2-E9-T17 | Alert drill runbook and script | todo | merge-into | E8-T4 | alarms, SLOs and drill |
| v2-E9-T18 | Terraform: data-lifecycle dashboard for erasure, receipts and canary | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T19 | Terraform: reconciliation alert policies | todo | close | - | alerts for Kafka/reconciliation/canary/connector features not planned in v3 |
| v2-E9-T20 | Terraform: erasure, canary and v2-E12 job alert policies | todo | close | - | alerts for Kafka/reconciliation/canary/connector features not planned in v3 |
| v2-E9-T21 | Terraform: connector frozen, quarantine and silent-edit alerts | todo | close | - | alerts for Kafka/reconciliation/canary/connector features not planned in v3 |
| v2-E9-T22 | Emit guardrail hit, skip, latency and numeric-gate metrics | todo | merge-into | E8-T3 | EMF metrics and dashboard |
| v2-E9-T23 | Extend the alert drill to the round-4 alerts | todo | merge-into | E8-T4 | alarms, SLOs and drill |
| v2-E10-T1 | Spike: measure Cloud SQL start time and stopped billing | todo | close | - | GCP-only, no AWS equivalent (Cloud SQL, worker pool, ALB/Armor, org policy, IdP) |
| v2-E10-T2 | Spike: worker pool scale to 0 and Terraform support | todo | close | - | GCP-only, no AWS equivalent (Cloud SQL, worker pool, ALB/Armor, org policy, IdP) |
| v2-E10-T3 | Spike: confirm ALB, Cloud Armor and Confluent idle cost | todo | close | - | GCP-only, no AWS equivalent (Cloud SQL, worker pool, ALB/Armor, org policy, IdP) |
| v2-E10-T4 | Terraform v2 root: state, profiles, registry, service SAs | todo | merge-into | E7-T3 | bootstrap: state, OIDC roles |
| v2-E10-T5 | Add org policy check for requireInvokerIam on fa-gateway | todo | close | - | GCP-only, no AWS equivalent (Cloud SQL, worker pool, ALB/Armor, org policy, IdP) |
| v2-E10-T6 | Terraform Cloud SQL (PG16, PSC, no public IP, profile HA flag) | todo | merge-into | E7-T6 | core stack (RDS PG17) |
| v2-E10-T7 | Create DB roles, passwords and the dagster database in Cloud SQL | todo | merge-into | E1-T3 | four DB roles |
| v2-E10-T8 | Terraform chat-api Cloud Run service on the VPC | todo | merge-into | E7-T11 | ECS app stack |
| v2-E10-T9 | Terraform fa-worker Cloud Run worker pool | todo | merge-into | E7-T11 | ECS app stack |
| v2-E10-T10 | Terraform Cloud Run jobs with per-job SAs and DB roles | todo | merge-into | E7-T11 | ECS app stack |
| v2-E10-T11 | Terraform SPA bucket and ALB backend bucket wiring | todo | merge-into | E7-T12 | edge stack (SPA bucket) |
| v2-E10-T12 | Terraform Cloud Scheduler triggers and paused-state drift | todo | merge-into | E7-T19 | TTL reaper |
| v2-E10-T13 | Terraform Identity Platform tenant provisioning | todo | close | - | GCP-only, no AWS equivalent (Cloud SQL, worker pool, ALB/Armor, org policy, IdP) |
| v2-E10-T14 | WIF and Terraform plan/apply pipeline | todo | merge-into | E7-T3 | bootstrap: state, OIDC roles |
| v2-E10-T15 | Add deploy workflow: migrate, tagged revision, smoke test, shift | todo | merge-into | E7-T13 | env-up workflow |
| v2-E10-T16 | Implement demo-down script and make demo-down | todo | merge-into | E7-T16 | env-down and sweep |
| v2-E10-T17 | Implement demo-prewarm Cloud Run job | todo | merge-into | E7-T13 | env-up workflow |
| v2-E10-T18 | Implement demo-up script, Valkey lifecycle and make demo-up | todo | merge-into | E7-T13 | env-up workflow |
| v2-E10-T19 | Implement demo-ttl job to bring a forgotten demo down | todo | merge-into | E7-T19 | TTL reaper |
| v2-E10-T20 | Add security and connection budget invariant checks | todo | merge-into | E7-T5 | terraform checkov/tflint checks |
| v2-E10-T21 | Verify no Terraform drift across a down and up cycle | todo | merge-into | E7-T16 | env-down and sweep |
| v2-E10-T22 | Add prod profile (HA flag, min instances) and plan test | todo | close | - | prod profile and 10 QPS load test not in v3 (demo-scale only) |
| v2-E10-T23 | Load test with stub LLM at 10 QPS against synthetic corpus | todo | close | - | prod profile and 10 QPS load test not in v3 (demo-scale only) |
| v2-E10-T24 | Confirm demo month cost from the billing export | todo | merge-into | E8-T6 | spend ledger/cost export |
| v2-E10-T25 | Terraform the v2-E12 jobs, the receipt KMS key and the ledger export bucket | todo | close | - | receipt KMS, retention, canary drill not planned (plan s8) |
| v2-E10-T26 | Terraform retention settings and the retention check | todo | close | - | receipt KMS, retention, canary drill not planned (plan s8) |
| v2-E10-T27 | Add the canary drill and model preflight stages to demo-up | todo | close | - | receipt KMS, retention, canary drill not planned (plan s8) |
| v2-E10-T28 | Add the cloud restore drill with erasure-replay before traffic | todo | merge-into | E7-T23 | reindex/erasure drill workflows |
| v2-E11-T1 | Spike: FCA Handbook API format and rate limit | done | close | - | done in v2; spike result is history only |
| v2-E11-T2 | Spike: CELLAR rate behaviour and formats | done | close | - | done in v2; spike result is history only |
| v2-E11-T3 | Spike: eCFR terms page and API limits | done | close | - | done in v2; spike result is history only |
| v2-E11-T4 | Migration: source_registry and source_observations | todo | merge-into | E1-T2 | registry, bitemporal versions, llm_egress_ack in v3 migrations |
| v2-E11-T5 | Migration: bitemporal document_versions with EXCLUDE | todo | merge-into | E1-T2 | registry, bitemporal versions, llm_egress_ack in v3 migrations |
| v2-E11-T6 | Connector interface, types and fixture harness | todo | merge-into | E4-T3 | connector protocol, change capture, bronze/silver |
| v2-E11-T7 | Change capture: idempotent observations, silent edit, ordering | todo | merge-into | E4-T3 | connector protocol, change capture, bronze/silver |
| v2-E11-T8 | Listing diff: two-strike withdrawal and mass-delete breaker | todo | merge-into | E4-T3 | connector protocol, change capture, bronze/silver |
| v2-E11-T9 | reconcile_lineage: idempotent version and chunk reconcile | todo | merge-into | E4-T3 | connector protocol, change capture, bronze/silver |
| v2-E11-T10 | Source class policy: retire law, erase publisher and FCA | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E11-T11 | Boundary contracts and blocking rules | todo | merge-into | E4-T8 | quarantine and boundary rules |
| v2-E11-T12 | Quarantine batch circuit, operator release and reject | todo | merge-into | E4-T8 | quarantine and boundary rules |
| v2-E11-T13 | Model Armor document screening in the scan stage | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E11-T14 | Private ingest refused without llm_egress_ack | todo | merge-into | E1-T2 | registry, bitemporal versions, llm_egress_ack in v3 migrations |
| v2-E11-T15 | ecfr connector: 17 CFR 275 versions | todo | merge-into | E4-T2 | S2 eCFR connector and fixtures |
| v2-E11-T16 | sec connector: 497K per-CIK submissions | todo | merge-into | E4-T6 | S1 SEC connector |
| v2-E11-T17 | sec connector: RR quarterly datasets into fund_rr_facts | todo | merge-into | E4-T6 | S1 SEC connector |
| v2-E11-T18 | eurlex connector: CELLAR PRIIPs and MiFID in EN, DE, FR | todo | merge-into | E4-T4 | S3 EUR-Lex |
| v2-E11-T19 | legislation_gov_uk connector: point-in-time XML | todo | merge-into | E4-T5 | S4 legislation.gov.uk |
| v2-E11-T20 | fca_api connector: current text only | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E11-T21 | publisher connector: manual KIDs, 497K and ADV | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E11-T22 | FCA kill switch and purge_source('fca_api') | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E11-T23 | Cache invalidation on publish of a new PUBLIC version | todo | merge-into | E1-T9 | answer cache miss after new version |
| v2-E11-T24 | As-of from versions: known_at and no-history refusal | todo | merge-into | E1-T6 | as_of hard filter |
| v2-E11-T25 | Poison corpus test: nothing malformed is indexed | todo | merge-into | E6-T5 | ingest scan/poison corpus |
| v2-E11-T26 | First corpus, per-source fixtures and weekly live smoke | todo | merge-into | E4-T2 | S2 eCFR connector and fixtures |
| v2-E11-T27 | Optional ESMA / JC Q&A connector with disclaimer | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E11-T28 | GET /v1/admin/quarantine/summary for the compliance role | todo | close | - | Model Armor, FCA, private publisher, ESMA, quarantine UI not planned (plan s8) |
| v2-E12-T1 | Spike: Cloud SQL backup expiry while the instance is stopped | done | close | - | done in v2; spike result is history only |
| v2-E12-T2 | Spike: BigQuery time-travel probe and observable windows | done | close | - | done in v2; spike result is history only |
| v2-E12-T3 | Spike: Langfuse trace delete behaviour against a stub | done | close | - | done in v2; spike result is history only |
| v2-E12-T4 | Spike: Voyage batch throughput under the 25% RPM cap | todo | merge-into | E1-T1 | Voyage throughput in Voyage spike |
| v2-E12-T5 | Migration: deletion queue, steps, receipts and ledger tables | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T6 | Migration: source_purges and reconciliation tables | todo | close | - | reconciliation job and purge pull model not planned (plan s8) |
| v2-E12-T7 | erasure-worker role: poll, claim and request state machine | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T8 | Tombstone-first deletion under the document lock; operator release | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T9 | Postgres erasure step: ordered DELETE, counts, VACUUM, cache purge | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T10 | Advisor-scope erasure and subject unlink via pseudonym_map | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T11 | Admin API: advisor erasure, status read, document delete queue | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T12 | GCS erasure step: bronze, silver and quarantine objects | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T13 | BigQuery erasure step: batched DML and settings check | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T14 | Kafka erasure step: wait out retention and topic-scan probe | todo | close | - | Kafka / Langfuse erasure steps not planned |
| v2-E12-T15 | Langfuse erasure step: batch delete, retry and 24 h alert | todo | close | - | Kafka / Langfuse erasure steps not planned |
| v2-E12-T16 | Receipt phase 1: erasure_steps to signed JSON receipt | todo | close | - | signed receipts and canary drill not planned (plan s8) |
| v2-E12-T17 | erasure-verify: end-of-window re-sweeps and phase-2 receipt | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T18 | Document the deletion promise wording | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T19 | purge_source pull model: tenant erasure-worker polls source_purges | todo | close | - | reconciliation job and purge pull model not planned (plan s8) |
| v2-E12-T20 | erasure-replay and the daily ledger export | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T21 | Canary drill at demo start | todo | close | - | signed receipts and canary drill not planned (plan s8) |
| v2-E12-T22 | reconcile job: framework, manifests, source-bronze-silver-chunks | todo | close | - | reconciliation job and purge pull model not planned (plan s8) |
| v2-E12-T23 | reconcile: ANN canary, BigQuery, tombstones, BQ settings | todo | close | - | reconciliation job and purge pull model not planned (plan s8) |
| v2-E12-T24 | Replay twice after a parser bump: zero resurrection | todo | merge-into | E7-T22 | erasure ledger, proof and drill |
| v2-E12-T25 | embed_generations schema, active_embed_model and model allow-list | todo | merge-into | E1-T10 | embedding generations with active pointer |
| v2-E12-T26 | embed-backfill job with dual write while building | todo | merge-into | E1-T10 | embedding generations with active pointer |
| v2-E12-T27 | Generation validation and per-tenant flip, eval tenant first | todo | merge-into | E1-T10 | embedding generations with active pointer |
| v2-E12-T28 | Retire the blue generation after 7 days as an erasure-class operation | todo | merge-into | E1-T10 | embedding generations with active pointer |
| v2-E13-T1 | cells.json schema, signing and verification | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T2 | CellDirectory loader: GCS read, 60 s refresh, baked fallback | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T3 | GET /resolve?slug= from the signed directory | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T4 | principal: WRONG_CELL and TENANT_MOVED 421, zero DB reads | todo | merge-into | E1-T11 | cell-ready keys and 421 on wrong cell |
| v2-E13-T5 | Token tenant must equal URL tenant and cell map entry | todo | merge-into | E1-T11 | cell-ready keys and 421 on wrong cell |
| v2-E13-T6 | Two-cell docker compose suite with a cells.json router | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T7 | Cell down: 503 CELL_UNAVAILABLE; provider outage is not a cell failure | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T8 | Compose separation and per-cell data isolation tests | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T9 | Per-cell etl-public ingest and PUBLIC manifest | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T10 | PUBLIC manifest comparison and drift alert | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T11 | Multiple logins: two firms, one token each, alias fallback | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T12 | Privacy notice: residency wording and global-data list | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T13 | move-tenant job: state machine, freeze and rollback | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T14 | move-tenant: ordered Postgres copy and hash verify | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T15 | move-tenant: GCS and BigQuery copy, kill-target test | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
| v2-E13-T16 | move-tenant: cutover, moved 421, grace and source erase | todo | close | - | cells runtime, tenant move, multi-login not planned (plan s8) |
