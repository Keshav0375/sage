# OPTIONS: proposal B, lens "cost and simplicity, one engineer runs it" (2026-12-25)
Tags: [D n] = evidence/aws-data.md line n, [C n] = aws-compute-edge.md, [K n] = kong-openai-langfuse.md, [G n] = gaps.md (all SOURCED). Every other number is ESTIMATE: arithmetic beside it, or a setting I chose.
Idea: OpenAI is 88-99% of the bill and the real capacity limit. So spend engineering on tokens, money guards and recovery. Add no moving part that Postgres or OpenAI already provides.

## Load and assumptions
- Peak L1/L2/L3 = 1/10/50 QPS; questions per month = QPS x 198,000 = 198k / 1.98M / 9.9M (design-frame). 0% cache hits, 0% refusals.
- Stream 10.7 s + ~1.6 s before it (12.2 p50 1.57 s): streams in flight = QPS x 12.3 = 12 / 123 / 615.
- ASSUMPTION: monthly users 300 / 3,000 / 15,000; availability target 99.5% in business hours (0.5% x 264 h = 1.3 h/month); one region; data in prod is real, demo data is synthetic.

## Shape (same code; demo and prod differ by config and Terraform variables)
```
browser -> CloudFront+WAF -HTTPS-> ALB (public) -> ECS service "app", N identical tasks, 2 AZ
                                                    task: kong | api (1 process per vCPU) | worker
  api --localhost /llm/*--> kong --> OpenAI
  api --> RDS PG17 Multi-AZ: data, vectors, FTS, budgets, idempotency, ingest_jobs, outbox
  api --> ElastiCache Valkey (primary+replica): answer cache, SSE turn stream, rate counters. Nothing else.
ingest = ecs run-task (kong sidecar with its OWN OpenAI project key) -> S3, RDS
```

## 1. Redis engine and form
- Choice: Valkey. Prod: one replication group, primary + 1 replica Multi-AZ, TLS + auth, default `volatile-lru` [D32]. Demo: `valkey` container in the app task and in compose (maxmemory 128 MB), $0 extra. Not serverless (no eviction control [D37]).
- Uses (all have a TTL, all disposable; tenant/user ids come from the verified principal; no text or raw PII in keys):

| Use | Key | TTL | Redis down |
|---|---|---|---|
| answer cache | `fa:ac:{tenant}:{sha256}` (12.6 key fields) | 24 h | miss |
| SSE turn stream | `fa:turn:{tenant}:{turn_id}` | 10 min | live stream unaffected; resume replays the saved message, else retryable error |
| rate counters | `fa:rl:{tenant}[:{user}]:{minute}` | 2 min | fail open; WAF rule and Postgres budget still hold |
- Number: Valkey is 20% cheaper than Redis OSS per node [D8][D111]. Usable memory = maxmemory x 0.75 [D34]: micro 0.40 GB, small 1.10 GB, medium 2.49 GB [D17]. Need (answers 4 KB, streams 8 KB): L1 36+5 MB, L2 360+48 MB, L3 1.8+0.24 = 2.04 GB.
- Kong never talks to Redis, so unproven Kong 3.9 + Valkey support [G16] does not matter.
- Failure: failover takes seconds [D28]; client timeout 50 ms, then the "Redis down" column; `/readyz` does not depend on Redis. Eviction of any key is harmless, so one node with one policy is enough and a second cluster (vendor advice for allkeys-lru [D36]) is not needed.

## 2. Answer cache: move to Redis
- Choice: move; drop table `answer_cache` and its grants. A hit still re-reads cited chunks under RLS and re-runs verifiers. No single-flight lock, no semantic cache.
- Number: at L3 it removes 9.9M/22 = 450k inserts plus 450k deletes per day of Postgres churn; TTL is native.
- Fail: down = miss. Erasure: the erase job SCANs [D42] and deletes the tenant's whole `fa:ac:{tenant}:*` (public document: `fa:ac:*`), and bumps `corpus_epoch`. No reverse index.
- Demo/prod: same code.

