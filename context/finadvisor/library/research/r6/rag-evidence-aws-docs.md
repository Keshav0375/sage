EVIDENCE: AWS RAG design facts, us-east-1. Read 2026-12-27. Pages show no date unless noted.
Source: AWS docs MCP (search chunks / page reads). Chrome: only navigate/get_page_text allowed for this role.

## A1 Bedrock Knowledge Bases
- "RetrieveAndGenerateStream ... cannot be used with managed knowledge bases. Use AgenticRetrieveStream or Retrieve with managed knowledge bases." https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_RetrieveAndGenerateStream.html
- Retrieve is a separate call: "The Retrieve API allows querying a knowledge base to retrieve relevant information." (request carries no model). Using its results with an outside model is my inference from this. https://aws.amazon.com/blogs/machine-learning/adobe-enhances-developer-productivity-using-amazon-bedrock-knowledge-bases/

## A2 OpenSearch Serverless
- NextGen collection groups only: "After 10 minutes of no incoming requests across all collections in the group, compute resources scale to zero OCU." "Expect 10–30 seconds of latency on the first request to each component". "NextGen collection groups default to a minimum OCU of 0". https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless-scale-to-zero.html

## A3 S3 Vectors
- GA: "Amazon S3 Vectors ... is now generally available." Latency: "under one second for infrequent queries and around 100 milliseconds for more frequent ones." https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-s3-vectors-generally-available/ (2025-12)
- Hybrid: "now supports hybrid search" (BM25 plus Reciprocal Rank Fusion). https://aws.amazon.com/about-aws/whats-new/2026/11/s3-vectors-hybrid-search/ (2026-11)
- "Vectors per vector index: Up to 2 billion"; "Vector indexes per vector bucket: 10,000"; "Top-K results per QueryVectors request: Up to 10,000"; "Filterable metadata per vector: Up to 40 KB on `ENHANCED` indexes, 2 KB on `CLASSIC` indexes"; "PutVectors and DeleteVectors requests per second per vector index: Up to 1,000". No query-rate quota on the page. https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-limitations.html

## A4 Aurora Serverless v2
- Auto-pause idle time: "between 300 seconds (five minutes) and 86,400 seconds (one day)"; min 0 ACU where supported. https://docs.aws.amazon.com/sdk-for-python/v4/reference/clients/rds/structures/ServerlessV2ScalingConfiguration/
- "It takes less than 15 seconds to resume". https://aws.amazon.com/blogs/database/introducing-scaling-to-0-capacity-with-amazon-aurora-serverless-v2/

## A5 Lambda streaming
- "response streaming functions can return payloads up to 200 MB"; "first 6 MB of your function's response is uncapped"; "Lambda supports response streaming on Node.js managed runtimes. For other languages, including Python, you can use a custom runtime ... or use the Lambda Web Adapter."; "Customers are billed for the full function duration". https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html
- "Response streaming is only available for API Gateway REST APIs and Lambda function URLs." https://docs.aws.amazon.com/powertools/typescript/latest/features/event-handler/http/

## A6 GraphRAG
- "a fully managed GraphRAG feature with Amazon Neptune." https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-graphs.html
- "Each m-NCU has around one GiB of memory capacity". https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-setup.html

## A7 Guardrails
- "assess any text using your pre-configured Amazon Bedrock Guardrails, without invoking the foundation models." https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-use-independent-api.html
- "the checks will only be performed on output and not on the prompt"; needs grounding_source, query and the response. https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html

# Attempt 2 additions (read 2026-12-27, pages undated unless noted)
Pricing quotes marked [WF] come from WebFetch small-model extraction and were not checked against raw page text.

## A1
- Retrieve alone, no model: "it helps with use cases where only vector-based searching of documents is needed without model inferences." So an outside model can generate (inference). https://aws.amazon.com/blogs/machine-learning/dive-deep-into-vector-data-stores-using-amazon-bedrock-knowledge-bases/
- Stores named: "create one using Amazon OpenSearch Serverless Service, Amazon Aurora PostgreSQL Serverless, or Amazon Neptune Analytics ... or ... Redis Enterprise Cloud, Amazon Aurora PostgreSQL with the pgvector extension, MongoDB Atlas, or Pinecone" https://aws.amazon.com/blogs/machine-learning/multi-tenancy-in-rag-applications-in-a-single-amazon-bedrock-knowledge-base-with-metadata-filtering/ (older list). Also OpenSearch managed cluster (title: "now supports Amazon OpenSearch Service Managed Cluster as vector store") https://aws.amazon.com/blogs/machine-learning/amazon-bedrock-knowledge-bases-now-supports-amazon-opensearch-service-managed-cluster-as-vector-store/ and S3 Vectors ("S3 Vectors integrates with Amazon Bedrock Knowledge Bases", GA announcement above).
- Tenant filtering: "use metadata filtering. Metadata filtering allows you to segment data" (multi-tenancy blog above).
- Ingestion: "Knowledge base ingestion operates at a fixed throughput rate" (managed-cluster blog above).
- Request-per-second quotas: NOT FOUND.
- Price, Managed Knowledge Base only [WF]: "$5.00 per GB of raw data / month"; "$1.00 per 1,000 API calls" (standard retrieval); agentic "$4.00 per 1,000 Agentic Retrieve API calls + $1.00 per 1,000 underlying Retrieve API calls". Region NOT confirmed. Self-managed KB: rerank, structured-query and parsing charges exist; no retrieval fee seen. https://aws.amazon.com/bedrock/pricing/

