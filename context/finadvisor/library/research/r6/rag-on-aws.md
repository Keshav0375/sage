# RAG designs on AWS, compared with FinAdvisor

Read dates: 2026-12-26 and 2026-12-27. Prices are us-east-1 unless the line says otherwise.

## 1. Answer first

- No single AWS RAG design wins. Compute and store are separate choices.
- FinAdvisor is D3 (ECS Fargate) plus D6 (Postgres pgvector with RLS). Keep it.
- Of the named systems found on AWS that state their query-side compute, three run it on ECS Fargate (Octus, Hathr, UMass) and one on Lambda (Ring). PDI states only its ingest compute. The one named EKS case (Peak Metrics, a consultancy write-up) runs its search store on EKS. This is a small sample of blog posts; it says nothing about how common EKS is.
- Stronger than the shared-store designs read (Ring's locale filter, PDI's app-layer check, the Verified Permissions filter pattern): the database enforces the filter. Weaker than per-tenant resources (Octus, Hathr, UMass). No read post describes a per-sentence quote check.
- Weaker: shared HNSW index, no BM25, no physical silo, a real quote does not prove the claim.
- Do first: C1, the per-tenant filtered-recall test. It costs about $0 a month.

## 2. Comparison

D3 and D4 are compute choices. D5, D6 and D7 are store choices. They combine.

### 2a. How each design works

| Design | Request path | Ingest path | Compute | Vector store | Tenant isolation | Streaming |
|---|---|---|---|---|---|---|
| D1 Managed Knowledge Bases | app -> Retrieve with metadata filter (RetrieveAndGenerate on self-managed only) | S3 or connectors -> ingestion job | managed; app compute your choice | managed, or your own (OpenSearch, Aurora, S3 Vectors, others) | silo, bridge or pool | managed KB: AgenticRetrieveStream |
| D2 Serverless | API Gateway or AppSync -> Lambda / Step Functions -> model | Step Functions + Lambda | Lambda | any | not stated | yes; Python needs a custom runtime or Web Adapter |
| D3 ECS Fargate | ALB -> containers -> model | run tasks or workers | Fargate | any | your code, or one account per tenant (UMass) | server framework does it |
| D4 EKS | web on EKS -> embed -> search -> model server on EKS | Ray batch job on EKS | EKS, sample has GPU node | any (sample: S3 Vectors) | not stated | not stated |
| D5 OpenSearch hybrid | API Gateway -> agent -> hybrid search tool -> model | not stated in post read | serverless / AgentCore | OpenSearch (keyword + vector) | not stated in post read | not stated |
| D6 Postgres pgvector + RLS | app -> one SQL statement under RLS -> model | app writes chunks in a transaction | any | RDS or Aurora PostgreSQL | row-level security | not a store function |
| D7 S3 Vectors | agent on Fargate -> query tenant index -> fetch text -> model | Step Functions + Lambda -> index per customer | any | S3 Vectors (vector + BM25 since 2026-11) | index per tenant | not stated |

### 2b. Limits, cost, fit

"Fixed cost" is what bills with no traffic. Model cost is excluded. All cost figures are ESTIMATE. Arithmetic is under the table.

| Design | Scaling limit | Fixed monthly, low load | Operations work | Good fit | Real system | Source, date |
|---|---|---|---|---|---|---|
| D1 | 100 KBs per account, 5 ingest jobs per account (2024 blog) | managed: storage only, $5.00 at 1 GB [K]. Self-managed: cost of its store | low | many documents, little custom retrieval | Ring, Octus (both self-managed KB) | [1] 2024-12-16, [2] 2026-06 |
| D2 | API Gateway 29 s default for non-streaming | $0 compute [L] | low | spiky, short jobs | Ring (Lambda) | [3] 2025-09-04 |
| D3 | task count and quotas; not stated | $34.45 (one small task + ALB) [F] | medium: image, service, scaling rules | steady API with long streams | Octus, Hathr, UMass; PDI crawlers (ingest only) | [4] 2026-12-07 |
| D4 | cluster; not stated | $107.45 (D3 + control plane) [E] | high: cluster upgrades, plugins, model server | own GPU models, Ray batch, open source stack | none for this shape. Peak Metrics (consultancy) runs Elasticsearch on EKS; its RAG chat is listed as next | [5] 2025-10-06 |
| D5 | not stated | classic: $350.40 with redundancy, $175.20 without. NextGen: $0 compute [O] | low on serverless | exact-term plus semantic search | Octus | [6] 2026-04-06 |
| D6 | one database; memory for HNSW | $105.67 RDS Multi-AZ [P]. Aurora 0.5 ACU, one instance with no standby, $43.80, paused $0 [A] | medium: size, upgrades, backups, index tuning | joins, transactions, as-of dates, RLS | PDI (Aurora PostgreSQL; pgvector and RLS not stated) | [7] no date |
| D7 | 2 billion vectors per index, 10,000 indexes per bucket | $0 compute; storage $0.06 per GB-month [S] | very low: nothing to size | many tenants, high churn | Hathr | [8] 2026-11-12 |

