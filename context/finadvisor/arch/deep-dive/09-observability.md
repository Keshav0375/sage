> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 9. Observability (v3, AWS)

Rewrite for D24 and ADR-051 (supersedes the GCP parts of ADR-018), amended by D29-D40 of [decision-v3.1](../../library/research/r5/decision-v3.1.md) and ADR-054. Intent: learn how production LLM observability fits inside free tiers. Related: [AI system](12-ai-system.md) (what is traced), [evaluation](13-evaluation-and-llmops.md) (scores), [data](05-data-model-and-storage.md) (`llm_ledger`, gold `llm_usage`). Evidence: r5b-A7 (https://langfuse.com/pricing , https://aws-otel.github.io/docs/getting-started/x-ray , https://aws.amazon.com/cloudwatch/pricing/ ) read 2026-12-13; Terraform and workflow facts r5b-A8.

### 9.1 Tracing

| Layer | Tool | What | Notes |
|---|---|---|---|
| LLM generations | custom Kong plugin `langfuse-tracer`, export to Langfuse Cloud (Hobby in demo, Core in prod) | one generation per `/llm/*` call: route, model, prompt/cached/completion tokens, cost, latency, time to first chunk, HTTP status, `prompt_version`, `request_id`, hashed tenant ([6.5](06-interfaces-and-contracts.md)) | never prompt, passage or answer text; export failure never delays or fails a model call; queue full: drop + counter |
| LLM pipeline traces | Langfuse Cloud (same plan), Python SDK 5.x in the `api`, behind one wrapper (the v2 `trace()/span()/generation()` calls are gone) | one trace per turn: retrieval span (chunk ids, scores), gate result, verifier counts, scores (judge, feedback). No generation spans, so nothing is counted twice | `capture_input=False` / `capture_output=False` on sensitive spans; `mask_otel_spans` for export masking; scrubbed text only; tagged `tenant_id`, `prompt_version`, `env_id`; never blocks the request path |
| Infra traces | OpenTelemetry to AWS X-Ray (direct endpoint: OTLP/HTTP with SigV4, `https://xray.us-east-1.amazonaws.com/v1/traces`) or an ADOT sidecar in the `api` and `worker` task definitions (S-O1 decides; the sidecar is the fallback) | spans of 9.1.1 across `api` and `worker` | requires X-Ray Transaction Search, which the `bootstrap` stack enables in both accounts; the ADOT X-Ray exporter is deprecated; Python SigV4 exporter UNCONFIRMED (spike S-O1, open); last fallback logs-only |

Correlation: the `api` handles `X-Request-Id` ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). It drops any inbound `traceparent`, creates the root span, sets `traceparent`, puts the trace id in every log line and the Langfuse trace metadata. On `/llm/*` calls the plugin joins the same trace through `traceparent`; it reads the `X-FA-Request-Id`, `X-FA-Prompt-Version`, `X-FA-Tenant-Hash` and `X-FA-Trace-Sample` headers and removes every `X-FA-*` header, so the provider never gets them. SQL parameter capture off; no request bodies in spans. The link from the browser is `X-Request-Id`; a `traceparent` from the browser stays dropped ([17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces)).

#### 9.1.1 Span names
`chat.turn`, `auth.verify`, `principal.load`, `guard.input`, `cache.lookup`, `embed.query`, `retrieval.hybrid_sql`, `retrieval.rerank`, `retrieval.gate`, `llm.stream` (an `api` span, not a Langfuse generation; attributes: model, tokens, cached tokens), `verify.sentence`, `guard.output`, `persist.turn`, `outbox.relay`, `ingest.<stage>`, `connector.<source>`, `erasure.<store>`. `llm_gateway` and L-OBS share this span contract (D26).

### 9.2 Metrics and logs

CloudWatch Embedded Metric Format (alarms and dimensions multiply cost; proposed set, ASSUMPTION on names). Demo: at most 10 names, the first table. Prod: 15 custom metrics (D49, ADR-066, ADR-072): these and the five in the second table (ASSUMPTION: the five are prod only, as the demo has no autoscaling).