## A2
- OCU price $0.24 per OCU-hour [WF]: "1 OCU-hours * 730 hours per month * $0.24 per OCU-hours." (pricing example, region not named). https://aws.amazon.com/opensearch-service/pricing/
- NextGen (Chrome, same page): "There is no minimum OCU requirement - Indexing and Search OCUs scale to zero after 10 minutes of inactivity." So idle compute minimum = $0; storage still billed.
- Always-on 1 OCU: 1 x 730 h x $0.24 = $175.20/month (us-east-1 assumed). Matches "starting at just one OCU for development and test workloads for about $175/month" https://aws.amazon.com/blogs/big-data/improve-search-results-for-ai-using-amazon-opensearch-service-as-a-vector-database-with-amazon-bedrock/ (older, pre-NextGen).
- ESTIMATE: always-on with redundancy, assumed 2 OCU: 2 x 730 x 0.24 = $350.40/month. The redundant minimum was NOT FOUND in a quote.
- Hot storage price: NOT FOUND (about $0.30/GB-month implied by examples, ESTIMATE).
- Document-level security on Serverless: NOT FOUND. Smallest managed domain price: NOT FOUND.

## A3 Prices [WF] https://aws.amazon.com/s3/pricing/ (US East N. Virginia)
- "Queries are charged based on a per-query request fee ($2.50/MM queries)"
- "$0.004/TB for the first 100K vectors, $0.002/TB for 100K–10M vectors, $0.0004/TB for 10M+ vectors"
- Storage $0.06/GB-month: "59 GB * $0.06/GB per month = $3.54". PUT $0.20/GB: "59 GB total storage * $0.20/GB = $1.97" (the latter at 1 upload per 6 months).
- Example: 10M vectors, 1M queries: "Total cost = $11.38 per month".

## A4
- Price [WF] https://aws.amazon.com/rds/aurora/pricing/ : "5 ACUs * $0.12 per ACU-hour * 30/60 hour" (Standard, us-east-1); I/O-Optimized $0.156.
- Always-on 0.5 ACU: 0.5 x $0.12 x 730 = $43.80/month; at 0 ACU paused, compute $0 (storage extra).
- Iterative scan: "pgvector 0.8.0 introduced iterative index scans, which fix the overfiltering problem." "relaxed_order ... We recommend this mode for most production use cases." hnsw.max_scan_tuples default 20,000. https://aws.amazon.com/blogs/database/running-pgvector-in-production-on-amazon-aurora-postgresql/
- Current pgvector version on Aurora and on RDS PG17: NOT FOUND (only that 0.8.0 is on Aurora: blog "pgvector 0.8.0 on Amazon Aurora PostgreSQL").

## A5
- "AWS announced support for response streaming in Amazon API Gateway to significantly improve the responsiveness of your REST APIs" (blog, 2025-11). https://aws.amazon.com/blogs/compute/building-responsive-apis-with-amazon-api-gateway-response-streaming/
- Non-streaming default: "The default integration timeout quota for API Gateway APIs is 29 seconds"; increase only for "Regional and private REST APIs". https://repost.aws/knowledge-center/api-gateway-timeout-limit
- Streaming-specific timeouts: NOT FOUND. VPC behaviour: NOT FOUND. Step Functions in ingest path: NOT FOUND.

## A6
- [WF] https://aws.amazon.com/neptune/pricing/ : "each m-NCU corresponds to one GB of memory"; "7.68 * 2 = $15.36" for a 256 m-NCU graph, region unstated.
- ESTIMATE: 7.68/256 = $0.03 per m-NCU-hour; a 16 m-NCU graph would be 16 x 0.03 x 730 = $350.40/month. 16 as smallest size is my unverified assumption: smallest size NOT FOUND.
- Explicit GA statement: NOT FOUND.

## A7
- Price [WF] https://aws.amazon.com/bedrock/pricing/ : "$0.10 per 1,000 text units." "A text unit can contain up to 1000 characters." Source, query and response characters all count. Region NOT confirmed.
- Streaming behaviour of the grounding check: NOT FOUND (AWS has a post on ApplyGuardrail with streaming outputs, not read: https://aws.amazon.com/blogs/machine-learning/use-the-applyguardrail-api-with-long-context-inputs-and-streaming-outputs-in-amazon-bedrock/).
- "evaluates ... responses ... regardless of the underlying foundation model (FM) ... even generative AI applications outside of Amazon Bedrock." (same post)
- What it scores (grounding and relevance thresholds): NOT FOUND in a quote beyond the above.