## 3. Model capacity control
- Choice: protect tokens, not slots. (a) Slots per process as a memory guard, `LLM_MAX_INFLIGHT=100`; not shared (a shared slot needs leases when a task dies). (b) No Redis token bucket: every OpenAI response carries the org's remaining tokens [K51] (pass-through Kong UNCONFIRMED; fallback: 429 retry-after). (c) Shed ladder when remaining < 20% or on 429/`slow_down`: skip rerank, then terra -> luna, then retrieval-only. (d) Breaker per process. (e) Ingest and evals use separate OpenAI projects with project limits [K46][K47]. (f) Kong `/llm/*` rate limit stays `local`, set high, as a runaway-loop guard only. Kong retries 0.
- Number: 8 slots = 8/10.7 = 0.75 QPS. L3: 24 processes x 100 = 2,400 slots for 615 streams. Breaker: L3 2 QPS per process trips in 2.5 s, L1 (0.5 QPS) in 10 s; sharing would add Redis to the failure path for no gain.
- Tier: monthly usage cap Build $500, Launch $5,000, Grow $200,000 [K36]: L1 needs Launch ($100 bought), L2 and L3 need Grow ($500 bought). Grow TPM 40M terra, 180M luna [K42]; L3 uses 50x60x6.9k = 20.7M and 50x60x18.3k = 54.9M.
- Ramp: above 1M input TPM, +50% per 15 min [K50]. L2 terra 3.66M needs 4 steps = 60 min; L3 18.3M needs 8 = 2 h (ASSUMPTION: counted per model; scope not documented [G9]). The shed ladder covers the morning; ask OpenAI about a higher ramp before L2.
- Fail: OpenAI down = retrieval-only passages. Fix `websearch_to_tsquery` (all words): when the dense leg is missing, run an OR query. Demo: Build tier, same code.

## 4. Budgets
- Choice: Postgres, not Redis. `llm_ledger.tenant_id`; `tenant_budget(tenant_id, month, limit_usd, used_usd)`. Before the first model call: `UPDATE ... SET used=used+0.015 WHERE tenant_id=? AND month=? AND used+0.015<=limit RETURNING` (own short tx, the row lock ends the race). Settle the difference with the ledger insert. No global row: sum of tenant limits is the global budget; OpenAI project hard limit and alerts above it [K69].
- Number: reserve $0.015 >= worst case (4.3k x $1/M + 1,200 x $5/M + rerank $0.002 = $0.0123) [K55][K56]. L3: 2 x 50 = 100 updates/s across tenant rows; per-question cost O(1) instead of 3 SUMs over up to 29.7M rows.
- Fail: tenant over limit = retrieval-only for that tenant only. Crash between reserve and settle over-counts (safe); a nightly worker job resets `used` from the ledger. Postgres down = 503 anyway. The OpenAI hard limit is not instantaneous [K69].
- Demo: one tenant limit set so the total stays $25. Prod: limit per tenant contract, alarm at 80%; the $25 stop is removed.

## 5. Rerank token cost
- Choice: 15 candidates instead of 30, shipped only if the eval ladder stays within 2 points of 30 (same rule as 05-1 5.14); else 30 truncated to 300 tokens. Refit gate thresholds (needed anyway, 12.11). No "only when needed" heuristic.
- Number: 18k -> ~9.2k input: saves $0.0009 per question = $178 / $1,782 / $8,910 per month; Build luna ceiling 1.8 -> 3.5 QPS; L1 luna input 1x60x9.2k = 0.55M, under the 1M ramp line.
- Also: stop paying for unwanted cache writes. By default writes are implicit and bill input at 1.25x [G4]. Send `prompt_cache_options.mode="explicit"`: terra with one breakpoint after the static policy, rerank with none [G5]. Left on default: +$0.00153 per question = +$303 / $3,030 / $15,147 per month. Kong pass-through is one more S-K1 check.
- Fail: rerank timeout/429 = RRF order AND a dense-similarity floor gate (bottleneck B2). Demo/prod: same setting. The cost table below is the upper bound (30 candidates).