| Metric | Meaning |
|---|---|
| `chat_ttft_ms`, `chat_total_ms` | SLO inputs |
| `retrieval_stage_ms`, `rerank_ms` | stage latency vs the 600 ms (retrieval) and 700 ms (rerank, target; the hard timeout is in [12](12-ai-system.md)) p95 |
| `degraded_total` | turns with `retrieval_degraded` or model `degraded` |
| `refusal_total` | gate, `sufficient=false`, policy, unverified refusals (reason in logs) |
| `verifier_fail_total` | sentences dropped by citation, numeric or PII-out checks |
| `llm_spend_mtd_usd` (gauge) | month-to-date SUM of `tenant_budget.used_usd` (one row per tenant, not the ledger; includes open reservations), emitted by the worker every 60 s from its loop over the tenants (provider spend is outside AWS billing, so this is the only live source); replaces the former `llm_cost_usd_total`, so the demo set stays 10 |
| `answer_cache_hit_ratio` | cache effectiveness |
| `outbox_oldest_age_s` | relay health |

| Added for prod (names ASSUMPTION) | Meaning |
|---|---|
| `valkey_errors_total` | Valkey errors; a Valkey error never fails a turn |
| `openai_shed_level` | level of the shed ladder ([12](12-ai-system.md)) |
| `openai_429_total` | 429 replies from OpenAI |
| `budget_used_ratio` | a tenant's `used_usd` / `monthly_budget_usd` (9.5) |
| `open_streams` | open SSE streams; each uvicorn process emits its own count with CloudWatch EMF, one value a minute; scaling signal of `api` ([7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery)) |

Everything else (guard hits and latency per guard, breaker state, quarantine count, gate score distribution, unit counter) is a structured log event, aggregated later in gold `llm_usage` and `corpus_stats` or read in Langfuse; it is not a CloudWatch metric. OTel GenAI semantic conventions are "Status: Development" (names may change), so the EMF names are ours.

Logs: JSON to stdout, redacted before writing: `ts`, `level`, `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`, `env_id`. `user_hash` is SHA-256 of `users.id`, first 16 hex characters, unsalted. No request bodies, queries, prompts or exception text for clients. Log groups are created by Terraform (pre-created so env-down deletes them), `/fa/<env_id>/{kong,api,worker}`; retention `LOG_RETENTION_DAYS=3` in demo (ASSUMPTION default, 5 GB/month free), 30 days in prod. No log export from RDS. The `api` writes the access log ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)), with the client IP from `CloudFront-Viewer-Address`, hashed. Kong's logs (`/llm/*` only) go to its own group. Browser reports are log lines with `event` = `client_event` ([17.12](17-frontend.md#1712-frontend-errors-page-speed-link-to-backend-traces)); no new metric or alarm.

### 9.2.1 Config keys

