# Inventory: ADRs and deep-dive sections (finadvisor, origin/main f3a4ede)

Ticket counts = ticket files in `epic/*/tickets/` that cite the ADR by id (approximate; 316 ticket files). "Impl" = built on origin/main: yes / partial / no (see Q7-asbuilt.md).

## ADRs

| ADR | Title | Decides today | Tickets | Impl |
|---|---|---|---|---|
| 001 | As-built MVP is the baseline | `00-as-built-baseline.md` records the code at d6c2bd3 and is the reference | 0 | yes (doc) |
| 002 | Pool tenancy, one Postgres with RLS | tenant_id everywhere, ENABLE+FORCE RLS, non-superuser NOBYPASSRLS role per process, per-txn set_config | 13 | no (RLS on chunks only, `SET ROLE`) |
| 003 | LIST partitions of chunks by tenant | chunks partitioned by tenant, HNSW+GIN per partition | 5 | no |
| 004 | Single retrieval enforcement point | `RetrievalService(principal)` is the only reader of content tables | 9 | no |
| 005 | Drop LiteLLM, in-process LLMClient | streaming client, retries, breaker, same-provider fallback | 7 | partial (LiteLLM gone, no LLMClient) |
| 006 | Models and prompt caching | answer sonnet-5-5, aux/judge haiku-5-5, fallback sonnet-4-6, caching | 8 | partial (config + retirement check) |
| 007 | Retrieve-first orchestration | retrieval before first LLM call, one streaming call with tools | 9 | no |
| 008 | Hybrid retrieval, rerank, confidence gate, chunking | voyage-4 halfvec, HNSW, FTS+RRF, rerank, refusal gate | 12 | no |
| 009 | Guardrails (OWASP LLM 2025) | Cloud Armor, input cap, Presidio, Model Armor flag, verifiers | 9 | no |
| 010 | Identity Platform multi-tenancy | tenant-aware ID token verify, tenant discovery | 12 | no |
| 011 | Kong as edge gateway | ALB, then Kong `fa-gateway` Cloud Run, then chat-api | 11 | partial (spikes, stub, no service) |
| 012 | External ALB + Cloud Armor, same origin | SPA on GCS bucket, `/v1/*` to Kong | 11 | no |
| 013 | Kafka on Confluent Basic, outbox | versioned topics, Schema Registry, transactional outbox | 19 | partial (local broker, test helpers) |
| 014 | ETL stack Dagster, dbt, BigQuery | bronze/silver/gold, Docling parse | 16 | no |
| 015 | Exact-match answer cache | `answer_cache` UNLOGGED with versioned key | 4 | no |
| 016 | Contextual retrieval behind a flag | haiku Batch headers, default off | 4 | no |
| 017 | Evaluation strategy and deploy gate | L0 deterministic per PR, L1-L3 evals, gates | 19 | partial (CI L0 pieces, MVP eval) |
| 018 | Observability and Langfuse Cloud | SDK 5.x wrapper, masking, OTel to Cloud Trace | 14 | partial (SDK pinned, spike; wrapper unmerged) |
| 019 | Compute mapping | one image, entrypoints api/worker/jobs, Cloud Run, Vite SPA | 12 | partial (Vite, api+migrate) |
| 020 | Demo-on-demand ops, Cloud SQL sizing | `make demo-up/down` flips activation, min instances | 15 | no |
| 021 | CI/CD GitHub Actions, WIF, gated deploy | lockfile installs, lint/test/security scans, plan on PR | 10 | partial (lockfile CI; no scans/WIF) |
| 022 | Async ACL changes | `acl_change_requests` + `acl-applier` worker | 6 | no |
| 023 | Gateway audit via Cloud Logging and BigQuery | Kong file-log whitelist, sink to `gateway_audit` | 3 | no |
| 024 | Direct VPC egress, no Cloud NAT | private-ranges-only, PGA, private run.app DNS | 6 | partial (edge network, no-NAT check) |
| 025 | Planning resolutions for v2 tickets | resolves open planning questions R1-Rn | 0 | partial (R6 model check built) |
| 026 | Source connector framework | listing-diff capture, retire vs erase classes, source list | 30 | no (spikes only) |
| 027 | Bitemporal documents/chunks on PG16 ranges | `document_versions`, valid/system ranges, as_of | 25 | no |
| 028 | Atomic version publish, tombstones, locking | indexer sole chunk writer, advisory lock per doc | 17 | no |
| 029 | Erasure architecture | Postgres deletion queue, windows, ledger replay | 38 | no (spikes only) |
| 030 | Proof of deletion | two-phase signed receipts, canary drill | 15 | no |
| 031 | Regional cells, signed static directory | `cells.json`, per-cell data, 421 wrong-cell | 20 | no |
| 032 | Multiple logins | one IdP tenant per firm, no identity merge | 10 | no |
| 033 | Tenant move protocol | freeze, copy, verify, cutover, drain, erase | 7 | no |
| 034 | Data contracts, quarantine, reconciliation | schema registry, dbt, Pandera, quarantine | 16 | no |
| 035 | Embedding generations (blue/green) | `embed_generations`, backfill, dual write | 12 | no |
| 036 | Guardrails on real data | ingest scan, numeric gate, licence footers, role policy | 27 | no |
| 037 | Golden set, guardrail sets, ablation protocol | 200 items, 4 arms, Holm, stats | 26 | no |
| 038 | Residency wording and LLM egress rule | at-rest residency only, `llm_egress_ack` | 7 | no |
| 039 | Stage 3 validation changes | rerank-3-lite default, BQ 48 h, Model Armor flag, pull purge | 26 | no |

