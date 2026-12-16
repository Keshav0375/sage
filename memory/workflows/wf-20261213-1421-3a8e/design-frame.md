# Design frame: FinAdvisor v3 (AWS, AI-system centred)

Workflow wf-20261213-1421-3a8e, step design, attempt 1. Owner: boss:designer.
Inputs: library/research/r5/synthesis.md (concept verdicts), library/research/r5b/synthesis.md (AWS, LLM route, Kong, data, golden set, obs, IaC), arch/ v2 (ADR-001..039), FinAdvisor origin/main.

## Intent (binding, from Keshav)
Personal learning project: how a big production AI system is built end to end. No real clients, not an authorised firm, nothing paid beyond the AWS free plan (us-east-1), Langfuse Hobby. Real public corpus. No always-on CD: manual-dispatch GitHub Actions build everything from scratch in order, then a destroy workflow leaves no billable resource. PR CI on GitHub-hosted runners.

## Already decided (do not reopen)
AWS free plan us-east-1; Terraform for all infra; Langfuse Cloud Hobby; synthetic golden set (~400 items, ~150 judge labels); cross-vendor judge on public + synthetic items only; Postgres outbox now, Kafka a later lane; Dagster dropped, dbt + bronze/silver/gold kept; Kong DB-less single container, OSS plugins only (rate limiting, header strip, SSE), PII and prompt guard in-app; lighter deletion proof (ledger + simple proof row); one region, cell-ready keys, no cells runtime; tracing first-class (Langfuse + OTel to X-Ray/CloudWatch, Budgets); retrieve-first agent, hybrid + RRF + rerank, citation/numeric verifiers, blue/green embeddings (ADR-035); security baseline (real JWT, no public invoker, private DB) first.

## Requirements as numbers
- Latency: TTFT p50 < 2.0 s, p95 < 3.5 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms; full answer p95 < 8 s. Cold demo env (first request after build) excluded.
- Scale (demo): 3 synthetic firms, <= 20 users, <= 2 QPS sustained, 10 QPS burst; corpus S1-S4 ~2,000-2,600 chunks (design headroom 100k chunks on one HNSW index).
- Quality gates: citation accuracy >= 0.95, faithfulness >= 0.90, cross-tenant/tier/jurisdiction leaks = 0, recall@k regression <= 2 points.
- LLM cost per answered request: target <= $0.03 mean on Sonnet 5.5 ($2/$10 per MTok, cache read 0.05x, +30% tokenizer); refusal without LLM call costs $0 LLM.
- AWS cost: <= ~$30 per demo-month (160 h up), <= $1/month after destroy (bootstrap only); total LLM + embed spend alarm at $25/month (app metric, outside AWS billing).
- Free plan limits: $100-200 credits, account ends at 6 months; no cross-Region features (Bedrock global/geo profiles likely blocked); Redshift unavailable; Aurora express-only.
- Build workflow end-to-end (bootstrap excluded) <= 60 min; destroy <= 25 min; post-destroy sweep finds 0 env-tagged and 0 untagged billable resources.
- Eval: golden set ~400 items in >= 80 clusters (<= 5 per cluster), 150 human-verified core, 150 judge labels; per-PR eval smoke on fixtures costs $0 LLM (recorded/fixture responses) and <= 5 min.
- Human labelling budget: ~10-11 h total.

## Decisions to make (one line each)
AI system
- D1 Request flow and orchestration: retrieve-first fixed workflow; where (if anywhere) a bounded tool loop runs.
- D2 Model routing: answer/aux/offline models; fallback chain on free plan (Bedrock flag-off vs tier degrade).
- D3 Answer contract: native Citations (search_result blocks) for the answer call vs structured outputs for aux calls; how verifiers bind to citation ranges.
- D4 Prompt caching layout and cache_control placement; one client interface for both routes.
- D5 Streaming: SSE events (incl. citations_delta), heartbeats vs ALB idle timeout, retry-before-first-token rule.
- D6 Guardrails on AWS: Presidio in-app (replaces Cloud DLP and Model Armor), injection defences, optional Bedrock ApplyGuardrail, Kong role.
- D7 Confidence gate plus insufficient-context output path.
- D8 Answer cache store (Postgres vs ElastiCache/Valkey) and key.
- D9 Cost and latency budget per request (tokens per stage, ms per stage).
Data and indexing
- D10 Corpus: which public sources ship in v3 skeleton vs later; how synthetic demo firms and tiers overlay public docs.
- D11 Ingest pipeline: outbox-first worker, S3 bronze/silver/quarantine, connector framework scope.
- D12 Chunking, embeddings (voyage-4 family, blue/green), pgvector index type and params, partitions deferral.
- D13 Bitemporal as-of, RLS tenancy, roles; what of erasure/ledger lands where.
- D14 Warehouse: Athena + Glue + dbt-athena; replacement for the BigQuery time-travel erasure probe.
Evaluation and LLMOps
- D15 Golden-set pipeline and judge gate (settle TPR/TNR >= 0.8 vs ADR-037 rho^2 >= 0.4).
- D16 Confirmatory ablation arms (settle ADR-037 arms vs brief arms) and cluster floor.
- D17 CI gates, prompt registry (Langfuse vs Git canonical), eval report format and where it lands.
AWS platform
- D18 Compute: ECS Fargate ARM services (api, worker, Kong, frontend?) behind ALB; jobs model.
- D19 Database: RDS PG17 db.t4g.micro + pgvector 0.8.1, private subnet; connection model.
- D20 Network: VPC without NAT (public subnets for tasks vs VPC endpoints), egress to Anthropic/Voyage/Langfuse.
- D21 Auth: Cognito one pool + tenant claim; JWT verify path.
- D22 Edge: ALB + optional WAF + Kong; SPA hosting (S3 + CloudFront vs container).
- D23 Secrets: SSM SecureString vs Secrets Manager.
Observability
- D24 Traces, LLM metrics, logs, SLOs, alarms; what survives destroy.
Delivery
- D25 Dispatch workflows: names, order, inputs, what each creates/destroys; destroy + no-crumbs sweep.
- D26 Build order: walking skeleton first, phases, parallel lanes, critical path.
Carry-overs
- D27 Cells, multi-login, tenant move (ADR-031/032/033) under "one region, cell-ready keys".
- D28 Kafka later lane: what the outbox contract must guarantee so Kafka drops in later.

## Scope line (binding)
This design does NOT cover: tickets or the GitHub board, edits to the product repo, AWS account creation, Kafka runtime (only the later-lane interface), cells runtime, any paid service or plan upgrade, Kong Enterprise plugins, real client data, legal advice. Any addition is a new decision the boss must approve.
