# Production RAG evidence (C1-C3)
Read 2026-12-26/27. "Chrome" = page text read via Claude in Chrome. "WebFetch" = small-model extraction. "excerpt" = search-result text only, page not opened. Scale numbers are as published by the vendor or company. No AWS prices were collected.

## C1. Production RAG on AWS

### 1. Octus CreditAI (credit intelligence) - ECS Fargate + OpenSearch Serverless
URL https://aws.amazon.com/blogs/machine-learning/transforming-financial-analysis-with-creditai-on-amazon-bedrock-octuss-journey-with-aws/ - 10 Mar 2025 - Chrome
- Compute: "The web application, hosted on AWS Fargate". Also Lambda, MSK, Textract, Bedrock Knowledge Bases.
- Vector store: "Amazon OpenSearch Serverless emerged as the optimal solution"
- Scale: "over 10,000 companies from hundreds of thousands of proprietary intel articles"
- Changed: left Azure LLMs + Pinecone + EC2 GPUs. "monthly infrastructure costs are now 78.47% lower"; "99% uptime overall".

### 2. Hathr.AI (regulated, multi-tenant) - ECS Fargate + Lambda + S3 Vectors
URL https://aws.amazon.com/blogs/storage/how-hathr-ai-delivers-multi-tenant-agentic-rag-for-regulated-us-government-workloads-with-amazon-s3-vectors/ - dated "12 NOV 2026" - Chrome
- Compute: "Strands Agents on Amazon Elastic Container Service (Amazon ECS) with AWS Fargate"; ingestion on Step Functions + Lambda.
- Vector store: "gave each customer its own vector index" (S3 Vectors); chunk text stays in DocumentDB.
- Scale: "Thousands of organizations"; "sub-100 ms average query latency".
- Changed: from DocumentDB vector search; they had "quadrupled the instance sizes" first.

### 3. PDI Technologies PDIQ - ECS crawlers + Lambda + Aurora PostgreSQL
URL https://aws.amazon.com/blogs/machine-learning/how-pdi-built-an-enterprise-grade-rag-system-for-ai-applications-with-aws/ - 22 Jan 2026 - excerpt
- "executed as tasks by Amazon Elastic Container Service (Amazon ECS)"; "Amazon Aurora PostgreSQL-Compatible Edition - Stores vector embeddings."
- Measured: summary-prefixed chunks raised accuracy approval "from 60% to 79%". No corpus size seen.

### 4. Ring (Amazon subsidiary) - Lambda + Bedrock KB + OpenSearch Serverless
URL https://aws.amazon.com/blogs/machine-learning/how-ring-scales-global-customer-support-with-amazon-bedrock-knowledge-bases/ - 30 Mar 2026 - excerpt
- "Ring chose Amazon Bedrock Knowledge Bases and Lambda"; "uses Amazon OpenSearch Serverless as the vector store".
- Scale: "10 international Regions"; "content is updated approximately 200 times per week"; latency requirement "7-8 seconds".
- Locale isolation is a metadata filter; each daily content version is its own knowledge base, with rollback.

### 5. Peak Metrics (EKS case) - EKS + self-managed Elasticsearch
URL https://allcode.com/case-studies/peak-metrics-genai-rag-aws/ - 29 Sep 2026 - excerpt. Partner (consultancy) write-up of a 7-8 week proof of concept with a "v0" pipeline in production: weaker evidence.
- "Self-managed Elasticsearch runs on a dedicated Amazon EKS cluster"; Lambda consumers on Kinesis.
- "roughly 40GB of vector growth a day"; "target ingestion volume of 150 items per second".
- Changed: moved off managed hosts to "self-managed Elasticsearch on dedicated Amazon EKS clusters".