Note, GraphRAG on Neptune (not one of the seven). Generally available in Knowledge Bases since 2025-03-07 [9]. It searches vectors first, then walks the graph. Smallest provisioned graph is 16 m-NCU [10]. About $350.40 a month [G]. Neptune Graph Sessions (2026-11) scale to zero [10]; whether Knowledge Bases GraphRAG can use them is UNCONFIRMED. No named production system was opened.

### Arithmetic

- [K] 1 GB x $5.00 per GB-month = $5.00, plus $1.00 per 1,000 retrieval calls. https://aws.amazon.com/bedrock/pricing/ . Price extracted by a small model, region not confirmed. Read 2026-12-27. The 1 GB size is an assumption.
- [L] Lambda bills per use, so no idle compute. Streaming bills the full function duration. https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html , read 2026-12-27. VPC, NAT and store costs are not included.
- [F] Example size 0.5 vCPU, 1 GB, x86: 730 x (0.5 x 0.04048 + 1 x 0.004445) = $18.02. ALB base: 730 x 0.0225 = $16.43. Total $34.45. https://aws.amazon.com/fargate/pricing/ and https://aws.amazon.com/elasticloadbalancing/pricing/ (ALB from a worked example), us-east-1, read 2026-12-27. LCUs, IP addresses and NAT are excluded. FinAdvisor's own L1 lines are higher: Fargate $59.25, ALB $19.35 (02 section 2.5).
- [E] 730 x 0.10 = $73.00 control plane (standard support), https://aws.amazon.com/eks/pricing/ , region not confirmed per line, read 2026-12-27 (from P1-prices-freeplan.md). Plus $34.45 = $107.45.
- [O] $0.24 per OCU-hour (price extracted by a small model, region not confirmed). 2 x 730 x 0.24 = $350.40. 1 x 730 x 0.24 = $175.20. The 2024-12-16 blog [1] gives the minimum: 2 OCUs with redundancy, 1 without. NextGen scales to 0 OCU after 10 idle minutes; first request then takes 10 to 30 s. Storage is extra. https://aws.amazon.com/opensearch-service/pricing/ , read 2026-12-27.
- [P] RDS Multi-AZ t4g.medium 730 x 0.129 = $94.17, storage 50 GB x 0.23 = $11.50, total $105.67. From decision-v3.2 section 4 (RDS prices published 2026-12-18), us-east-1. Pricing page https://aws.amazon.com/rds/postgresql/pricing/ confirms both rates (read 2026-12-27).
- [A] 0.5 x 730 x 0.12 = $43.80. Storage extra. https://aws.amazon.com/rds/aurora/pricing/ . Price extracted by a small model, us-east-1 as reported. Read 2026-12-27.
- [S] $0.06 per GB-month, plus PUT $0.20 per GB and $2.50 per million queries plus data processed. https://aws.amazon.com/s3/pricing/ (US East N. Virginia), price extracted by a small model. Read 2026-12-27.
- [G] 7.68 / 256 = $0.03 per m-NCU-hour. 16 x 0.03 x 730 = $350.40. https://aws.amazon.com/neptune/pricing/ , price extracted by a small model, region not stated. The GA post [9] says its example costs about $0.48 an hour, which equals 16 x 0.03. Read 2026-12-27.

## 3. How production systems isolate tenants, cite and refuse

| System | Isolation | Citations | Weak answers |
|---|---|---|---|
| Octus (ECS Fargate, 2025-03-10) [11] | a knowledge base per client, plus an authorization service | source attribution | Bedrock Guardrails |
| Hathr (ECS Fargate, 2026-11-12) [8] | an index per customer; the server picks it from the session, not a filter | not stated | no refusal rule stated; a per-turn search cap stops loops; the agent may search again |
| Notion (2026-02-19) [12], store is not an AWS service | permission metadata on every span | not stated | not stated |
| Ring (Lambda, 2026-03-30) [13] | locale metadata filter. This separates content, not customers | not stated | no refusal rule stated; daily LLM-judge run before promotion |
| AWS Verified Permissions pattern (2026-06-22) [14], not a customer | a shared KB plus filter is logical isolation only. For separate customers: a dedicated KB per tenant | not stated | Guardrails contextual grounding check blocks or modifies the response |