## 6. Task shape
- Choice: keep one task definition (kong, api, worker); run N copies. api runs one process per vCPU. Only one worker relays at a time (`pg_try_advisory_lock`), so outbox order holds. Edge and model Kong stay together.
- Number: ~200 ms CPU per turn (140 ms design-frame + 60 ms Kong/TLS/parse) -> at 60% CPU: 3 QPS per 1 vCPU, 6 per 2 vCPU. L1 2 x 1 vCPU/2 GB. L2 4 x 2/4 (lose one AZ: 2 tasks = 12 QPS >= 10). L3 12 x 2/4 (50/6 = 8.3; lose one AZ: 36 QPS until autoscale adds, max 18).
- Scaling: CPU target 50% [C16] plus a scheduled floor before business hours (cooldown is 300 s [C20]); off-hours min 2.
- Fail: a task dies -> ALB drops it, open turns get `UPSTREAM_INTERRUPTED`, client retries. Demo: 1 task. Memory with 2 Presidio processes in 4 GB is unmeasured: load test first, 8 GB costs +4 x $0.00356/h [C7].

## 7. Database
- Choice: RDS PG17 Multi-AZ: L1 db.t4g.medium, L2 db.m7g.large, L3 db.m7g.xlarge. No RDS Proxy: `set_config(..., true)` pins [D73] (cost, no multiplexing). Backups 7 days + PITR; deletion protection; monthly-run restore drill workflow (quarterly). `SET LOCAL hnsw.iterative_scan = relaxed_order` [D84]. No partitions, no read replica.
- Number: HNSW is not the sizing driver: halfvec 1024 = 2,056 bytes [D82], 100k chunks ~0.26 GB with graph. Failover 60-120 s [D60]; RPO 0 for AZ loss, <= ~5 min for logical damage [D62]. Connections: code has pool 5 + overflow 10 per process (backend/src/db/session.py:14-15): L1 2x30 = 60, L3 12x45 = 540, max 18x45 = 810; default max_connections = memory/9531392 [D58] (~1,700 on 16 GiB). gp3 below 400 GB = 3,000 IOPS [D55].
- Erasure after restore: also write each erasure tombstone (hashes only) to the S3 persist bucket; the restore runbook replays `erase_subject` for all newer tombstones before traffic. Backups keep erased data <= 7 days: say so.
- Fail: failover = 503 for 1-2 min, app reconnects. RLS post-filter starving a small tenant [D87][D90]: measure recall per tenant; partition by tenant only then. Demo: db.t4g.micro single-AZ, retention 0 (as today).

## 8. SSE
- Choice: resume buffer in a Redis stream [D41] (`XADD`/`XREAD`); Postgres keeps only the seq-0 idempotency row and the final message. Ownership is checked on that row under RLS before reading Redis. Deregistration delay 120 s (default 300 s [C33]), stopTimeout 120 s [C23]: drain comes before SIGTERM [C24]. No scale-in protection (blocks deploys [C22]). Ping every 15 s stays.
- Number: removes 1,250 inserts/s and ~247M rows/month at L3. Longest turn ~30 s < 120 s. Ping 15 s < CloudFront per-packet timeout 30 s [C40][C43]; no total limit by default [C44]; ALB idle 300 s (arch 4.2; default 60 s [C37]).
- Fail: producer task dies -> no entry for 30 s -> `error` retryable. SSE through CloudFront by name is unproven [C47]: spike S-A1 stays. Demo/prod: same.

