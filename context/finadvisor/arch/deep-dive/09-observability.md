> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 9. Observability (v3, AWS)

Rewrite for D24 and ADR-051 (supersedes the GCP parts of ADR-018), amended by D29-D39 of [decision-v3.1](../../library/research/r5/decision-v3.1.md) and ADR-054. Intent: learn how production LLM observability fits inside free tiers. Related: [AI system](12-ai-system.md) (what is traced), [evaluation](13-evaluation-and-llmops.md) (scores), [data](05-data-model-and-storage.md) (`llm_ledger`, gold `llm_usage`). Evidence: r5b-A7 (https://langfuse.com/pricing , https://aws-otel.github.io/docs/getting-started/x-ray , https://aws.amazon.com/cloudwatch/pricing/ ) read 2026-12-13; Terraform and workflow facts r5b-A8.

### 9.1 Tracing

| Layer | Tool | What | Notes |
|---|---|---|---|
| LLM generations | custom Kong plugin `langfuse-tracer`, export to Langfuse Cloud Hobby | one generation per `/llm/*` call: route, model, prompt/cached/completion tokens, cost, latency, time to first chunk, HTTP status, `prompt_version`, `request_id`, hashed tenant ([6.5](06-interfaces-and-contracts.md)) | never prompt, passage or answer text; export failure never delays or fails a model call; queue full: drop + counter |
| LLM pipeline traces | Langfuse Cloud Hobby, Python SDK 5.x in the `api`, behind one wrapper (the v2 `trace()/span()/generation()` calls are gone) | one trace per turn: retrieval span (chunk ids, scores), gate result, verifier counts, scores (judge, feedback). No generation spans, so nothing is counted twice | `capture_input=False` / `capture_output=False` on sensitive spans; `mask_otel_spans` for export masking; scrubbed text only; tagged `tenant_id`, `prompt_version`, `env_id`; never blocks the request path |
| Infra traces | OpenTelemetry to AWS X-Ray, OTLP/HTTP with SigV4 to `https://xray.us-east-1.amazonaws.com/v1/traces` | spans of 9.1.1 across `api` and `worker` | requires X-Ray Transaction Search; the ADOT X-Ray exporter is deprecated; Python SigV4 exporter UNCONFIRMED (spike S-O1); fallback ADOT sidecar, then logs-only |

Correlation: Kong sets the correlation id at the edge; the `api` creates the root span, reads or sets `traceparent`, puts the trace id in every log line and the Langfuse trace metadata. On `/llm/*` calls the plugin joins the same trace through `traceparent`; it reads and removes the `X-FA-Request-Id`, `X-FA-Prompt-Version` and `X-FA-Tenant-Hash` headers, so the provider never gets them. SQL parameter capture off; no request bodies in spans.

#### 9.1.1 Span names
`chat.turn`, `auth.verify`, `principal.load`, `guard.input`, `cache.lookup`, `embed.query`, `retrieval.hybrid_sql`, `retrieval.rerank`, `retrieval.gate`, `llm.stream` (an `api` span, not a Langfuse generation; attributes: model, tokens, cached tokens), `verify.sentence`, `guard.output`, `persist.turn`, `outbox.relay`, `ingest.<stage>`, `connector.<source>`, `erasure.<store>`. `llm_gateway` and L-OBS share this span contract (D26).

### 9.2 Metrics and logs

CloudWatch Embedded Metric Format, at most 10 metric names (alarms and dimensions multiply cost; proposed set, ASSUMPTION on names):

| Metric | Meaning |
|---|---|
| `chat_ttft_ms`, `chat_total_ms` | SLO inputs |
| `retrieval_stage_ms`, `rerank_ms` | stage latency vs the 600 / 700 ms p95 budgets |
| `degraded_total` | turns with `retrieval_degraded` or model `degraded` |
| `refusal_total` | gate, `sufficient=false`, policy, unverified refusals (reason in logs) |
| `verifier_fail_total` | sentences dropped by citation, numeric or PII-out checks |
| `llm_spend_mtd_usd` (gauge) | month-to-date `SUM(cost_usd)` from `llm_ledger`, emitted after each ledger append (provider spend is outside AWS billing, so this is the only live source); replaces the former `llm_cost_usd_total`, so the set stays 10 |
| `answer_cache_hit_ratio` | cache effectiveness |
| `outbox_oldest_age_s` | relay health |

Everything else (guard hits and latency per guard, breaker state, quarantine count, gate score distribution, unit counter) is a structured log event, aggregated later in gold `llm_usage` and `corpus_stats` or read in Langfuse; it is not a CloudWatch metric. OTel GenAI semantic conventions are "Status: Development" (names may change), so the EMF names are ours.

Logs: JSON to stdout, redacted before writing: `ts`, `level`, `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`, `env_id`. `user_hash` is SHA-256 of `users.id`, first 16 hex characters, unsalted. No request bodies, queries, prompts or exception text for clients. Log groups are created by Terraform (pre-created so env-down deletes them), `/fa/<env_id>/{kong,api,worker}`; retention `LOG_RETENTION_DAYS=3` (ASSUMPTION default, 5 GB/month free). No log export from RDS. Kong access log goes to the same groups (audit in CloudWatch and S3).

### 9.2.1 Config keys

`LOG_RETENTION_DAYS=3` (ASSUMPTION default), `EVAL_SAMPLE_RATE=0.05` (ASSUMPTION default, also in [13.8](13-evaluation-and-llmops.md#138-config-keys-names-proposed)), `LANGFUSE_UNIT_CAP=50000`, `LLM_MONTHLY_HARD_STOP_USD=25`, `PREFLIGHT_LEDGER_MAX_USD=20`, `PREFLIGHT_AWS_MTD_MAX_USD=22`, `LOG_MAX_FIELD_CHARS=4096` (max characters per log field after redaction; longer values are truncated with a marker, E8-T8). ASSUMPTION: key names for the last three (values from 9.5).

### 9.3 Langfuse Hobby and unit budget

Hobby: free, 50k units/month, 2 users, 30-day data access, prompt management, LLM-as-judge, 1 annotation queue; Core is $29/month (not used). "Additional usage: not available", so treat 50k as a hard cap with unspecified over-limit behaviour (r5b-A7).
- Client-side unit counter and sampler in the wrapper: counts units per trace, generation and score; the month counter is kept in a Postgres row and exported with the ledger so it survives env-down (ASSUMPTION; reset by month).
- Plugin generations count toward the cap. ASSUMPTION: the wrapper counts one unit for each model call it sends through Kong. How the degrade order and the cap stop the plugin export is TBD ([10](10-open-questions.md)).
- Units per request: to measure. At ~500 demo requests a month (B section 7) the cap allows ~100 units per request (arithmetic).
- Degrade order when the counter passes a soft line (value to set): drop online judge scoring first, then generation detail on cache hits, then non-error traces; error and refusal traces are kept; at the cap the wrapper stops sending and logs `langfuse_cap`.
- Prompts are Git-canonical; Langfuse labels are a best-effort mirror ([13.7](13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17)). Annotation queue is used for the 150 judge labels.
- Fallback if Hobby is too small: Grafana Cloud free (10k series, 50 GB logs, 50 GB traces, 14 days). Self-hosted Langfuse is rejected: the official AWS Terraform is EKS + Aurora + ElastiCache + ClickHouse + NAT and takes 30-45 minutes to destroy, against the no-crumbs rule.

### 9.4 Alarms and SLOs

SLOs (frame; measured on the `env` target after warm-up, cold first request excluded): TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms. No availability SLO: the env is up for demo sessions only (160 h/month design) and destroyed after.

Four CloudWatch alarms (CloudWatch free tier covers 10; one SNS email topic, proposed set, ASSUMPTION):
| Alarm | Condition |
|---|---|
| `fa-api-5xx` | ALB target 5xx rate or unhealthy host count > 0 for 5 min |
| `fa-ttft-p95` | `chat_ttft_ms` p95 > 3500 for 15 min |
| `fa-llm-spend` | `llm_spend_mtd_usd` >= 25 USD (the hard-stop line, D24) |
| `fa-outbox-lag` | `outbox_oldest_age_s` > 300 for 10 min |

Two AWS Budgets in the bootstrap stack (2 are free): monthly cost USD 30 with alerts at 80% and 100%; and a second at USD 22 actual (the preflight refusal line). Budgets refresh about 3 times a day (8-12 h gaps), so they are not a leak detector; the post-destroy sweep and next-day Cost Explorer check are ([r5b-A8](../../library/research/r5b/synthesis.md)). Retrieval-only mode, breaker open > 5 min and `degraded_total` spikes are visible on the dashboard but do not page (no on-call; one demo owner).

One CloudWatch dashboard per env (chat latency, degrade and refusal, cost, outbox), created and destroyed by Terraform (3 dashboards free).

### 9.5 Spend control

- Ledger: Postgres table `llm_ledger` in the env, the spend truth, written by `llm_gateway` from the `usage` object of each model response, embed and rerank calls included because their clients send through its transport (OpenAI tokens and cost from the price table; Ollama is $0). The plugin holds per-route prices too, so the price table exists twice; the ledger wins. No DynamoDB.
- Hard stop: month-to-date ledger >= USD 25 makes `llm_gateway` return retrieval-only (stage 9 of [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9)); `eval-run` takes `budget_usd` and aborts at it.
- Export: env-down step 1 writes the ledger rows (and the Langfuse unit counter) to the bootstrap S3 bucket; env-up preflight reads that S3 object, so month-to-date spans environments. Preflight fails when ledger MTD >= USD 20, AWS month-to-date actual > USD 22 (Budgets API), or the account is within 14 days of its 6-month end.
- OpenAI spend is outside AWS billing (prepaid balance); AWS Budgets only covers AWS spend.

### 9.6 Health

`/healthz` (liveness), `/readyz` (DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, `KONG_LLM_API_KEY` set, verifier initialised, JWKS loaded). No provider key check (the `api` has none) and no live model call. ALB health check uses `/healthz`; `80-smoke` in `env-up` calls `/readyz` through CloudFront.

### 9.7 What survives destroy

| Survives env-down | Goes with the env |
|---|---|
| Langfuse Cloud data (30-day access; Langfuse erasure is OPEN (see architecture section 6); 08.9 excludes it for now), Budgets, bootstrap S3 (state, ledger export, eval reports, golden set, caches), ECR, SNS alarm topic (created by bootstrap) | CloudWatch logs, metrics, alarms, dashboards, X-Ray traces, RDS data |

### 9.8 Free-tier limits (watch list)

| Service | Limit | Behaviour near the limit |
|---|---|---|
| Langfuse Hobby | 50k units/month, 2 users, 30-day access | sampler degrade order (9.3) |
| CloudWatch | 5 GB logs, 10 alarms, 3 dashboards, 10 custom metrics (free allowance), alarms $0.10 per metric beyond free | stay at <= 10 metric names, 4 alarms |
| X-Ray | 100k traces free; span index $0.75 per million | sample traces; Transaction Search only on the demo env |
| AWS Budgets | 2 free | 2 defined |
| Athena | scan cap 1 GB per workgroup | dbt run fails, gold stale |
| OpenAI | the account's rate tier (UNCONFIRMED, S-L1) | gateway throttles from `x-ratelimit-*` headers (UNCONFIRMED through Kong, S-K1) |

### 9.9 Failure modes

| Failure | Behaviour |
|---|---|
| Langfuse unreachable or capped | request unaffected; drop and count `langfuse_drop` in logs |
| `langfuse-tracer` export fails or its queue is full | model call unaffected; drop and count |
| X-Ray exporter fails | spans dropped; logs carry trace id; fallback chain 9.1 |
| CloudWatch EMF write fails | log line only; no request impact |
| Ledger write fails after a provider call | log with request id; reconcile from the usage on the `langfuse-tracer` generation; next call still checks the stored total |
| Clock or month boundary | ledger month key from UTC date; counter resets per month |

### 9.10 Done-checks

- A smoke request shows one Langfuse trace with generation usage from `langfuse-tracer` (one generation per `/llm/*` call, none from the `api` SDK), one X-Ray trace with the span names of 9.1.1 (or the documented fallback), and the same trace id in the log line.
- Exactly <= 10 EMF metric names exist; exactly 4 alarms and 2 Budgets exist after `env-up`; none remain after `env-down` + `sweep` except the Budgets and the bootstrap SNS topic in bootstrap.
- Test: ledger at 25 USD makes the next request return retrieval-only with `$0` LLM.
- Test: preflight fails with a ledger fixture of 20 USD.
- Logs contain no prompt, question or answer text (grep test on the smoke run).
- Unit counter persists across an env-down/up cycle.

### 9.11 Superseded (v2, GCP)

Cloud Trace, Cloud Monitoring log-based metrics (the long v2 metric list), Cloud Logging with a sink to BigQuery `gateway_audit`, Kong `prometheus` export, Kafka consumer-lag and DLQ metrics, hourly reconciliation alerts, the erasure canary, deletion receipts, `$180/month` and `$200` ceiling alerts, and the 99.5% availability SLO with burn-rate alerts. Reconciliation and the canary are deferred (ADR-034, ADR-047); the v2 text is in git history.