- Morgan Stanley [15] is vendor marketing only. It says nothing about citations or refusal.
- No bank engineering post about refusals was found.
- Ring detail: Step Functions builds a new knowledge base version each day, evaluates it, and promotes the best one. Rollback goes back up to 30 days. Each query uses an equals filter on contentLocale. Cost: the post states 21% lower cost for each added locale. No absolute cost is stated.
- PDI [16] (2026-01-22): the change was a document summary put in front of every chunk (70% content, 10% overlap, 20% summary tokens). The post reports the accuracy approval rate rising "from 60% to 79%". This is internal testing, with no corpus or sample size stated. PDI checks group permissions in the application. It lists hybrid search as future work.

## 4. FinAdvisor against them

As good or better:

- RLS with FORCE, tested by a leak matrix, is enforced by the database. A metadata filter must be added by the application on each query. RLS also covers tier and jurisdiction. It is still logical isolation in one shared database, because the application sets the tenant setting.
- Hybrid RRF plus rerank goes beyond most named systems read: Octus uses hybrid search and lists reranking as future work; PDI lists hybrid retrieval as future work; the Ring and Hathr posts describe neither. Anthropic measured a gain from both, on contextual chunks.
- No read post describes a per-sentence quote and number check before release. Octus and the Verified Permissions pattern use Bedrock Guardrails checks that look at whether the answer follows from the sources; the quote check does not (weakness 4).
- The sufficient=false path matches the sufficient-context research [17]. The score gate measures relevance, which that post says is not enough on its own. The gate thresholds still have to be fitted again (12.11).
- Embedding generations with an active pointer are the same idea as Ring's versioned knowledge bases with rollback.
- Python SSE on a container needs no custom runtime or Web Adapter. Lambda bills each invocation for the full stream duration; a task serves many streams at once but bills all month, so at very low load Lambda is cheaper.

Weaker:

1. One shared HNSW index. The pgvector README says neighbours can affect recall and speed [18].
2. No physical isolation for a customer who requires it. ADR-002 names a silo through tenants.shard_id, but the v3 tenants table (05) has no such column, so the seam is not built.
3. The keyword leg is `ts_rank` with the `simple` config: not BM25, no stemming. OpenSearch and now S3 Vectors have BM25.
4. A real quote does not prove the sentence follows from it.
5. A gate failure refuses at once, with no second try.
6. There is a fixed-size database to operate. S3 Vectors has nothing to size.

Version fact: RDS PostgreSQL 17.12 ships pgvector 0.8.6 (17.10 and 17.11: 0.8.2) [19]. It is not 1.0. Iterative scan is therefore not on by default, and the design's `SET LOCAL hnsw.iterative_scan` is needed. Iterative scan exists since 0.8.0.

## 5. Changes the evidence supports (ranked)

