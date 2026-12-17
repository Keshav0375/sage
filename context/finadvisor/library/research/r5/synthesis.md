# FinAdvisor r5 synthesis: what to keep, change or cut

Question: which ADR-001..ADR-039 decisions and deep-dive sections should the v3 plan keep, change or cut, and why is delivery slow (24 of 315 tickets done)?
Date: 2026-12-13. Workflow: wf-20261213-1421-3a8e. Writer: synthesis-writer.
Evidence (this folder): Q1-anthropic-docs.md, Q2-rag.md, Q3Q4-guardrails-eval.md, Q5-platform.md, Q6-delivery.md, Q7-asbuilt.md, inventory.md, skeptic-evidence.md (corrections applied). ADR text: arch/decision-logs.md.

Note: verdicts are recommendations, not design decisions. Q5 costs are ESTIMATES and its ticket counts are loose grep (they overlap). Anything marked 1SRC, WEAK or UNCONFIRMED rests on one source or was not verified.

## Summary table

| concept | today | verdict | why | evidence |
|---|---|---|---|---|
| ADR-001 | As-built MVP is the baseline | change | Keep the rule; refresh 00-as-built-baseline.md (G-05, G-10, G-11, G-13, G-28, G-44, G-49 already fixed) | Q7-asbuilt.md s3 rows 13-14 |
| ADR-002 | Pool tenancy, RLS | keep | Keep and pull forward; RLS is on chunks only today | backend/db/schema.sql:61-64, backend/src/db/rls.py:11 (Q7-asbuilt.md s2) |
| ADR-003 | LIST partitions of chunks | change | Defer (5 tickets) until tenant count needs it; RLS + tenant_id indexes first. Coordinator judgement, WEAK external evidence | backend/db/schema.sql:52 (ivfflat, unpartitioned); Q2-rag.md row 11 (one HNSW fine at 10-50k chunks, engineering reasoning) |
| ADR-004 | Single retrieval enforcement point | keep | Keep and pull forward; no principal module exists | Q7-asbuilt.md s3 row 5 (backend/src has no principal/retrieval service) |
| ADR-005 | In-process LLMClient | change | Keep in-process client; fallback = tier degrade/retry; no Priority Tier; retry before first token only. Same model id on Vertex AI as second route is inference (not a vendor quote), optional, +10% regional price, needs K1 and K-R4-1 says Vertex is costed not built: scope question 8 | platform.claude.com/docs/en/api/service-tiers (2026-12-13); platform.claude.com/docs/en/api/errors (2026-12-13); Q1-anthropic-docs.md Q7 |
| ADR-006 | Models and prompt caching | change | Answer Sonnet 5.5; aux/router/guard Haiku 5.5; Opus 5.5 offline only; caching kept, 512-token min, 5m/1h, auto caching, read 0.05x; redo cost budget (+30% tokens); re-check fallback sonnet-4-6 (UNCONFIRMED) | platform.claude.com/docs/en/about-claude/pricing (2026-12-13); platform.claude.com/docs/en/build-with-claude/prompt-caching (2026-12-13) |
| ADR-007 | Retrieve-first orchestration | keep | Fixed RAG workflow beats agentic search here; agentic loop only as later ablation | anthropic.com/engineering/building-effective-agents (read 2026-12-13); arXiv 2605.05538, 2510.25518 |
| ADR-008 | Hybrid retrieval, rerank, gate, chunking | change | Keep chunking and hybrid RRF; add insufficient-context output path beside score gate (1 source); rerank-3-lite default kept, Cohere Rerank 4 Fast as exploratory arm; no HyDE; decomposition only as ablation | arXiv 2411.06037 (single source); arXiv 2603.06976; arXiv 2603.13301; docs.voyageai.com/docs/reranker (2026-12-13) |
| ADR-009 | Guardrails (OWASP LLM 2025) | keep | Keep Presidio, deterministic citation verifier, OWASP map; add NLI/AutoAIS citation metric offline only | arXiv 2305.14627 (ALCE), arXiv 2407.12858; genai.owasp.org/llm-top-10 (2026-12-13) |
| ADR-010 | Identity Platform multi-tenancy | keep | Keep and pull forward; auth is still an X-User-Id header | backend/src/auth/jwt.py:10 |
| ADR-011 | Kong as edge gateway | keep | Binding; DB-less single-container trim (~10-15 tickets) is a scope question | Q5-platform.md (Kong row, ESTIMATE) |
| ADR-012 | External ALB + Cloud Armor | keep | Binding edge; re-scope into slices after skeleton | Q5-platform.md; Q7 s2 (no ALB/Armor in terraform) |
| ADR-013 | Kafka on Confluent Basic, outbox | keep | Binding learning goal; sequence after walking skeleton; outbox-only/Pub/Sub variant (~40-50 tickets) is a scope question | Q5-platform.md (Kafka row; Confluent idles at $0, ESTIMATE of tickets) |
| ADR-014 | ETL: Dagster, dbt, BigQuery | keep | Keep dbt + bronze/silver/gold on BigQuery; dropping Dagster (~15-20 tickets, $5-20/month) is a scope question | Q5-platform.md (ETL row, ESTIMATE) |
| ADR-015 | Exact-match answer cache | keep | Exact key only; semantic cache risky for regulated advice | arXiv 2411.13820; arXiv 2502.03771; arXiv 2601.23088 |
| ADR-016 | Contextual retrieval behind a flag | keep | Default off; recompute cost on 5.5 prices (35/49/67% is vendor, dense baseline) | anthropic.com/news/contextual-retrieval (2026-12-13); arXiv 2603.23533 |
| ADR-017 | Evaluation strategy and deploy gate | change | PR gate on deterministic metrics only until judge calibrated; ~$1.4 per 60-question run (ARITH: $1.1 on Sonnet 5.5 prices plus 30% tokens); Q3Q4 rated this KEEP with a tweak, so the change label is a re-labelling; offline per release, online sampling via Langfuse | coordinator judgement (no URL); Q3Q4-guardrails-eval.md G2 |
| ADR-018 | Observability and Langfuse Cloud | keep | Keep Langfuse Cloud SDK v5/OTel; first build step is fixing tracing (E0-T8); Hobby prompt-management access UNCONFIRMED | backend/src/observability/tracing.py:24,41,55 vs backend/pyproject.toml:17; langfuse.com/pricing (2026-12-13) |
| ADR-019 | Compute mapping | keep | Keep; re-scope into slices | Q7 s3 row 12 |
| ADR-020 | Demo-on-demand ops | keep | Keep; re-scope into slices | Q5-platform.md (idle cost ~$0 for Confluent, BigQuery, Model Armor) |
| ADR-021 | CI/CD GitHub Actions, WIF | keep | Keep; E0-T13 then E0-T14 is the serial gate (279 dependents) | Q6-delivery.md s2 |
| ADR-022 | Async ACL changes | keep | Keep, but later than the skeleton | Q6-delivery.md s2 (not in demo A closure) |
| ADR-023 | Gateway audit via Cloud Logging/BigQuery | keep | Cheap; tie to the Kong scope question | Q5-platform.md; Q3Q4-guardrails-eval.md Part F |
| ADR-024 | Direct VPC egress, no NAT | keep | Keep; re-scope into slices | Q7 s3 row 11 |
| ADR-025 | Planning resolutions for v2 tickets | cut | Retire as a live ADR once the v3 plan replaces the v2 tickets; 0 tickets cite it | inventory.md (0 tickets); command grep -l ADR-025 epic/*/tickets returns none |
| ADR-026 | Source connector framework | keep | Keep; start with 1-2 sources, later than skeleton | Q6-delivery.md s2 (not in demo A closure) |
| ADR-027 | Bitemporal documents/chunks, as-of | keep | Keep hard as-of filter semantics | arXiv 2608.09393; arXiv 2510.08109 |
| ADR-028 | Atomic version publish, locking | keep | Keep; re-scope into slices | inventory.md |
| ADR-029 | Erasure architecture | change | Q5 lighter variant: keep ledger + PG/BQ erasure + simple proof row; drop the cross-system attestation report (~8 tickets, ESTIMATE). Further deferral (ledger replay) is coordinator judgement. Compliance: scope question 5 | Q5-platform.md Deletion row (ESTIMATE); inventory.md Impl = no (spikes only); coordinator judgement (ticket-count estimate) |
| ADR-030 | Proof of deletion | change | Q5 lighter variant: simple proof row, no signed cross-system attestation; canary drill deferral is coordinator judgement (scope question 5) | Q5-platform.md Deletion row (ESTIMATE); inventory.md Impl = no; coordinator judgement (ticket-count estimate) |
| ADR-031 | Regional cells, signed directory | keep | Keshav decision K-R4-1 (deep-dive 01 s1.2): two cells tested locally, one region deployed. One region with cell-ready keys is scope question 7, not a recommendation | deep-dive 01 s1.2 K-R4-1 (2026-11-02); Q5-platform.md cells row (loose grep 92 vs ~15 core, ESTIMATE); Q6-delivery.md s2 (E8-T2 depends on E13-T3) |
| ADR-032 | Multiple logins | keep | Tied to cells (K-R4-1); any deferral is scope question 7 | deep-dive 01 s1.2 K-R4-1; Q5-platform.md cells row |
| ADR-033 | Tenant move protocol | keep | Tied to cells (K-R4-1); any deferral is scope question 7 | deep-dive 01 s1.2 K-R4-1; Q5-platform.md cells row |
| ADR-034 | Data contracts, quarantine, reconciliation | change | Q5 lighter variant: dbt tests as contracts + one quarantine table, no quarantine UI (~6 tickets, ESTIMATE); reconciliation later is coordinator judgement, no external source | coordinator judgement (ticket-count estimate): inventory.md ADR-034 Impl = no, 16 tickets; Q5-platform.md contracts row |
| ADR-035 | Embedding generations (blue/green) | keep | Keep blue/green: the code is still on voyage-3 (embeddings.py:11), so the first move to voyage-4 is a model-family jump and needs it. Same-family voyage-4 swaps need no re-embed (shared space). No ticket saving claimed. 10-50k chunks re-embed for ~$0.24-2.40 | docs.voyageai.com/docs/embeddings (2026-12-13); Q2-rag.md re-embedding arithmetic |
| ADR-036 | Guardrails on real data | keep | Keep ingest scan, numeric gate, footers, role policy | arXiv 2403.14720; anthropic.com/research/prompt-injection-defenses (2025-11-24) |
| ADR-037 | Golden set, ablation protocol, stats | change | LLM drafts ~250 items; Keshav verifies 150 spans, ~150 balanced judge labels, 25 relabels = ~10-11 h vs K4 46-63 h; judge gate on pooled dev+test point-estimate TPR/TNR >= 0.8 with the Wilson CI reported (informational), instead of rho^2 >= 0.4; judge calibration happens after the walking skeleton, PR gate stays deterministic until then | skeptic-evidence.md claims 15-17; tessl.io/registry/skills/github/hamelsmu/evals-skills/validate-evaluator (1 secondary source); arXiv 2306.05685 |
| ADR-038 | Residency wording and LLM egress rule | keep | Keep at-rest residency wording and llm_egress_ack | Q3Q4-guardrails-eval.md Part D item 4 |
| ADR-039 | Stage 3 validation changes | keep | Keep rerank-3-lite default (Q2); Cohere Rerank 4 Fast is an exploratory arm or replaces one of ADR-037 four arms, not a fifth confirmatory arm, and is a new data processor (ADR-038 egress question); Model Armor chat-only behind flag | Q2-rag.md row 3; docs.voyageai.com/docs/reranker (2026-12-13); decision-logs.md ADR-037 (4 arms); Q5-platform.md (Model Armor row) |
| deep-dive README | as written | keep | Index only | inventory.md |
| deep-dive 00#0 Status | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#1 Product and scope | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#2 System context | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#3 Containers and components (3.1-3.11) | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#4 Key flows (4.a chat, 4.b ingest, 4.c eval gate) | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#5 Data model | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#6 Interfaces (6.1-6.5) | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#7 Configuration (7.1-7.3) | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#8 Runtime and deployment (8a, 8b) | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#9 CI/CD | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#10 Testing | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#11 Observability | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#12 Security posture as built | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#13 Gap register | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 00#14 Inputs for future research | as written | change | Doc-staleness: refresh to origin/main f3a4ede (ADR-001 rule kept) | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 01#1.1 Goal | as written | keep | Goal and decisions stand; scope questions pending | Q5-platform.md |
| deep-dive 01#1.2 Keshav's decisions | as written | keep | Goal and decisions stand; scope questions pending | Q5-platform.md |
| deep-dive 01#1.3 Non-goals | as written | keep | Goal and decisions stand; scope questions pending | Q5-platform.md |
| deep-dive 01#1.4 MVP critical gaps and fixes | as written | change | Refresh gap map after fixes | Q7-asbuilt.md s3 rows 13-14 |
| deep-dive 02#2.1 Latency | as written | keep | Targets stand | - |
| deep-dive 02#2.2 Availability | as written | keep | Targets stand | - |
| deep-dive 02#2.3 Scale envelope | as written | keep | Targets stand | - |
| deep-dive 02#2.4 Quality gates | as written | change | Gate on deterministic metrics until judge calibrated (ADR-017/037) | coordinator judgement (no URL); Q3Q4-guardrails-eval.md G2 |
| deep-dive 02#2.5 Cost | as written | change | Redo cost budget on 5.5 prices and +30% tokens (ADR-006) | platform.claude.com/docs/en/about-claude/pricing (2026-12-13) |
| deep-dive 02#2.6 Other attributes | as written | keep | Targets stand | - |
| deep-dive 02#2.7 Erasure promise | as written | change | Windows follow ADR-029/030 lighter variant (ledger kept) | Q5-platform.md Deletion row; coordinator judgement (ticket-count estimate) |
| deep-dive 02#2.8 As-of correctness | as written | keep | Targets stand | - |
| deep-dive 02#2.9 Reconciliation freshness | as written | keep | Targets stand | - |
| deep-dive 02#2.10 Eval sizes | as written | change | Eval sizes follow ADR-037 recipe | skeptic-evidence.md claim 17 |
| deep-dive 03 System context and boundaries | as written | keep | Keep | - |
| deep-dive 04#4.1 External ALB | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.2 Cloud Armor | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.3 Kong (`fa-gateway`) | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.4 SPA bucket | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.5 chat-api modules | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.6 Valkey | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.7 fa-worker | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.8 Cloud Run jobs | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.9 Cloud SQL | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.10 GCS bronze | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.11 BigQuery | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.12 Platform services and deployment view | as written | keep | Follows ADR-011/012/019 (keep) | - |
| deep-dive 04#4.13 SaaS dependencies | as written | change | Vertex AI second LLM route is optional inference (scope question 8); Langfuse tier | platform.claude.com/docs/en/api/service-tiers (2026-12-13); langfuse.com/pricing (2026-12-13) |
| deep-dive 04-1#4.14 Key flows | as written | change | Answer path uses native Citations with search_result blocks (ADR-006/007) | platform.claude.com/docs/en/build-with-claude/citations (2026-12-13) |
| deep-dive 04-2#4.15 Source connector framework | as written | keep | Keep | - |
| deep-dive 04-2#4.16 reconcile_lineage | as written | change | dbt tests as contracts + one quarantine table (ADR-034) | coordinator judgement (ticket-count estimate); inventory.md ADR-034 Impl = no |
| deep-dive 04-2#4.17 Indexer atomic publish and lock order | as written | keep | Keep | - |
| deep-dive 04-2#4.18 as_of resolver | as written | keep | Keep | - |
| deep-dive 04-2#4.19 Erasure worker | as written | change | Keep ledger, defer ledger replay (ADR-029; replay deferral is coordinator judgement) | Q5-platform.md Deletion row; coordinator judgement (ticket-count estimate) |
| deep-dive 04-2#4.20 purge_source('fca_api') | as written | keep | Keep | - |
| deep-dive 04-2#4.21 acl-applier | as written | keep | Keep | - |
| deep-dive 04-2#4.22 Reconciliation job | as written | change | Reconciliation later (ADR-034; coordinator judgement) | coordinator judgement (ticket-count estimate); inventory.md ADR-034 Impl = no |
| deep-dive 04-2#4.23 Canary drill | as written | change | Defer canary drill (ADR-030; coordinator judgement) | Q5-platform.md Deletion row; inventory.md Impl = no; coordinator judgement (ticket-count estimate) |
| deep-dive 04-2#4.24 Cell directory, 421, tenant move | as written | keep | Follows ADR-031 (K-R4-1); one-region variant is scope question 7 | deep-dive 01 s1.2 K-R4-1 |
| deep-dive 04-2#4.25 Guardrail ingest scan and quarantine | as written | keep | Keep | - |
| deep-dive 04-2#4.26 Numeric grounding gate | as written | keep | Keep | - |
| deep-dive 04-2#4.27 Embedding generations | as written | keep | Keep blue/green (voyage-3 to voyage-4 is a family jump); same-family swaps need no re-embed (ADR-035) | docs.voyageai.com/docs/embeddings (2026-12-13) |
| deep-dive 05#5.1 Entity-relationship diagram | as written | change | ERD drops LIST partitions only (ADR-003); generation tables stay (ADR-035 KEEP) | backend/db/schema.sql:52; Q2-rag.md row 11 |
| deep-dive 05#5.2 Tables | as written | keep | Follows ADR-002/027 (keep) | - |
| deep-dive 05#5.3 Roles | as written | keep | Follows ADR-002/027 (keep) | - |
| deep-dive 05-1#5.4 Row-level security | as written | keep | Keep | - |
| deep-dive 05-1#5.5 Partitioning and indexes | as written | change | Defer LIST partitions (ADR-003) | backend/db/schema.sql:52; Q2-rag.md row 11 |
| deep-dive 05-1#5.6 Hybrid retrieval statement | as written | keep | Keep | - |
| deep-dive 05-1#5.7 Answer cache | as written | keep | Keep | - |
| deep-dive 05-1#5.8 Object and analytics storage | as written | keep | Keep | - |
| deep-dive 05-1#5.9 Source registry, observations, versions | as written | keep | Keep | - |
| deep-dive 05-1#5.10 Chunk versioning and embedding generations | as written | keep | Keep embedding generations; blue/green needed for family jumps (ADR-035) | docs.voyageai.com/docs/embeddings (2026-12-13) |
| deep-dive 05-1#5.11 Deletion tables | as written | change | Keep ledger and a simple proof row; defer signed receipts (ADR-029/030) | Q5-platform.md Deletion row; coordinator judgement (ticket-count estimate) |
| deep-dive 05-1#5.12 Pseudonyms, manifests, tenant flags | as written | keep | Keep | - |
| deep-dive 05-1#5.13 RLS and grants of new tables | as written | keep | Keep | - |
| deep-dive 05-1#5.14 Per-store retention and windows | as written | keep | Keep | - |
| deep-dive 06#6.1 HTTP API v1 | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.2 SSE event contract | as written | change | Add citations_delta events from native Citations | platform.claude.com/docs/en/build-with-claude/citations (2026-12-13) |
| deep-dive 06#6.3 Tool contracts | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.4 Kafka topic catalogue | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.5 Kong routes and plugins | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.6 Configuration keys | as written | change | Model ids and fallback keys per ADR-006 | platform.claude.com/docs/en/about-claude/pricing (2026-12-13) |
| deep-dive 06#6.7 Connector contract | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.8 `source_observations` and bronze contract | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.9 Deletion API, receipts, kill switch | as written | change | Erasure API with simple proof row first (ADR-029/030) | Q5-platform.md Deletion row; coordinator judgement (ticket-count estimate) |
| deep-dive 06#6.10 `as_of` parameter and echo | as written | keep | Follows ADR-011/013/026 (keep) | - |
| deep-dive 06#6.11 Cells directory and wrong-cell response | as written | keep | Follows ADR-031 (K-R4-1); scope question 7 | deep-dive 01 s1.2 K-R4-1 |
| deep-dive 07#7.1 Failure modes | as written | change | Add mid-stream error, 529, no Priority Tier | platform.claude.com/docs/en/api/errors (2026-12-13); platform.claude.com/docs/en/api/service-tiers (2026-12-13) |
| deep-dive 07#7.2 Scale triggers | as written | keep | Follows ADR-026..039 (keep) | - |
| deep-dive 07#7.3 Recovery | as written | keep | Follows ADR-026..039 (keep) | - |
| deep-dive 07#7.4 Edge-case catalogue | as written | keep | Follows ADR-026..039 (keep) | - |
| deep-dive 07#7.5 Scale envelope | as written | change | Re-embed times/costs per Q2 | Q2-rag.md re-embedding arithmetic |
| deep-dive 07#7.6 Regional cells, control plane, tenant move | as written | keep | Follows ADR-031 (K-R4-1); scope question 7 | deep-dive 01 s1.2 K-R4-1 |
| deep-dive 08#8.1 OWASP LLM Top 10 mapping | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.2 Authentication and tenant discovery | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.3 Network | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.4 Secrets | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.5 Leak-path controls | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.6 Ingest scan, quarantine, numeric gate | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.7 Data egress, residency, erasure | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 08#8.8 Role policy, licence footers, source terms | as written | keep | Follows ADR-009/036/038 (keep) | - |
| deep-dive 09#9.1 Traces | as written | keep | Follows ADR-018 (keep, fix tracing first) | - |
| deep-dive 09#9.2 Metrics | as written | keep | Follows ADR-018 (keep, fix tracing first) | - |
| deep-dive 09#9.3 Logs | as written | keep | Follows ADR-018 (keep, fix tracing first) | - |
| deep-dive 09#9.4 Health | as written | keep | Follows ADR-018 (keep, fix tracing first) | - |
| deep-dive 09#9.5 SLOs and alerts | as written | keep | Follows ADR-018 (keep, fix tracing first) | - |
| deep-dive 09#9.6 Evaluation signals | as written | change | Judge scores reported as TPR/TNR with CIs (ADR-037) | skeptic-evidence.md claim 17 |
| deep-dive 09#9.7 Reconciliation alerts | as written | change | Narrow with ADR-034 (coordinator judgement) | coordinator judgement (ticket-count estimate); inventory.md ADR-034 Impl = no |
| deep-dive 09#9.8 Deletion receipts and canary | as written | change | Defer signed receipts and canary alerts (ADR-029/030) | Q5-platform.md Deletion row; coordinator judgement (ticket-count estimate) |
| deep-dive 09#9.9 Guardrail measurement | as written | keep | Follows ADR-018 (keep, fix tracing first) | - |
| deep-dive 10#10.1 Platform spikes | as written | keep | Spike list kept | - |
| deep-dive 10#10.2 Round-4 UNVERIFIED facts | as written | keep | Spike list kept | - |
| deep-dive 11#Target (v2) | as written | change | Models Sonnet 5.5/Haiku 5.5 (ADR-006) | platform.claude.com/docs/en/about-claude/pricing (2026-12-13) |
| deep-dive 11#Source connectors (R4) | as written | keep | Stack list kept | - |
| deep-dive 11#Round 4 cost and budget | as written | change | Recompute cost on 5.5 prices | platform.claude.com/docs/en/about-claude/pricing (2026-12-13) |
| deep-dive 11#Unverified items (R4) | as written | keep | Stack list kept | - |
| deep-dive 11#As built (MVP, d6c2bd3) | as written | change | Doc-staleness: refresh to origin/main f3a4ede | Q7-asbuilt.md s3 |

## Q1 AI core

Answer: keep retrieve-first with a fixed workflow; change the model line-up, the fallback and the citation path.
- ADR-007 KEEP. Anthropic: "optimizing single LLM calls with retrieval and in-context examples is usually enough." (anthropic.com/engineering/building-effective-agents). Agentic loop only as a later ablation. Measured agentic costs: arXiv 2605.05538 (2.6x tokens on BRIGHT), arXiv 2510.25518 (5.02 s vs 0.79 s); both preprints.
- ADR-006 CHANGE. Answer Sonnet 5.5 ($2/$10 per MTok, cache read $0.10); aux, router and guard classifiers Haiku 5.5 ($0.10/$0.50, but a prompt over 100K pays $0.50/$2.50); Opus 5.5 ($4/$20) offline only (judge calibration, hard eval cases). Caching stays: 512-token minimum, 5m/1h TTL, automatic caching, cache read 0.05x on Opus/Sonnet 5.5. New tokenizer gives about 30% more tokens, so redo the cost budget. Fallback id "sonnet-4-6" availability is UNCONFIRMED. Sources: pricing and prompt-caching pages (2026-12-13), confirmed by skeptic-evidence.md claims 1 and 4.
- ADR-005 KEEP in-process client, CHANGE fallback: tier degrade (Sonnet to Haiku) or retry. A same-model Vertex AI second route is inference (not a vendor quote), optional, +10% regional price, needs K1, and K-R4-1 records Vertex as costed, not built: scope question 8. Cut any Priority Tier assumption: "Service tiers are legacy" and the 5.5 models are excluded (skeptic claim 3). "The SDK doesn't retry an error in a stream", so the client retries before the first token only.
- Answer contract: citations plus output_config.format returns a 400 (skeptic claim 2). Recommend native Citations with search_result blocks for the answer call (replaces custom citation-id JSON) and structured outputs only for aux calls (router, judge, verifiers). Keep SSE streaming (citations_delta events). The search_result block spec (required fields, limits) was not read: UNCONFIRMED. ADR-009's verifier (ids plus quote overlap) would have to move to native citation ranges. Whether strict tools conflict with citations is UNCONFIRMED.
- Single-source or unconfirmed: Sonnet 5.5 cannot disable thinking (latency effect on short QA UNCONFIRMED); Langfuse Hobby access to prompt management and judge UNCONFIRMED.

## Q2 RAG

Answer: keep the structure; change the gate, the rerank default and the embedding-generation machinery.
- KEEP: structure-aware chunking (arXiv 2603.06976, preprint, from a search summary), hybrid tsvector plus dense with RRF on PG16, exact-match answer cache (ADR-015; semantic caches show about 30% judge mismatch at 0.9 threshold, arXiv 2411.13820), as-of hard filter (arXiv 2608.09393, 2510.08109, small preprints), jurisdiction as a metadata filter (engineering reasoning, WEAK), contextual retrieval behind a flag default off (Anthropic 35/49/67% is vendor, dense baseline; recompute cost on 5.5 prices).
- ADR-008 CHANGE: add an "insufficient context" output path in the generation call next to the score gate (arXiv 2411.06037, 1SRC, 2-10% better correct-among-answered). Rerank-3-lite stays the default (Q2); a Cohere Rerank 4 Fast arm is exploratory or replaces one of ADR-037's four arms (not a fifth), gains are vendor-reported only, and Cohere would be a new data processor (ADR-038 egress question). No HyDE; query decomposition only as an ablation for comparison questions (arXiv 2603.13301). pg_textsearch (Cloud SQL PG17+ preview, Google Cloud blog 2026-09-18) is a spike only, not a dependency; GA date unknown.
- ADR-035 KEEP: the voyage-4 family shares one embedding space ("All embeddings created with the 4 series are compatible with each other", docs.voyageai.com/docs/embeddings). Re-embedding 10-50k chunks costs about $0.24-2.40 (Q2 arithmetic, ~400 tokens per chunk assumed). The code is still on voyage-3 (backend/src/retrieval/embeddings.py:11), so the first move to voyage-4 is a model-family jump and blue/green is needed; only same-family swaps skip the re-embed. No ticket saving is claimed (Q5's ~4-ticket lighter variant is not adopted). voyage-context-4 compatibility is an ASSUMPTION (not documented).
- ADR-039 KEEP: rerank-3-lite default stays; other items follow their topic rows.

## Q3 Guardrails and compliance

Answer: keep the deterministic guards; add an offline NLI metric and a one-page demo compliance floor.
- KEEP: Presidio PII (no published recall; probe DE/FR before claiming), spotlighting of retrieved text (evidence is GPT-3.5/4 era, arXiv 2403.14720), citation and numeric verifiers (ADR-009/036; exact-number gating has no published precedent), OWASP LLM 2025 mapping (genai.owasp.org/llm-top-10), audit trail, ADR-038 wording, ADR-023 audit via Cloud Logging and BigQuery (tie to the Kong scope question).
- CHANGE: add an AutoAIS/NLI-style citation metric offline only (ALCE arXiv 2305.14627; not on the hot path). Model Armor screens chat only, behind a flag.
- Demo compliance floor (recommendation, not legal advice): informational answers only; refuse personalised recommendations; standing disclaimer; full transcript retention; the demo assumes no real clients and that it is not an authorised firm (scope question 6).
- Regulation facts: EU AI Act Annex III does not list investment advice (confirmed, artificialintelligenceact.eu/annex/3). Digital Omnibus on AI in force 2026-07-27 with Annex III date 2027-12-02 (the regulation number is one source, WEAK). FINRA Regulatory Notice 24-09 (2024-06-27) confirmed: rules are technology neutral. FCA PS25/22 (2025-12-11) targeted support goes live 6 April 2026 (confirmed); "boundary unchanged" is reported only by secondary commentary (CMS): WEAK. ESMA public statement of 30 May 2024, ref ESMA35-335435667-5924, speaks of acting in the "best interest of the client"; the suitability emphasis comes from law-firm commentary (secondary), and "general-purpose AI should not be relied on" was recall, WEAK. Reg BI (SEC, 2019-06-05) scope text was not re-read; "recommendation is the line not to cross" is the rule's own title plus common knowledge.

## Q4 Eval and LLMOps

Answer: change ADR-037 to a verify-and-calibrate recipe and ADR-017 to a deterministic PR gate; keep Langfuse but fix tracing first.
- ADR-037 CHANGE: the LLM drafts about 250 candidate items; Keshav verifies 150 spans (3.75 h at an assumed 1.5 min each), gives about 150 balanced binary judge labels (the first 100 plus the 50 the skeptic shows are needed; 6.25 h at an assumed 2.5 min), plus 25 relabels (0.6 h). Total about 10-11 h against K4 46-63 h. Per-item minutes are assumptions.
- Why 150 and not 100: with 100 labels the dev set has about 22 items per class and a Wilson 95% half-width of about 13 points at 0.9 (skeptic-evidence claim 17). With 150 labels and a 40-45% dev split, dev has about 32 per class: at 0.9 the Wilson interval is 0.75-0.96 (about +-10.7 points), so a lower bound >= 0.8 needs 31 of 32 correct, which is too strict. Pooling dev and test gives about 64 per class: interval 0.80-0.95 at 0.9, lower bound >= 0.8 needs about 58 of 64. So the gate is the point estimate >= 0.8 (as the cited source does) on pooled dev+test, and the CI is reported but informational.
- Judge gate: TPR and TNR point estimates >= 0.8 on pooled dev+test, Wilson CI reported alongside (informational), replacing rho^2 >= 0.4. Timing: about 150 balanced system outputs exist only after the walking skeleton (demo A is 47 not-done tickets away), so the judge-calibration hours fall after it and the PR gate stays deterministic until then. The recipe is one secondary source (Husain validate-evaluator skill via tessl.io): WEAK. Do not cite the ARES "150 datapoints" or "78%" figures; arXiv 2311.09476 abstract says only "a few hundred human annotations" (UNSUPPORTED).
- ADR-017 CHANGE: PR gate on deterministic metrics only until the judge is calibrated; about $1.4 per 60-question run (ARITH: $1.1 at Sonnet 5.5 prices plus 30% tokenizer inflation); offline evals per release; online sampling via Langfuse.
- ADR-018 KEEP Langfuse Cloud (Python SDK v5, OTel; Hobby 50k units per month, 30-day retention, langfuse.com/pricing 2026-12-13). First build step: fix tracing (tracing.py:24,41,55 call the v2 API while pyproject.toml:17 pins langfuse 5.1.0; E0-T8). Prompt registry via Langfuse prompt management, Git canonical; Hobby access UNCONFIRMED.

## Q5 Platform weight

Answer: flag, do not overturn binding choices. The weight is tickets and time, not money.
- 181 of 315 tickets (57%, overlapping loose grep) touch a heavy piece; extra cost is only about $5-35 per month (ESTIMATE) because Confluent Basic, BigQuery and Model Armor idle at $0.
- Kong ADR-011/012 KEEP (binding); DB-less single container trim (~10-15 tickets) is a scope question.
- Kafka ADR-013 KEEP (binding learning goal), sequenced after the walking skeleton; outbox-only or Pub/Sub variant (~40-50 tickets) is a scope question.
- ETL ADR-014 KEEP dbt plus bronze/silver/gold on BigQuery; dropping Dagster (~15-20 tickets, $5-20 per month) is a scope question. ADR-034 CHANGE (Q5 lighter variant): dbt tests as contracts plus one quarantine table, no quarantine UI; reconciliation later is coordinator judgement with no external source.
- Cells ADR-031/033 and multi-login ADR-032 KEEP: they rest on Keshav decision K-R4-1 (deep-dive 01 s1.2, 2026-11-02: two cells tested locally in compose, one region deployed). One region with cell-ready keys (~12-15 tickets, ESTIMATE) is a proposal and scope question 7. Cell count by grep is 92 loose versus about 15 core.
- Deletion ADR-029/030 (38 and 15 tickets cite them) CHANGE to Q5's lighter variant: keep the ledger, PG/BQ erasure and a simple proof row; drop the cross-system attestation report (~8 tickets, ESTIMATE). Deferring canary drill and ledger replay goes beyond Q5 and is coordinator judgement. Compliance-flavoured, so also a scope question.
- KEEP but re-scope into slices: ADR-019, 020, 021, 024, 028; ADR-022 and 026 later than the skeleton, 026 starting with 1-2 sources.
- Tenancy and auth ADR-002/003/004/010: KEEP and pull FORWARD. The security baseline is still broken on origin/main: X-User-Id auth (backend/src/auth/jwt.py:10), allUsers invoker (terraform/iam.tf:40,48), Cloud SQL public IPv4 (cloud_sql.tf:21,65). ADR-003 partitions CHANGE to defer (5 tickets): RLS plus tenant_id indexes first. No external source; coordinator judgement, backed by schema.sql:52 and the ticket count.
- ADR-001 keep the rule, refresh the doc. ADR-025 CUT as a live ADR once v3 replaces the v2 tickets (0 tickets cite it).

## Q6 Delivery

Answer: slow because of a serial spine, a platform-heavy plan, a flat per-ticket pipeline and a usage-limit gap.
- E0-T13 then E0-T14 gate 279 of 315 tickets; longest dependency chain is 31; 0 tickets are ready now (Q6 s2, recomputed by skeptic claims 18-19).
- 70% platform, spike or Terraform tickets, 24% AI features, 5% UI; no done ticket is an AI-feature ticket. 10 of 24 done are spikes.
- Median 9.5 agent spawns per ticket and 1.7 fix rounds, even for S tickets; 99 S, 216 M, 0 L.
- A 77 h usage-limit gap (weekly limit 11-23 to 11-26) inside an 8-day window; about 4.8 tickets per active day, so the remaining 291 tickets are about 61 build days at that pace.
- Recommend a walking skeleton / tracer bullet first. Cockburn: "A Walking Skeleton is a tiny implementation of the system that performs a small end-to-end function." Hunt and Thomas (artima.com/articles/tracer-bullets-and-prototypes): "one thin line of execution goes end to end." Shape Up ch. 11: "integrating vertically on one small piece of the project instead of chipping away at the horizontal layers." (Cockburn's own page returned 404; quote is from his LinkedIn post of 2026-01-19.)
- Skeleton: auth fixed, ingest one source, hybrid retrieve, Sonnet answer with citations, Langfuse trace, deterministic eval in CI, minimal UI. Then widen in parallel lanes: AI quality, platform learning (Kong, Kafka, ETL), compliance. Prefer fewer, larger tickets (M/L, about 5-8 acceptance criteria) and a lighter pipeline for S tickets.
- A minimal cited-answer demo needs 47 not-done tickets (74 with real ingest, 93 with UI because E8-T2/T4 depend on E13-T3/T4/T7). Remove the cells dependency from the UI path. Per-ticket token cost was not recorded.

## Q7 As-built

Answer: 24 merged PRs (#330-#353, 10 of them spikes), no open PRs; the code is still mostly the MVP.
- ADR implementation: yes 1, partial 10, no 28 (inventory.md).
- In flight (local worktrees only, none pushed): E0-T8 built, security review started, no verdicts; E0-T13 reviews PASS, one runner check left; E2-T5 no commits above main; E9-T1 blocked at fix loop 4 on quoted-key redaction (backend/src/pii/log_scrub.py:55-76). E12-T2, E12-T3 and E0-T15 are merged.
- Arch versus code gaps: security baseline (jwt.py:10, iam.tf:40,48, cloud_sql.tf:21,65); retrieval and data model (ivfflat on unpartitioned chunks, schema.sql:52; dense only, voyage-3, embeddings.py:11); tracing broken (tracing.py:24,41,55); architecture.md s13 is stale ("Nothing is built").

## Scope questions for Keshav

1. K4 labelling: accept the about 10-11 h recipe instead of 46-63 h?
2. Kafka: keep the full Confluent design or an outbox-first lighter variant (~40-50 tickets)?
3. ETL: proceed without Dagster (~15-20 tickets)?
4. Kong: DB-less single-container trim (~10-15 tickets)?
5. Deletion (compliance): accept Q5's lighter variant (ledger kept, simple proof row, no cross-system attestation), and optionally defer canary drill and ledger replay (coordinator judgement), for a demo with no real client data?
6. Confirm the demo is not an authorised firm and serves no real clients (the compliance floor rests on this).
7. Cells (Keshav decision K-R4-1): keep two local cells, or deploy one region with cell-ready keys and defer the local two-cell runtime?
8. Vertex AI as a second LLM route (optional, +10% regional price, needs K1; K-R4-1 says costed, not built): add it or not?

## Open gaps

- UNCONFIRMED: search_result block spec (required fields, per-request limits); fallback id sonnet-4-6 availability; strict tools versus citations; Sonnet 5.5 thinking-always-on latency; rate limits and per-region 5.5 availability on Bedrock/Vertex; Langfuse Hobby access to prompt management and judge, license of self-host; voyage-context-4 embedding-space compatibility; pg_textsearch GA date.
- WEAK: FCA "boundary unchanged" (secondary only); ESMA suitability wording and the "general-purpose AI" line; Digital Omnibus regulation number; Reg BI scope text; Husain labelling recipe (one secondary source); all paper numbers are from abstracts or search summaries (no methods read); vendor-only rerank and contextual-retrieval gains; 1SRC sufficient-context result.
- ESTIMATE: all Q5 costs and ticket savings (Cloud Run pricing page did not render); the Q4 per-item minutes; the $1.1 per eval run; re-embedding cost token assumption.
- UNSUPPORTED: ARES "150 datapoints" and "78% fewer annotations" (not cited).
- Method: doc pages were read through a small-model extractor; Q5 numbers were not rechecked by the skeptic; per-ticket build token cost is not recorded.