## 9. Edge
- Choice: remove Kong `rate-limiting` from `/v1/*`: Kong cannot verify the JWT, `limit_by header` stores the raw token and lets the client choose the bucket [K18], and no CDN+LB IP recipe exists [K33]. WAF rate rule per IP as flood backstop (window 60-600 s [C62]); per-user and per-tenant limit in api after JWT verify (Redis INCR). Encrypted origin: own domain + ACM certificate on the ALB, CloudFront origin HTTPS-only (self-signed not allowed [C56]).
- Number: 6/min/user; 120/min/tenant at L1 (set per contract); WAF 2,000 per 5 min per IP (a 30-user office at 2 q/min = 300).
- Fail: Redis down = WAF only; money is still capped by decision 4. The api counter is a fixed window like Kong's [K20], so up to 2x bursts at a boundary; Kong's fail-open `fault_tolerant` [K16] no longer matters here (only a `local` guard is left). Demo: HTTP origin, synthetic data only.

## 10. Ingest
- Choice: keep `ingest_jobs` + `SKIP LOCKED` as the queue (no SQS, no Redis queue); scheduled run-task off-hours; second OpenAI project key in the ingest Kong sidecar with project TPM set to ~20% [K46][K47] (whether org caps it: not stated).
- Number: 100k chunks x 512 = 51M tokens x $0.02/M = $1.02 [K57]; at 2M TPM about 26 min. Chat keeps ~80% of embedding TPM.
- Fail: job stays `queued`, rerun is idempotent. Each publish invalidates the answer cache (epoch), so publish off-hours. Demo/prod: same.

## 11. Deploy, load test, observability, alarms, on-call
- Deploy: build images once; `env-up` demo + smoke + release gate is the staging step; then a manual `deploy-prod` workflow: expand-only migration run-task, ECS rolling (min 100% / max 200%), circuit breaker and alarm rollback [C25][C26]. No blue/green.
- Load test: one script against a temporary env whose Kong points at a stub OpenAI that streams for 10.7 s (0 tokens billed); run before each load step at 1.5x peak, with a task kill and a Redis failover.
- Observability: CloudWatch, logs 30 days, 12 alarms (5xx, healthy hosts, TTFT p95, 429s, breaker, tenant budget 80%, RDS CPU/storage/connections, Redis memory, outbox age, month spend). Langfuse Core with trace-id sampling 10/10/2% in SDK [K96] and a matching `sample_rate` in the Kong plugin.
- On-call: one person, alarms by email/phone, business hours. OpenAI has no SLA for this use [K75] (measured 99.92% [K76]).
- Number: at 100% sampling 12 units x 198k = 2.4M units/month at L1; Hobby 50k [K81] lasts 70 minutes. Fail: tracing drops never block calls. Demo: Hobby, 100%.

## 12. Demo destroy tools away from prod
- Choice: prod is a separate AWS account on the paid plan [C79] (the free plan account closes after 6 months [C77][C78]). Demo OIDC roles, reaper, `env-down`, `aws-nuke` exist only in the demo account. Plus RDS deletion protection, Terraform `prevent_destroy`, and a preflight that refuses destroy when account id = prod.
- Number: $0 for a second account; one mistake it prevents is total loss. Fail: a wrong variable cannot reach prod without prod credentials.

## Topology per load step
| | L1 | L2 | L3 |
|---|---|---|---|
| tasks (peak / off) | 2 x 1 vCPU/2 GB / 2 | 4 x 2/4 / 2 x 2/4 | 12 x 2/4 / 2 x 2/4 (max 18) |
| task-hours per month | 2x730 = 1,460 | 4x264 + 2x466 = 1,988 | 12x264 + 2x466 = 4,100 |
| RDS Multi-AZ, gp3 | t4g.medium, 50 GB | m7g.large, 100 GB | m7g.xlarge, 200 GB (autoscaling on) |
| Valkey, 2 nodes | t4g.micro | t4g.small | t4g.medium (2.04 of 2.49 GB: alarm; cut TTL to 12 h if hit) |
Network (all): 2 AZ; tasks in public subnets with public IPv4, inbound from ALB only; RDS and Valkey private; no NAT (saves $0.045/h = $33/month each [C12]); S3 gateway endpoint.