| Id | Change | Evidence | Cost to FinAdvisor | Confidence |
|---|---|---|---|---|
| C1 | Per-tenant filtered-recall test: HNSW + RLS against an exact scan for each firm (smallest tenant, strictest tier, past as_of). Make the partition trigger "recall or p95 miss for any tenant", next to the chunk count. Run it on a build with about 30% superseded rows (05-1). Fix order: iterative scan (already set), partial index on current rows, exact scan for small tenants, LIST partitions | pgvector README [18]; practitioner result in ADR-003 | one eval job and its test, about $0 a month | high |
| C2 | Write down a silo option for a customer who needs hard isolation: own RDS and KMS key. The v3 tenants table has no shard_id column, so it must be added first. ADR-002 already names the trigger (CMEK or performance isolation, "real firm data", or more than 50 tenants) and the move (silo); what is missing is the design and its cost | Verified Permissions post [14], Octus [11], Hathr [8] | 0 now. Per silo at L1, DB lines only: 94.17 + 11.50 = $105.67 a month (ESTIMATE, 02 section 2.5), plus a KMS key $1, backup storage above the free allowance ($0.095 per GB-month), T4g CPU credits above baseline ($0.075 per vCPU-hour) and alarms. Also needed: a shard_id column and connection routing, a copy of the PUBLIC corpus with every publish and erasure sent to it, and a migration run per silo. Compute, Valkey and S3 stay shared. The figure sizes one silo like the whole L1 database, so a smaller class may do (not priced). | high for the principle |
| C3 | Report "quote is real but the sentence is not supported" as its own offline failure class. Judge with luna or the calibrated judge through Kong. 13 already blocks a release on faithfulness >= 0.90 and citation accuracy >= 0.95 (13.6) and has offline NLI/AutoAIS (report only) and a sampled online judge. New: only the separate failure class and its own threshold | Bedrock grounding check [20] exists but is a second model provider outside Kong, which breaks the fixed choices. No head-to-head found | ESTIMATE per 400-answer run, assuming 3,000 input and 300 output tokens per judged answer: luna 400 x (3,000 x 0.10 + 300 x 0.50) / 1M = $0.18; sol 400 x (3,000 x 2.00 + 300 x 10.00) / 1M = $3.60 (rates from 12.3); terra (the judge if luna does not clear 0.8 / 0.8) 400 x (3,000 x 1.00 + 300 x 5.00) / 1M = $1.80. The sol figure leaves out reasoning tokens | medium |
| C4 | Test a language-aware text search config (English, German, French) against `simple` in arm A1. Keep the contextual-prefix arm A3 (already in the ladder) as the next candidate. Adopt only on a win | No direct evidence. Anthropic [21] and PDI [16] measure added chunk context, not stemming (at most they bear on arm A3, and Anthropic saw very limited gains from generic document summaries). AWS says a language-specific analyzer in S3 Vectors gives more accurate matching (vendor claim, no numbers) [8] | rebuild a generated column (needs a language per row), choose a language for each question so both sides use the same config, and one eval run; no new service | low: test only |
| C5 | Test ONE extra retrieval on a gate refusal only, as a flagged eval arm (the AGENTIC_FOLLOWUP idea). It needs a changed query (luna rewrite) or other candidates (rerank 16-30) | Google advice to retrieve more or re-rank [17]; Hathr lets its agent search again on any turn, not only on refusal [8]. No measured gain | per gate refusal. No-rewrite form: rerank candidates 16-30, $0.000975, about 250 ms p50. Rewrite form: a luna rewrite (not estimated) plus embed, SQL and rerank, 420 ms p50 plus the rewrite. A retry after sufficient=false would also pay a second terra call (input about $0.0044) | low: test, do not adopt |

## 6. What not to change, and why

- No move to Bedrock Knowledge Bases. Even with Aurora PostgreSQL as its store, a Retrieve call would not set app.tenant_id per request (inference), so RLS, as_of and transactional publish would be lost or rebuilt, and quotes and the gate would still be ours.
- OpenSearch or S3 Vectors only when corpus or tenant count outgrows Postgres. S3 Vectors is the most interesting later option, but its filters are not RLS.
- No GraphRAG. There is no evidence of need here.
- No agent loop by default.
- No Lambda. Turn length does not rule it out (full answer target p95 < 8 s, longest turn assumed about 30 s for deploy drain, hard deadline 60 s; Lambda allows 15 minutes). The reason is fit: Kong runs beside the api and worker in one task (ADR-040), and Python streaming on Lambda needs a custom runtime or the Web Adapter. Lambda would save idle compute.
- No EKS. The AWS EKS reference post names its fit: teams experienced with or wanting open source frameworks, tuning and scaling control, gaps in managed services, or multi-cloud and on-premises. FinAdvisor hosts no model, runs no Ray batch and targets AWS only. The sample here is small and mostly published by AWS: it shows ECS is a normal production choice for RAG, not that EKS is rare or worse.

## 7. Gaps and method

- Method: three earlier evidence files (rag-evidence-*.md), P1-prices-freeplan.md, the design deep-dives, plus this step's reads through the AWS docs tools and Chrome (PDI, Ring, GraphRAG GA post).
- PDI: only its crawlers run on ECS. Chunking and embedding run on Lambda, the store is Aurora Serverless, and the post calls the design serverless. Query-side compute is not stated. So PDI is a weak example of "ECS for RAG".
- C4 has no direct evidence for a language-aware config.
- Peak Metrics, LettuceDetect and similar excerpt-only items were not opened.
- Not found: Knowledge Bases request-rate quotas, a redundant OCU minimum for NextGen, a RAG-specific Prescriptive Guidance isolation page, measured recall numbers for filtered pgvector, a second-retrieval-against-refusal measurement.
- Several prices were extracted by a small model and are marked. Check them on the pricing page before any spend decision.
- Most AWS blog and vendor claims are self-reported.

