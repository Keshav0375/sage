# RAG design references on AWS (B1-B7) and tenant isolation
Read date 2026-12-26/27. Pages read via Claude in Chrome unless marked "AWS docs search chunk".

## B1 Managed Bedrock Knowledge Bases
"Multi-tenant RAG with Amazon Bedrock Knowledge Bases", https://aws.amazon.com/blogs/machine-learning/multi-tenant-rag-with-amazon-bedrock-knowledge-bases/ (16 Dec 2024, older than 2 years). Via Chrome.
- Request path: client app -> Bedrock Retrieve / RetrieveAndGenerate with metadata filter. Ingest: S3 -> KB ingestion job (explicit trigger). Compute: managed (client app compute not stated). Vector store: OpenSearch Serverless (also "can be extended" to S3 Vectors, managed OpenSearch). Streaming: not stated.
- Tenant isolation: silo (KB+collection per tenant), bridge (KB per tenant, index per tenant), pool (one KB, metadata filter).
- Quote: "a maximum of 100 knowledge bases are supported in each AWS account"
- Quote (quotas): "maximum one concurrent job per KB, five per account", "job size (100 GB per job)"
- Quote (pool): "doesn't offer performance isolation at the vector store level"
- Cost: not stated (only: OCU minimum "2 OCUs" with redundancy, "1 OCU" without; scale-to-zero mentioned). Ops: IaC per tenant in silo. Good fit: pool for many small tenants; silo "for your largest tenants".

"Not stated" below means not seen in the part of the page read; most pages were cut by the text limit.
No monthly cost figure was seen in any text read for B1-B7. No price arithmetic is given.

## B2 Serverless (API Gateway/AppSync, Lambda, Step Functions)
"Serverless generative AI architectural patterns - Part 1", https://aws.amazon.com/blogs/compute/serverless-generative-ai-architectural-patterns/ (04 Sep 2025). Via Chrome.
- A generic gen-AI pattern set, not a RAG-specific design.
- Request: API Gateway or AppSync (REST, GraphQL, WebSocket) -> Lambda / Step Functions -> Bedrock. Ingest: not stated (Part 2 covers batch). Compute: serverless. Vector store: "Amazon Kendra, Amazon OpenSearch Serverless, and ... Aurora PostgreSQL" with pgvector. Tenant isolation: not stated. Cost, ops detail, good fit beyond "real-time generative AI applications": not stated.
- Streaming: yes (API Gateway WebSocket, AppSync, Lambda response streaming).
- Limit quotes: "the response must be generated within 29 seconds to meet the default integration timeout"; "You can extend this default limit to 5 minutes for REST APIs"; "Each request-response cycle must complete within 29 seconds" (WebSocket); "AppSync integration timeout is set to 30 seconds by default and can't be extended".
- Ingest example with Step Functions: see B7 (Lambda/Step Functions pipeline).

## B3 Containers on ECS/Fargate
"How UMass Amherst built campusGenAI on AWS for higher education", https://aws.amazon.com/blogs/publicsector/how-umass-amherst-built-campusgenai-on-aws-for-higher-education/ (07 Dec 2026). Via Chrome.
- Request: Route 53, WAF, ALB -> ECS on Fargate (private subnet; LibreChat, RAG, admin services) -> Bedrock. Ingest: not stated. Vector store: "Amazon Relational Database Service (Amazon RDS) stores embeddings" (engine not stated). Others: DocumentDB, EFS, ElastiCache, S3.
- Tenant isolation: silo per institution. Quote: "each subscribing institution's deployment is provisioned in a separate AWS account"
- Streaming: not stated. Scale quote: "By October 2026, more than 9,000 users had logged in". Cost: not stated (cost-recovery pricing only). Ops: CodePipeline/CodeBuild; "without managing the underlying server fleet". Fit: multi-model chat platform for institutions.

## B4 Containers on EKS
"Building self-managed RAG applications with Amazon EKS and Amazon S3 Vectors", https://aws.amazon.com/blogs/storage/building-self-managed-rag-applications-with-amazon-eks-and-amazon-s3-vectors/ (06 Oct 2025). Via Chrome.
- Request: web frontend on EKS -> LangChain embeds query -> S3 Vectors search -> Hugging Face TGI inference on EKS. Ingest: S3 -> one-time Ray batch job on EKS (chunk, embed) -> S3 Vectors. Compute: EKS, sample eksctl config has m5.xlarge x2 and g4dn.xlarge x1. Vector store: S3 Vectors.
- Tenant isolation: not stated. Streaming: not stated. Cost: not stated.
- Scale quote: "elastically scale from zero to tens of millions of vector embeddings within a single vector index"
- Fit quote: "particularly valuable for customers who: Are deeply experienced with or want to use open source frameworks"; also fine-tuning, gaps in managed services, multi-cloud/on-prem. Ops: you run cluster, GPU plugin, Ray, model server.
- Quote on alternative: "managed RAG solutions such as Amazon Bedrock Knowledge Bases streamline deployment and reduce operational overhead"