NOT FOUND: a company-written, named-customer RAG-on-EKS post with query-side scale. The EKS posts found from AWS (https://aws.amazon.com/blogs/storage/building-self-managed-rag-applications-with-amazon-eks-and-amazon-s3-vectors/, 6 Oct 2025) are reference architectures, not production systems.

## C2. Financial / multi-tenant: isolation, citations, weak answers

| System | Isolation / permissions | Citations | Refusal / weak answers |
|---|---|---|---|
| Octus | KB per client + AuthZ service | source attribution | Bedrock Guardrails |
| Hathr.AI | index per customer + IAM | not stated | tool-call cap; agent may re-search |
| Notion | permission metadata on every span | not stated in post | not stated |
| Morgan Stanley (marketing) | not stated | not stated | evals only |
| AWS pattern (not a customer) | filter for departments; KB per tenant for customers | not read | deny-by-default authz |

- Octus (URL above): "we implemented isolated knowledge bases (corresponding to vector databases) for each client data"; "AuthZ access management service - This service enforces granular access control"; answers carry "source attribution"; guardrails have "built-in capabilities for detecting hallucinations and assessing response relevance".
- Hathr.AI (URL above): "Tenant isolation doesn't rely on a metadata filter." Server picks the index "from the authenticated session". Metadata filter only narrows to the user's selected files.
- Notion, https://www.notion.com/blog/two-years-of-vector-search-at-notion - 19 Feb 2026 - Chrome. Spans stored "with metadata like the authors and permissions"; a permission-only change is a "PATCH command" (no re-embedding). Scale: "10x", "multi billion object workload", "p50 production query latency improved from 70-100ms to 50-70ms". Store is turbopuffer (not an AWS service); earlier pod-based DB, then serverless (May 2024), then turbopuffer.
- AWS Architecture Blog, https://aws.amazon.com/blogs/architecture/secure-multi-tenant-rag-with-amazon-bedrock-and-verified-permissions/ - 22 Jun 2026 - Chrome. Shared KB + metadata filter is "filter-level (logical) isolation, not IAM-enforced"; for separate customers "provision a dedicated knowledge base per tenant".
- Morgan Stanley (vendor marketing by OpenAI), https://openai.com/index/morgan-stanley/ - no date, read 2026-12-26 - WebFetch: "a corpus of 100,000 documents"; "over 98% of advisor teams actively use"; daily "regression suite of sample questions". Citations and refusal: not mentioned. Not AWS.
- Bloomberg research (not a product architecture), https://www.bloomberg.com/company/stories/bloomberg-responsible-ai-research-mitigating-risky-rags-genai-in-finance - excerpt via search summary (not verbatim, unverified): retrieval can make LLMs less safe even with safe documents (11 models, NAACL 2025).
- NOT FOUND: an engineering (non-marketing) post from a bank or asset manager that describes how weak answers are refused; Thomson Reuters and Salesforce posts not found/read.

## C3

### (a) Application-side quote/citation check vs grounding/entailment model
NOT FOUND: no measured head-to-head on one dataset.
Related:
- Bedrock contextual grounding check, https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html - no date, read 2026-12-26 - WebFetch. It is a score + threshold, "Any new information introduced in the response will be considered un-grounded." Limits: "100,000 characters for grounding source, 1,000 characters for query, and 5,000 characters for response." Classic tier (default) "does not support conversational use cases". No accuracy figure published on that page.
- LettuceDetect (trained detector), https://arxiv.org/html/2502.17125v1 - Feb 2025 - excerpt: large model "overall F1 score of 79.22%" example-level on RAGTruth vs GPT-4 63.4%, Luna 65.4% (authors' own figures; span-level F1 58.93%). No string-match baseline.

### (b) Hybrid + rerank vs dense only
Measured. Anthropic, https://www.anthropic.com/news/contextual-retrieval - 19 Sep 2024 (over 2 years old) - WebFetch. Metric: 1 minus recall@20; domains "codebases, fiction, ArXiv papers, Science Papers"; embeddings Gemini Text 004 for headline averages.
- baseline 5.7% failure
- contextual embeddings 3.7% (-35%)
- + contextual BM25 2.9% (-49%)
- + reranking 1.9% (-67%)
Caveat: every improved arm uses contextual (LLM-prefixed) chunks. Plain BM25 + dense without that, and rerank alone, were not given in the extract. No financial-filings dataset.

### (c) Filtered vector search returning too few rows in a shared index
pgvector README, https://raw.githubusercontent.com/pgvector/pgvector/master/README.md - no date, read 2026-12-26 - Chrome. It now documents version 1.0.0.
- "sharing an approximate index between tenants means vectors from one tenant can affect recall (and speed)"
- Fix for tenants: "use list partitioning or separate tables."
- "pgvector 1.0 enables iterative index scans by default for HNSW." Before 1.0: "enable iterative index scans" (`SET hnsw.iterative_scan = strict_order;`). Check the version the managed Postgres actually ships; NOT CHECKED for RDS/Aurora.
- Results still capped by "hnsw.max_scan_tuples" (default 20,000) and work_mem multiplier; hnsw.ef_search default 40.
- Selective filters: index the filter column ("fast, exact nearest neighbor search"); few values: partial index; many: partitioning.
- 1.0 regression risk: distance-filter queries need a materialized CTE.
Other fixes seen: per-tenant index (Hathr, S3 Vectors); S3 Vectors "metadata pre-filtering" which "can improve recall for selective queries" (Hathr post).
No measured recall numbers with a dataset: NOT FOUND.

### (d) Clarify or second retrieval before refusing
No measured second-retrieval-vs-refusal comparison: NOT FOUND.
- Google Research, https://research.google/blog/deeper-insights-into-retrieval-augmented-generation-the-role-of-sufficient-context/ - 14 May 2025 - WebFetch. Datasets FreshQA, HotPotQA, MuSiQue. Autorater "at least 93%" on sufficient context; Gemma wrong answers 10.2% with no context vs up to 66.1% with insufficient context; selective generation gain "up to 10%". Advises to "retrieve more context or re-rank".
- PassiveQA (answer/ask/abstain), https://arxiv.org/pdf/2604.04565 - 2026 - search summary only, not verbatim, UNVERIFIED: three RAG architectures plateau at 34-38% decision accuracy vs 26.7% standard RAG; training lifts abstain recall 13.3% to 58.1%.
- Practice, not measurement: Hathr's agent "can rephrase and search again before it answers", with a capped number of searches per turn.

## Gaps
- Chrome worked. browser_batch was refused to this worker ("may not use mcp__claude-in-chrome__browser_batch"); single calls used instead. Exa hit its free rate limit after one search; WebSearch used.
- Excerpt-only items (PDI, Ring, Peak Metrics, LettuceDetect, Bloomberg, PassiveQA) should be opened before they carry a decision.
- Octus page read truncated at 30k of 34k characters; Hathr at 15k of 17k; Verified Permissions post at 8.5k of 41k.