## Monthly cost, prod, 730 h (USD; OpenAI assumes the explicit cache breakpoints of decision 5)
| AWS line | arithmetic | L1 | L2 | L3 |
|---|---|---|---|---|
| Fargate ARM | task-h x $0.0395 (1/2) or $0.079 (2/4) [C6][C7] | 57.67 | 157.05 | 323.90 |
| public IPv4 | (task-h + 2x730 ALB) x $0.005 [C11] | 14.60 | 17.24 | 27.80 |
| ALB hours | 730 x $0.0225 [C30] | 16.43 | 16.43 | 16.43 |
| ALB LCU | 0.2 / 1 / 3 LCU (ESTIMATE) x 730 x $0.008 [C31] | 1.17 | 5.84 | 17.52 |
| RDS instance | 730 x $0.129 / $0.337 / $0.674 [D48][D49][D50] | 94.17 | 246.01 | 492.02 |
| RDS gp3 Multi-AZ | 50/100/200 GB x $0.23 [D54]; backups within free 100% [D63] | 11.50 | 23.00 | 46.00 |
| ElastiCache | 2 x 730 x $0.0128 / $0.0256 / $0.052 [D8][D9][D10] | 18.69 | 37.38 | 75.92 |
| WAF | $5 + 3 x $1 + 0.4/4/20M req x $0.60/M [C59-61] | 8.24 | 10.40 | 20.00 |
| CloudFront | first 10M req, 1 TB free [C51]; L3 10M x $0.01/10k [C50] | 0.00 | 0.00 | 10.00 |
| CloudWatch logs | 1/10/50 GB x ($0.50 + $0.03) [C66][C67] | 0.53 | 5.30 | 26.50 |
| metrics, alarms | 15 x $0.30 + 12 x $0.10 [C68][C69] | 5.70 | 5.70 | 5.70 |
| Cognito Essentials | MAU over 10,000 x $0.015 [C73][C74] | 0.00 | 0.00 | 75.00 |
| S3, ECR, Athena, SNS, domain, cross-AZ data, WAF managed-rule fees, ElastiCache snapshots | not priced | - | - | - |
| **AWS subtotal** | | **228.70** | **524.35** | **1,136.79** |

| OpenAI line (per question x 198k / 1.98M / 9.9M) [K55-57] | | L1 | L2 | L3 |
|---|---|---|---|---|
| terra fresh input | 4.3k x $1.00/M = $0.0043 | 851.40 | 8,514.00 | 42,570.00 |
| terra cached input | 1.8k x $0.05/M = $0.00009 | 17.82 | 178.20 | 891.00 |
| terra output | 800 x $5/M = $0.0040 | 792.00 | 7,920.00 | 39,600.00 |
| luna rerank input | 18k x $0.10/M = $0.0018 | 356.40 | 3,564.00 | 17,820.00 |
| luna rerank output | 300 x $0.50/M = $0.00015 | 29.70 | 297.00 | 1,485.00 |
| embeddings (query) | 40 x $0.02/M | 0.16 | 1.58 | 7.92 |
| **OpenAI subtotal** | | **2,047.48** | **20,474.78** | **102,373.92** |
| Langfuse Core (other SaaS) | $29 + overage $8/$7 per 100k [K82][K83] | 40.01 | 197.32 | 197.32 |
| **TOTAL (AWS + OpenAI + Langfuse)** | | **2,316.19** | **21,196.45** | **103,708.03** |
Demo: today's cost (~$30 AWS per 160 h, 14.7 ADR-052 ESTIMATE); Valkey sidecar adds $0. Do not buy Savings Plans or Reserved nodes until 3 months of steady load (Fargate 1 year saves up to ~17-26% [C9]).