## B5 OpenSearch hybrid search
"Building Intelligent Search with Amazon Bedrock and Amazon OpenSearch for hybrid RAG solutions", https://aws.amazon.com/blogs/machine-learning/building-intelligent-search-with-amazon-bedrock-and-amazon-opensearch-for-hybrid-rag-solutions/ (06 Apr 2026). Via Chrome.
- Request: client -> API Gateway -> Bedrock AgentCore (Strands agent) -> hybrid search tool on OpenSearch Serverless -> Bedrock, with Guardrails. Ingest: not seen. Compute: serverless/AgentCore. Vector store: OpenSearch Serverless.
- Tenant isolation, streaming, scale, cost, ops: not stated.
- Fit quote: "where semantic search alone isn't enough" is the section theme: "This limitation arises because semantic search prioritizes conceptual similarity over exact attribute matching."

## B6 Postgres pgvector with row-level security
Primary: "Design responsible AI controls for Amazon Aurora PostgreSQL", https://aws.amazon.com/blogs/machine-learning/design-responsible-ai-controls-for-amazon-aurora-postgresql/ (date not seen; AWS docs search chunk, read 2026-12-26).
- Vector store: Aurora PostgreSQL pgvector, HNSW; embeddings via Aurora ML calling Bedrock Titan v2 from SQL.
- Tenant isolation quote: "Enforce tenant isolation with Row-Level Security so that vector search results are scoped to the current tenant before data leaves the database". SQL uses ENABLE and FORCE ROW LEVEL SECURITY, a non-owner role, policy on current_setting('app.current_tenant', true).
- Request path, ingest path, compute, streaming, scale, cost: not stated in chunk.
Secondary: "Running pgvector in production on Amazon Aurora PostgreSQL", https://aws.amazon.com/blogs/database/running-pgvector-in-production-on-amazon-aurora-postgresql/ (date not seen; chunk only, page body NOT read). Quote: "This post covers the self-managed path, where you are responsible for the vector store and retrieval pipeline." Uses a multi-tenant document-store schema; covers HNSW/IVFFlat, quantization, partitioning, churn.

## B7 S3 Vectors (GraphRAG/Neptune not researched)
"How Hathr.AI delivers multi-tenant agentic RAG ... with Amazon S3 Vectors", https://aws.amazon.com/blogs/storage/how-hathr-ai-delivers-multi-tenant-agentic-rag-for-regulated-us-government-workloads-with-amazon-s3-vectors/ (12 Nov 2026). Via Chrome.
- Request: Strands agent on ECS Fargate -> Bedrock; search tool queries the tenant's S3 Vectors index, loads chunk text from DocumentDB. Ingest: Step Functions + Lambda (parse, chunk, Bedrock embed) -> DocumentDB + per-customer index. Delete: DeleteVectors / DeleteIndex.
- Isolation quote: "Tenant isolation doesn't rely on a metadata filter. Each customer's vectors live in their own index, and Hathr.AI's server picks that index from the authenticated session"
- Streaming: not stated. Scale/performance quote: "zero failed requests at sub-100 ms average latency"
- Limits quotes: "Each index holds up to 2 billion vectors, each vector bucket holds up to 10,000 indexes"; "up to 2,500 vectors inserted or deleted per second" per index.
- Lock-in quote: "Dimension, distance metric, non-filterable metadata keys, and encryption can't change after creation"
- Ops quote: "no instances to size and no index rebuilds to schedule". Cost: not stated. Fit: high-churn, multi-tenant, immediate delete.

## Tenant isolation guidance
- Silo / pool / bridge for RAG: the B1 blog (16 Dec 2024). Silo = separate stack per tenant; pool = shared, filtered; bridge = KB and index per tenant, shared collection. Quote (pool): "Because tenant data isn't physically segregated, it's crucial that the query client be able to filter results for a single tenant." Quote: "separating the tenant filtering logic from the client invocation to make it inaccessible to developers."
- Where to enforce, "Secure multi-tenant RAG with Amazon Bedrock and Verified Permissions", https://aws.amazon.com/blogs/architecture/secure-multi-tenant-rag-with-amazon-bedrock-and-verified-permissions/ (date not seen; search chunk): "This pattern provides filter-level (logical) isolation, not IAM-enforced (infrastructure) isolation." and "For cross-tenant isolation where a compliance boundary is required between separate customers or organizations, provision a dedicated knowledge base per tenant with IAM-enforced resource boundaries."
- Server-side tenant selection: B7 quote above; in database: B6 RLS quote.
- Tenant context from token, https://aws.amazon.com/blogs/architecture/build-a-multi-tenant-configuration-system-with-tagged-storage-patterns/ (date not seen; chunk; not RAG-specific): "tenantId is extracted from validated JWT token, never from request parameters"
- AWS Prescriptive Guidance page specific to RAG silo/pool/bridge: NOT FOUND in the searches run.

## Method and gaps
- Stopped browsing when mcp__claude-in-chrome__javascript_tool was refused (role restriction). browser_batch was also refused earlier (I continued with single calls then).
- 6 page bodies read in Chrome (B1, B2, B3, B4, B5, B7); B6 and two isolation sources are search chunks only.
- NOT FOUND / not done: GraphRAG with Neptune; monthly cost for any design; RAG-specific Prescriptive Guidance isolation page.