Tally: yes 1, partial 10, no 28 (of 39).

## Deep-dive sections (arch/deep-dive/)

| file#heading | What it says |
|---|---|
| README | Index of the deep-dive files |
| 00#0 Status | Baseline mapped at d6c2bd3; doc-vs-code table (17 conflicts) |
| 00#1 Product and scope | MVP purpose and scope |
| 00#2 System context | MVP actors and external systems |
| 00#3 Containers and components (3.1-3.11) | frontend, api, auth, agent, tools, retrieval, pii, observability, db, gateway, stores as built |
| 00#4 Key flows (4.a chat, 4.b ingest, 4.c eval gate) | MVP sequence flows |
| 00#5 Data model | MVP schema (documents, chunks, rules) |
| 00#6 Interfaces (6.1-6.5) | HTTP endpoints, SSE contract, 4 tools, LLM path, LiteLLM routing |
| 00#7 Configuration (7.1-7.3) | Settings fields, hard-coded knobs, dev-secret defaults |
| 00#8 Runtime and deployment (8a, 8b) | MVP compose and Terraform as written |
| 00#9 CI/CD | MVP workflows and their defects |
| 00#10 Testing | MVP tests and skips |
| 00#11 Observability | MVP tracing/logging |
| 00#12 Security posture as built | MVP exposures |
| 00#13 Gap register | 62 gaps (13 critical, 16 high, 27 medium, 6 low) |
| 00#14 Inputs for future research | Keshav's numbers, vendor facts, unconfirmed items |
| 01#1.1 Goal | Compliance-aware RAG for wealth advisors, multi-tenant |
| 01#1.2 Keshav's decisions | Demo multi-tenant, cost range, Kong, cells, FCA, golden set |
| 01#1.3 Non-goals | What v2 does not do |
| 01#1.4 MVP critical gaps and fixes | Maps baseline gaps to v2 fixes |
| 02#2.1 Latency | TTFT, first stage, rerank, full-answer budgets |
| 02#2.2 Availability | demo no SLA, prod 99.5%, revocation 60 s |
| 02#2.3 Scale envelope | demo to 50 tenants/1M chunks |
| 02#2.4 Quality gates | citation, faithfulness, leaks=0, recall regression |
| 02#2.5 Cost | idle, demo month, budget alert |
| 02#2.6 Other attributes | Misc non-functional targets |
| 02#2.7 Erasure promise | windows per store |
| 02#2.8 As-of correctness | bitemporal answer guarantees |
| 02#2.9 Reconciliation freshness | drift bounds while running |
| 02#2.10 Eval sizes | golden/probe set sizes |
| 03 System context and boundaries | Actors, SaaS dependencies, trust boundaries |
| 04#4.1 External ALB | Edge load balancer role |
| 04#4.2 Cloud Armor | WAF and limits |
| 04#4.3 Kong (`fa-gateway`) | Gateway responsibilities |
| 04#4.4 SPA bucket | Static hosting |
| 04#4.5 chat-api modules | auth, principal, retrieval, guardrails, agent, llm, events, admin |
| 04#4.6 Valkey | Memorystore for rate limits |
| 04#4.7 fa-worker | Worker pool roles |
| 04#4.8 Cloud Run jobs | Migrate, erasure, ledger-export, etc. |
| 04#4.9 Cloud SQL | PG16 + pgvector 0.8.5 |
| 04#4.10 GCS bronze | Object store layout |
| 04#4.11 BigQuery | Analytics store |
| 04#4.12 Platform services and deployment view | Cloud topology |
| 04#4.13 SaaS dependencies | Anthropic, Voyage, Langfuse, Confluent, etc. |
| 04-1#4.14 Key flows | Chat, ingest, delete sequences |
| 04-2#4.15 Source connector framework | list/diff/fetch connectors |
| 04-2#4.16 reconcile_lineage | Lineage reconciliation |
| 04-2#4.17 Indexer atomic publish and lock order | One txn per doc under advisory lock |
| 04-2#4.18 as_of resolver | Date resolution rules |
| 04-2#4.19 Erasure worker | Queue, ledger, order of stores |
| 04-2#4.20 purge_source('fca_api') | Pull model via `source_purges` |
| 04-2#4.21 acl-applier | Polling ACL worker |
| 04-2#4.22 Reconciliation job | Drift detection across stores |
| 04-2#4.23 Canary drill | Deletion proof at demo start |
| 04-2#4.24 Cell directory, 421, tenant move | Regional cells |
| 04-2#4.25 Guardrail ingest scan and quarantine | Document screening |
| 04-2#4.26 Numeric grounding gate | Withhold unsupported numbers |
| 04-2#4.27 Embedding generations | Blue/green embed backfill |
| 05#5.1 Entity-relationship diagram | Full v2 ERD |
| 05#5.2 Tables | Table list and owners |
| 05#5.3 Roles | Per-process DB roles |
| 05-1#5.4 Row-level security | Policies and grants |
| 05-1#5.5 Partitioning and indexes | LIST partitions, HNSW, GIN |
| 05-1#5.6 Hybrid retrieval statement | SQL for FTS+dense RRF |
| 05-1#5.7 Answer cache | Cache table and purge |
| 05-1#5.8 Object and analytics storage | GCS and BigQuery layout |
| 05-1#5.9 Source registry, observations, versions | Versioning tables |
| 05-1#5.10 Chunk versioning and embedding generations | 8-column chunk key, EXCLUDE |
| 05-1#5.11 Deletion tables | queue, ledger, receipts |
| 05-1#5.12 Pseudonyms, manifests, tenant flags | Support tables |
| 05-1#5.13 RLS and grants of new tables | Access rules |
| 05-1#5.14 Per-store retention and windows | Retention settings |
| 06#6.1 HTTP API v1 | Endpoints behind Kong |
| 06#6.2 SSE event contract | Event types and fields |
| 06#6.3 Tool contracts | Agent tools |
| 06#6.4 Kafka topic catalogue | Topics and payload rules |
| 06#6.5 Kong routes and plugins | OSS 3.9.4 DB-less config |
| 06#6.6 Configuration keys | All env keys |
| 06#6.7 Connector contract | Source connector interface |
| 06#6.8 `source_observations` and bronze contract | Bronze record format |
| 06#6.9 Deletion API, receipts, kill switch | Erasure API |
| 06#6.10 `as_of` parameter and echo | Query date semantics |
| 06#6.11 Cells directory and wrong-cell response | `cells.json`, 421 |
| 07#7.1 Failure modes | Component failure table |
| 07#7.2 Scale triggers | When to scale |
| 07#7.3 Recovery | Restore procedures |
| 07#7.4 Edge-case catalogue | Cases from ADR-026..039 |
| 07#7.5 Scale envelope | Provider limits, re-embed times |
| 07#7.6 Regional cells, control plane, tenant move | Cell failure handling |
| 08#8.1 OWASP LLM Top 10 mapping | Control per risk |
| 08#8.2 Authentication and tenant discovery | IdP flow |
| 08#8.3 Network | Ingress, egress, VPC |
| 08#8.4 Secrets | Secret Manager use |
| 08#8.5 Leak-path controls | Data exposure paths |
| 08#8.6 Ingest scan, quarantine, numeric gate | Guardrail detail |
| 08#8.7 Data egress, residency, erasure | Residency wording |
| 08#8.8 Role policy, licence footers, source terms | Policy controls |
| 09#9.1 Traces | Langfuse + OTel |
| 09#9.2 Metrics | Log-based and OTel metric names |
| 09#9.3 Logs | JSON schema keys |
| 09#9.4 Health | healthz/readyz |
| 09#9.5 SLOs and alerts | Burn-rate alerts, budget |
| 09#9.6 Evaluation signals | Judge scores |
| 09#9.7 Reconciliation alerts | Drift alerts |
| 09#9.8 Deletion receipts and canary | Erasure monitoring |
| 09#9.9 Guardrail measurement | Weekly guardrail metrics |
| 10#10.1 Platform spikes | Open spikes from rounds 1-3 |
| 10#10.2 Round-4 UNVERIFIED facts | Items to spike or measure |
| 11#Target (v2) | Stack with versions |
| 11#Source connectors (R4) | Public/private source stack |
| 11#Round 4 cost and budget | Monthly cost model |
| 11#Unverified items (R4) | Unverified stack facts |
| 11#As built (MVP, d6c2bd3) | Stack at baseline |