## design-frame.md arithmetic check
- Correct: 198,000 per month; the $0.0104 sum of its own rates; 0.75 QPS; luna 1.8 QPS; $25 = 2,400 answers = 40 min; 4,200 units-limited questions; 140 ms -> ~4 QPS; 1,250 inserts/s.
- Missing: terra Build TPM 1.0M [K40] breaks at 1.0M/60/6.9k = 2.4 QPS, right after luna; monthly usage caps (B1); ramp limit.
- Wrong: $0.0104 assumes fresh input at 1.0x. On default settings it is billed as cache write at 1.25x [G4], terra and rerank: $0.0119 per question (+15%). The table below holds only with explicit breakpoints (decision 5).
- Understated: the spend SUM. 6M rows summed 3 times per question at 10 QPS is not "hundreds of ms"; at ~1 s per scan it needs ~30 cores, so it fails outright.
- Soft: 140 ms CPU comes from stage budgets, not measurements; 2 questions per minute per active user is heavy.

## 3 bottlenecks design-frame.md misses
- B1. OpenAI monthly usage cap per tier [K36]: L1 $2,047 > Build $500; L2 $20,475 > Launch $5,000. Hitting it is a mid-month outage, whatever TPM says. Fix: buy credits for the next tier before the step; alarm at 70% of cap.
- B2. Losing rerank removes the confidence gate: with no rerank score the gate "answers with reason DEGRADED and no score check" (12.11). Load, the 700 ms timeout or shedding then turns refusals into answers. Fix: fitted top-1 cosine floor when rerank is absent (fit_gate.py), below it refuse.
- B3. DB connections against streams: 15 per process (above). If any transaction spans the model stream, capacity = 15/10.7 = 1.4 QPS per process. Rule: short transactions only, none open across an OpenAI call; test by asserting pool checked-out = 0 while streaming.

## Not built now (trigger)
- RDS Proxy (app sets tenant with SET LOCAL only, and connections > 70% of max). Read replica (DB CPU > 60% at peak after query tuning). Tenant partitions (per-tenant recall@10 drops).
- Single-flight lock (> 5% of answers duplicate an in-flight key). Semantic cache (hit rate < 10% and judged mismatch solved). Shared Redis slots/TPM bucket (429s > 1% despite headers). Shared breaker (more than ~100 processes).
- Splitting Kong or worker into own services (their CPU > 30% of the task, or they need different scaling). SQS (ingest backlog > 1 night). Kafka, Kubernetes, microservices (no number justifies them). Second region (contract demands RTO < 4 h for region loss). Savings Plans (3 months steady).
- Second model provider or non-OpenAI reranker (OPEN for Keshav). Recommendation: not now; revisit if OpenAI outages exceed 1.3 h/month or a customer contract requires it. Retrieval-only is the fallback.

## Failure modes not covered above
- 10x load: L1->L2 without config change hits tier cap and tasks max: rate limits return 429, budgets bound money. Bad input: 16 KB cap, Presidio fail closed (unchanged). Region loss: service down; rebuild from Terraform + cross-region snapshot copy is NOT included (ask).
## Cost drivers, operating burden, what this makes hard later
- Drivers: terra input+output ($0.0084 of $0.0103, 81%), then rerank. Best levers: shorter passages/history, prompt-cache hits, fewer quote tokens. Infrastructure tuning cannot matter much.
- Burden: 1 service, 1 database, 1 cache, about 4-8 h/month ESTIMATE (patching, restore drill, alarms, cost review).
- Harder later: Postgres budgets limit very high per-tenant write rates; one task shape couples Kong, api, worker scaling; ECS single-region layout.
- Risks: terra token rate and p95 8 s unmeasured; Kong header pass-through (S-K1); CPU per turn unmeasured, so task counts may be off by 2x (cost effect small: Fargate <= $324).
## Questions for Keshav (conservative default used)
Own domain for prod HTTPS (default: yes). Langfuse Core lacks listed SOC2; Pro $199 has it [K82][K85] (default: Core). Turn and message retention period (default: keep 90 days, ASSUMPTION). Cross-region backup (default: no).