## Skeptic

Checked by researcher:skeptic, agent abbef45c1212ae42c, 2026-12-27. Report: rag-skeptic.md. Verdict on the draft: not met (45 claims: 19 OK, 7 wrong, 2 unsupported, 17 weak; 11 blocking). All 26 corrections were applied after that check. The skeptic has not re-read the corrected file. Not checked: the prices marked as unconfirmed, and the Fargate, ALB and EKS rates (arithmetic only).

## 8. Sources

| # | Source | Date |
|---|---|---|
| 1 | https://aws.amazon.com/blogs/machine-learning/multi-tenant-rag-with-amazon-bedrock-knowledge-bases/ | 2024-12-16 |
| 2 | https://aws.amazon.com/about-aws/whats-new/2026/06/amazon-bedrock-managed-knowledge-base/ and https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_RetrieveAndGenerateStream.html | 2026-06; no date, read 2026-12-27 |
| 3 | https://aws.amazon.com/blogs/compute/serverless-generative-ai-architectural-patterns/ and https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html | 2025-09-04; no date |
| 4 | https://aws.amazon.com/blogs/publicsector/how-umass-amherst-built-campusgenai-on-aws-for-higher-education/ | 2026-12-07 |
| 5 | https://aws.amazon.com/blogs/storage/building-self-managed-rag-applications-with-amazon-eks-and-amazon-s3-vectors/ and https://allcode.com/case-studies/peak-metrics-genai-rag-aws/ (excerpt only) | 2025-10-06; 2026-09-29 |
| 6 | https://aws.amazon.com/blogs/machine-learning/building-intelligent-search-with-amazon-bedrock-and-amazon-opensearch-for-hybrid-rag-solutions/ and https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-scale-to-zero.html | 2026-04-06; no date |
| 7 | https://aws.amazon.com/blogs/machine-learning/design-responsible-ai-controls-for-amazon-aurora-postgresql/ (search excerpt) | no date, read 2026-12-26 |
| 8 | https://aws.amazon.com/blogs/storage/how-hathr-ai-delivers-multi-tenant-agentic-rag-for-regulated-us-government-workloads-with-amazon-s3-vectors/ ; limits https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-limitations.html ; hybrid https://aws.amazon.com/about-aws/whats-new/2026/11/s3-vectors-hybrid-search/ | 2026-11-12; no date; 2026-11 |
| 9 | https://aws.amazon.com/blogs/machine-learning/announcing-general-availability-of-amazon-bedrock-knowledge-bases-graphrag-with-amazon-neptune-analytics/ | 2025-03-07 |
| 10 | https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-neptune-graph-sessions-generally-available/ | 2026-11 |
| 11 | https://aws.amazon.com/blogs/machine-learning/transforming-financial-analysis-with-creditai-on-amazon-bedrock-octuss-journey-with-aws/ | 2025-03-10 |
| 12 | https://www.notion.com/blog/two-years-of-vector-search-at-notion | 2026-02-19 |
| 13 | https://aws.amazon.com/blogs/machine-learning/how-ring-scales-global-customer-support-with-amazon-bedrock-knowledge-bases/ | 2026-03-30 |
| 14 | https://aws.amazon.com/blogs/architecture/secure-multi-tenant-rag-with-amazon-bedrock-and-verified-permissions/ | 2026-06-22 |
| 15 | https://openai.com/index/morgan-stanley/ (marketing) | no date, read 2026-12-26 |
| 16 | https://aws.amazon.com/blogs/machine-learning/how-pdi-built-an-enterprise-grade-rag-system-for-ai-applications-with-aws/ | 2026-01-22 |
| 17 | https://research.google/blog/deeper-insights-into-retrieval-augmented-generation-the-role-of-sufficient-context/ | 2025-05-14 |
| 18 | https://raw.githubusercontent.com/pgvector/pgvector/master/README.md | no date, read 2026-12-26 |
| 19 | https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html | no date, read 2026-12-27 |
| 20 | https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html | no date, read 2026-12-26 |
| 21 | https://www.anthropic.com/news/contextual-retrieval | 2024-09-19 |
| 22 | https://aws.amazon.com/kms/pricing/ | no date, read 2026-12-27 |
| 23 | https://aws.amazon.com/rds/postgresql/pricing/ | no date, read 2026-12-27 |

Design files used: arch/deep-dive 12, 05-1, 07, 02, 13 and arch/decision-logs.md (ADR-002, ADR-003).