`LOG_RETENTION_DAYS=3` (ASSUMPTION default), `EVAL_SAMPLE_RATE=0.05` (ASSUMPTION default, also in [13.8](13-evaluation-and-llmops.md#138-config-keys-names-proposed)), `LANGFUSE_UNIT_CAP=50000`, `PREFLIGHT_LEDGER_MAX_USD=20`, `PREFLIGHT_AWS_MTD_MAX_USD=28`, `LOG_MAX_FIELD_CHARS=4096` (max characters per log field after redaction; longer values are truncated with a marker, E7-T18). ASSUMPTION: key names for the last three (values from 9.5).

### 9.3 Langfuse Hobby and unit budget

**Prod** uses Langfuse Core ($29/month plus overage). SDK and Kong plugin sample by the same hash of the trace id: 10% at L1, 10% at L2, 2% at L3 (ESTIMATE, 12 units a question). The plugin follows the sample flag header the api sends ([6.5](06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054)). The rest of this section is the **demo** profile.

Hobby: free, 50k units/month, 2 users, 30-day data access, prompt management, LLM-as-judge, 1 annotation queue; Core is $29/month (prod only). "Additional usage: not available", so treat 50k as a hard cap with unspecified over-limit behaviour (r5b-A7).
- Client-side unit counter and sampler in the wrapper: counts units per trace, generation and score; the month counter is kept in a Postgres row and exported with the ledger so it survives env-down (ASSUMPTION; reset by month).
- Plugin generations count toward the cap. ASSUMPTION: the wrapper counts one unit for each model call it sends through Kong. How the degrade order and the cap stop the plugin export is TBD ([10](10-open-questions.md)).
- Units per request: to measure. At ~500 demo requests a month (B section 7) the cap allows ~100 units per request (arithmetic).
- Degrade order when the counter passes a soft line (value to set): drop online judge scoring first, then generation detail on cache hits, then non-error traces; error and refusal traces are kept; at the cap the wrapper stops sending and logs `langfuse_cap`.
- Prompts are Git-canonical; Langfuse labels are a best-effort mirror ([13.7](13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17)). Annotation queue is used for the 150 judge labels.
- Fallback if Hobby is too small: Grafana Cloud free (10k series, 50 GB logs, 50 GB traces, 14 days). Self-hosted Langfuse is rejected: the official AWS Terraform is EKS + Aurora + ElastiCache + ClickHouse + NAT and takes 30-45 minutes to destroy, against the no-crumbs rule.

### 9.4 Alarms and SLOs

SLOs (frame; demo values are measured on the `env` target after warm-up, cold first request excluded): TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s; retrieval stage p95 < 600 ms; rerank p95 < 700 ms (target). Demo: no availability SLO, the env is up for demo sessions only (160 h/month design) and destroyed after. Prod targets (ASSUMPTION): 99.5% full answers, 99.9% "answer or passages"; RPO and RTO in [14.8.2](14-delivery-workflows.md#1482-recovery-and-restore-drill-d48).

Demo: four CloudWatch alarms (CloudWatch free tier covers 10; one SNS email topic, proposed set, ASSUMPTION):
| Alarm | Condition |
|---|---|
| `fa-api-5xx` | ALB target 5xx rate or unhealthy host count > 0 for 5 min |
| `fa-ttft-p95` | `chat_ttft_ms` p95 > 3500 for 15 min |
| `fa-llm-spend` | `llm_spend_mtd_usd` >= 20 USD in the demo (80% of the $25 that the tenant limits of 9.5 add up to; at 25 it would fire only when every tenant is at its limit) |
| `fa-outbox-lag` | `outbox_oldest_age_s` > 300 for 10 min |

Prod: 14 alarms, one person on call (D49, ADR-066, ADR-072):
1. 5xx rate
2. healthy tasks
3. TTFT p95 > 3.5 s
4. 429 rate
5. breaker open
6. a tenant at 80% of its budget
7. OpenAI spend at 70% of the tier's monthly cap
8. RDS CPU
9. RDS storage
10. RDS connections
11. Valkey down or evictions
12. outbox age
13. Kong healthy tasks < 2
14. `/llm` errors: internal ALB `HTTPCode_Target_5XX_Count` of the `kong` target group, plus the internal ALB's own `HTTPCode_ELB_5XX`

E8-T16 sets the threshold and period of each alarm (ESTIMATE). For alarm 12, missing data is breaching, because a dead worker sends no outbox age.

Alarms 12 and 14 also roll back a `worker` or `kong` deploy ([15](15-images-and-rollback.md)).

Demo, two AWS Budgets in the bootstrap stack (2 are free): monthly cost USD 30 with alerts at 80% and 100%; and a second at USD 28 actual (the preflight refusal line). Budgets refresh about 3 times a day (8-12 h gaps), so they are not a leak detector; the post-destroy sweep and next-day Cost Explorer check are ([r5b-A8](../../library/research/r5b/synthesis.md)). Retrieval-only mode, breaker open > 5 min and `degraded_total` spikes are visible on the dashboard but do not page in demo (no on-call; one demo owner).

One CloudWatch dashboard per demo env (chat latency, degrade and refusal, cost, outbox, Kong), created and destroyed by Terraform (3 dashboards free). The prod dashboard also shows `open_streams`. The dashboard gets one saved log query for client events.

### 9.5 Spend control

- Ledger: Postgres table `llm_ledger` in the env, the spend truth, written by `llm_gateway` from the `usage` object of each model response, embed and rerank calls included because their clients send through its transport (OpenAI tokens and cost from the price table). The plugin holds per-route prices too, so the price table exists twice; the ledger wins. No DynamoDB.
- Spend is limited by the budget per tenant and month below; `eval-run` takes `budget_usd` and aborts at it.
- Export: env-down step 1 writes the ledger rows (and the Langfuse unit counter) to the bootstrap S3 bucket; env-up preflight reads that S3 object, so month-to-date spans environments. Preflight fails when ledger MTD >= USD 20 (total ledger spend, on purpose: do not build a new environment with less than $5 left), AWS month-to-date actual > USD 28 (Budgets API), or the account is within 14 days of its 6-month end.
- OpenAI spend is outside AWS billing (prepaid balance); AWS Budgets only covers AWS spend.

**Budgets per tenant (D45, ADR-062; both profiles, limits differ).** All budget state is in Postgres; tables, columns, RLS, roles and grants are in [05](05-data-model-and-storage.md#53-tables).

Rule that is always true: `used_usd` = settled spend + open reservations. There is no nightly reset.

**No paid call without a reservation.** A question reserves once for all its calls. The history summary (after the turn) and the sampled online judge each make their own reservation on the same tenant, with their own uuid as `turn_id`; if it is refused, the step is skipped. Exception: model calls in a GitHub runner have no database. `budget_usd` limits them, and the import counts them.

**Clean up first.** Before a reserve, the same code settles this tenant's reservations older than 5 min by the dead-turn rule (a turn has a hard deadline of 60 s, `TURN_DEADLINE_S`). Each one is its own transaction and locks the row of the month of that reservation, which can be last month. So one transaction never holds two budget rows.

**Reserve**, one short transaction before the first paid call of a turn:
1. `INSERT INTO tenant_budget ... VALUES (:t, :m, 0) ON CONFLICT DO NOTHING`, so a new month or tenant needs no job.
2. `SELECT ... FOR UPDATE` that row. This is the lock for every budget change.
3. If `used_usd + :r` is over `tenants.monthly_budget_usd`: no paid call for this question. The api still looks in the answer cache; on a miss it searches with full text only (no embedding, OR words) and shows passages only. Other tenants are not affected. Else add `:r` to `used_usd` and insert the reservation row.

Amount: `:r` = the larger of $0.015 and the worst case computed for this request. A normal turn at worst: 6.1k x $1.25/M + 1.2k x $5/M + luna $0.0011 = $0.0147 (ESTIMATE). A retry, a fallback, or the second rerank call (only if E2-T5 selects it, 12.2) after billed output needs a top-up: lock the month row of the existing reservation (not of today), check the limit, then add to its `amount_usd` and to `used_usd`. If the top-up is refused, that extra call is skipped.

**Settle**, one transaction at the end of the turn, also after an error or a client disconnect:
1. Lock the budget row, delete the reservation and read its amount. No row = already settled, stop.
2. If a ledger append failed or `usage` is missing, add an `estimated` ledger row for the missing part, up to the amount. Estimate only when the provider may have billed. A call that did not reach the provider (connect error, 502/503/504 from the internal ALB before any byte, Kong 401, 404 or 429), or that the provider refused with 429, costs 0 and adds no row. Every ledger row of a turn has the `month` of its reservation, also when it is written after midnight. If the gateway already wrote its own upper bound for an interrupted stream (E2-T7), that row counts, also when it is above the amount: real or bounded spend always wins over the reservation.
3. `used_usd = used_usd + actual - amount`, where actual = SUM of the ledger rows of this `turn_id`.

**Dead turn** (process died, or settle failed): the settle steps, but always add an `estimated` ledger row for amount minus ledger sum when that is above 0. Money is over-counted, never lost. A settle that comes later finds no reservation and does nothing.

**Month and import.** A turn belongs to the month of its reservation. `used_usd` is never recomputed in normal work; only `ledger_export import` sets it. The import runs after a demo rebuild, and also in a live environment at the end of each eval run (E7-T19). It first inserts the file rows into `llm_ledger` by their `id` (`ON CONFLICT DO NOTHING`). Then, for each (tenant, month) in the file, in its own transaction with that tenant set for RLS and under the same row lock (Reserve steps 1 and 2, so the row exists): `used_usd` = SUM(ledger rows of that `month` whose `turn_id` has no open reservation) + SUM(open reservations of that month), so a running turn is counted once.

**Export.** Each row carries `tenant_id`, `turn_id`, `month` and `estimated`. The export reads the ledger and the reservations in one REPEATABLE READ transaction per tenant, so a turn that settles at that moment is not lost. It also writes one `estimated` row for each open reservation, for amount minus the ledger rows of that turn (id made from the `turn_id`, so a second import adds nothing). Runner files (E5-T3, E5-T10, E5-T11, E7-T19) use the same row with the `eval` tenant and the month of `ts`.

**Ingest and evals.** Ingest spends on the row of the tenant it loads (`public` for public documents), evals on the existing `eval` tenant. Same code, one reservation per batch with its own uuid as `turn_id`. The 5-min rule does not fit batches, so a batch is at most 2 min. At the `eval` budget an eval run aborts; it does not go on with passages only.

**Limits.**

| Profile | `tenants.monthly_budget_usd` |
|---|---|
| demo | 3 firms x $4 + `public` $5 + `eval` $8 = $25 |
| prod | per contract |

One full eval run needs about $3.75 for 400 answers plus judge calls (ESTIMATE), so $8 pays for one full run a month; raise `eval` for more. `budget_usd` still caps each run. The last stop is the OpenAI project hard limit; it is not instant.

**Tests (E2-T13):** first turn of a new month; 20 parallel reserves near the limit never pass it; process death after reserve; settle twice; export and import keep each tenant's total; an import while a turn is open does not count it twice; a call that did not reach the provider, or that got 429, costs 0 and adds no row.

### 9.6 Health

`/healthz` (liveness), `/readyz` (DB reachable, role flags and FORCE RLS asserted, pgvector >= 0.8, `KONG_LLM_API_KEY` set, verifier initialised, JWKS loaded). `/readyz` does not check Valkey. It stays red while an erasure replay runs after a restore ([14.8.2](14-delivery-workflows.md#1482-recovery-and-restore-drill-d48)). No provider key check (the `api` has none) and no live model call. The public ALB checks the `api` with `/healthz` ([08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). The internal ALB checks Kong on port 8100 `/status/ready` (503 without a valid config). The path of `/readyz` in `_smoke.yml` is OPEN ([10](10-open-questions.md)); E7 decides. `/healthz` and `/readyz` are not reachable through CloudFront: the default behavior answers with the HTML page, so no smoke check uses them there.

### 9.7 What survives destroy

| Survives env-down | Goes with the env |
|---|---|
| Langfuse Cloud data (30-day access; Langfuse erasure is OPEN (see architecture section 6); 08.9 excludes it for now), Budgets, bootstrap S3 (state, ledger export, eval reports, golden set, caches), ECR, SNS alarm topic (created by bootstrap) | CloudWatch logs, metrics, alarms, dashboards, X-Ray traces, RDS data |

### 9.8 Free-tier limits (watch list)

| Service | Limit | Behaviour near the limit |
|---|---|---|
| Langfuse Hobby (demo) | 50k units/month, 2 users, 30-day access | sampler degrade order (9.3) |
| CloudWatch | 5 GB logs, 10 alarms, 3 dashboards, 10 custom metrics (free allowance), alarms $0.10 per metric beyond free | demo: stay at <= 10 metric names, 4 alarms (prod is paid: 15 and 14) |
| X-Ray | 100k traces free; span index $0.75 per million | sample traces; Transaction Search is on in both accounts (`bootstrap`) |
| AWS Budgets | 2 free | 2 defined |
| Athena | scan cap 1 GB per workgroup | dbt run fails, gold stale |
| OpenAI | the account's rate tier (UNCONFIRMED, S-L1) | shed ladder driven by the `x-ratelimit-*` headers ([12](12-ai-system.md); pass-through Kong UNCONFIRMED, S-K1) |

### 9.9 Failure modes

| Failure | Behaviour |
|---|---|
| Langfuse unreachable or capped | request unaffected; drop and count `langfuse_drop` in logs |
| `langfuse-tracer` export fails or its queue is full | model call unaffected; drop and count |
| X-Ray exporter fails | spans dropped; logs carry trace id; fallback chain 9.1 |
| CloudWatch EMF write fails | log line only; no request impact |
| Ledger write fails after a provider call | log with request id; settle adds an `estimated` ledger row (9.5) |
| Clock or month boundary | ledger month key from UTC date; a turn belongs to the month of its reservation (9.5); unit counter resets per month |
| Valkey down | no turn fails; behaviour per use in [04 4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058) |

### 9.10 Done-checks

- A smoke request shows one Langfuse trace with generation usage from `langfuse-tracer` (one generation per `/llm/*` call, none from the `api` SDK), one X-Ray trace with the span names of 9.1.1 (or the documented fallback), and the same trace id in the log line.
- Demo: at most 10 EMF metric names exist; exactly 4 alarms and 2 Budgets exist after `env-up`; none remain after `env-down` + `sweep` except the Budgets and the bootstrap SNS topic in bootstrap.
- Test: a tenant at its budget gets passages only with `$0` LLM, other tenants are not affected; plus the E2-T13 tests of 9.5.
- Prod: 15 custom metric names and 14 alarms exist.
- Test: preflight fails with a ledger fixture of 20 USD.
- Logs contain no prompt, question or answer text (grep test on the smoke run).
- Unit counter persists across an env-down/up cycle.

### 9.11 Superseded (v2, GCP)

Cloud Trace, Cloud Monitoring log-based metrics (the long v2 metric list), Cloud Logging with a sink to BigQuery `gateway_audit`, Kong `prometheus` export, Kafka consumer-lag and DLQ metrics, hourly reconciliation alerts, the erasure canary, deletion receipts, `$180/month` and `$200` ceiling alerts, and the 99.5% availability SLO with burn-rate alerts. Reconciliation and the canary are deferred (ADR-034, ADR-047); the v2 text is in git history.
