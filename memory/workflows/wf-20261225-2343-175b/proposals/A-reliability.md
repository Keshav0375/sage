# Proposal A: arch v3.2 through the lens "reliability and scale" (a proposal, not a decision)

Labels: `[Dn]` `[Cn]` `[Kn]` `[Fn]` = SOURCED, line n of evidence/aws-data.md, aws-compute-edge.md, kong-openai-langfuse.md, design-frame.md; `[arch x]` = arch section. **Every number without a tag is ESTIMATE** (arithmetic inline, or a chosen setting).

## 0. Requirements and estimate
- Peak L1/L2/L3 = 1/10/50 QPS; questions per month 198k / 1.98M / 9.9M (QPS x 0.25 x 22 x 36,000) [F6-F7].
- ASSUMPTION targets: 99.9% "answer or passages" (43 min/month), 99.5% full answer; RPO 5 min (logical), RTO 2 min (AZ) and 2 h (restore); TTFT p95 < 3.5 s, full p95 < 8 s (at risk) [arch 12.2]; one on-call person; 2 AZ.
- Open turns at peak = QPS x (1.6 s before model + 10.7 s stream [F11]) = 12 / 123 / 615. OpenAI requests/s = 3 x QPS = 3 / 30 / 150. Browser egress = QPS x 10 KB = 0.5 MB/s at L3.
- Tokens per minute with 15 rerank candidates (decision 5): terra (6.1k in + 800 out) = 0.41M / 4.14M / 20.7M; luna (9k + 150) = 0.55M / 5.49M / 27.5M.

```
Browser -> CloudFront + WAF(per-IP rate) -> VPC origin, HTTPS -> internal ALB
  -> [api service, N tasks: kong sidecar (edge /v1 + egress /llm) <-> api, 2 processes]
        api -> Valkey STATE (primary+replica, noeviction): SSE stream, token buckets, budgets, user limits
        api -> Valkey CACHE (1 node, allkeys-lru): answer cache
        api -> RDS PG17 Multi-AZ (app pool, no proxy): RLS, pgvector+FTS, messages, ledger, rollup, jobs
        kong -> OpenAI (terra, luna, embeddings; store=false) ; kong -> Langfuse (10% sample)
  [worker service, 1 task: outbox relay, turn sweeper]   [run-tasks: migrate, ingest, erasure, restore test]
  S3: bronze, events, erasure ledger copy                 GitHub OIDC -> separate prod account
```

## 1. Redis engine, form, uses
- **Choice:** Valkey 7.2+, node-based, cluster mode off, TLS required, at-rest on, one RBAC user per process [D19, D21-D24]. Two replication groups, because one node has one eviction policy [D35, D36]. Not serverless: no eviction choice [D37]. Kong does **not** use Redis (decision 9), so unconfirmed Kong-on-Valkey support [K25] does not matter.
- **Number:** Valkey node is 20% cheaper than Redis OSS [D8]; state at L3 = 15 min x 50 QPS x 10 KB = 450 MB, fits m7g.large [D11]; ~36 ops/turn x 50 = 1,800 ops/s.

| Use | Group | Key (no personal data, ids are uuids) | TTL | When Redis is down |
|---|---|---|---|---|
| answer cache | cache | `ac:{tenant}:{sha256}` | 24 h | miss |
| SSE events | state | `sse:{tenant}:{turn_id}` | 15 min | live stream continues; no mid-turn resume |
| token buckets | state | `tpm:{model}`, `tpm:{model}:{tenant}` | 2 min | static local share: 0.85 x limit / max tasks |
| budgets | state | `bud:{tenant}:{yyyymm}`, `bud:global:{yyyymm}` | 40 d | check Postgres rollup row |
| user rate limit | state | `rl:u:{tenant}:{user_id}` | 2 min | in-process bucket |

- **Fails:** replica takes over in seconds [D28]; every call has a 50 ms timeout and the fallback above. Alarm on any eviction in STATE, and memory > 70% (25% stays reserved [D34]).
- **Demo / prod:** demo = one cache.t4g.micro for both groups, $0.0128 x 160 h = $2.05 [D8] (managed, not a sidecar: run-tasks must reach it for erasure; same TLS/RBAC path as prod). Add ElastiCache to sweep [arch 14.6]; spike free-plan availability, fallback a task container. Prod = two groups.

## 2. Answer cache
- **Choice:** move to Redis CACHE; drop the Postgres table. Same key fields and same re-verification under RLS on every hit [arch 12.6]. Erasure deletes all `ac:{tenant}:*` by SCAN (all tenants for a public document); no reverse index, which LRU could evict and orphan an entry.
- **Number:** L3 writes 450k entries/day (9.9M / 22) x 6 KB = 2.7 GB/day of churn that leaves WAL, standby and vacuum.
- **Fails:** miss, so full price (already the 0% base case [F10]). **Demo / prod:** same code.

## 3. Model capacity: slots, token rate, breaker, ingest
- **Choice:** (a) *Token rate shared* in Redis: one Lua bucket per model; reserve input + 1,200 max output before the call, settle from `usage`; refill 0.85 x tier TPM; one tenant max 50%. (b) *Slots per process*: 50 open turns (100/task), 2 s queue then 429 BUSY; replaces `LLM_MAX_INFLIGHT=8`. A shared slot leaks when a task dies, and OpenAI limits tokens, not concurrency [F32]. (c) *Breaker per process*, 5 failures/30 s: at L3 36 processes waste at most 36 x 5 = 180 failing calls per outage, and no bad task or Redis fault opens it for all. 429 goes to the bucket, not the breaker. (d) Ingest, eval, contextual prefix take tokens only when the bucket is > 40% full. SDK retries off [K52]; failed calls count against limits [K49].
- **Number:** 8 / 10.7 s = 0.75 QPS today [F16]. Reserve 7.3k x 600/min = 4.4M terra TPM at L2, above Launch 4M [K41]: **Grow** (40M terra, 180M luna [K42]) is required at L2 and L3; Launch at L1 (monthly cap, section B1).
- **Ramp rule** [K50] (above 1M input TPM, +50% per 15 min, 429 slow_down; ASSUMPTION per model): L2 luna 1M -> 5.4M needs 5 steps = 75 min, terra 1M -> 3.66M 4 steps = 60 min; L3 luna 27M 9 steps = 135 min, terra 18.3M 8 steps = 120 min. The bucket caps refill at max(1M, 1.5 x last 15-min peak). Excess rerank -> RRF (see B2); excess terra -> queue, then BUSY. A sharp 9:00 peak **cannot** be served in full; ask OpenAI about reserved capacity.
- **Fails:** terra 5xx -> one retry, luna, passages [arch 12.4]. **Demo / prod:** same code; demo limits from env, Build tier.

## 4. Budgets
- **Choice:** add `tenant_id` to `llm_ledger`; rollup row `tenant_spend(tenant, month)` updated in the ledger transaction; `tenants.monthly_budget_usd`. Before a turn, one Lua step reserves $0.014 on tenant and global keys, or refuses; settle after. Worker resets Redis from the rollup every 60 s (never `SUM`). Tenant at 100% -> passages only for that tenant; alerts 50/80/100%; daily cap 3 x average day. OpenAI project hard limit as backstop [K69].
- **Number:** $25 stop = 2,400 answers = 40 min at 1 QPS [F18]. Prod global stop = 1.3 x forecast: $2.4k / $24k / $121k. Max reserve = 6.1k x $1/M + 1.2k x $5/M + rerank $0.001 = $0.013.
- **Fails:** Redis down -> read rollup (overspend bounded by open turns x $0.014 = at most $9 at L3). Failover can lose last writes; the 60 s reset repairs. Postgres down -> 503 anyway.
- **Demo / prod:** demo keeps $25 global, same code; prod per tenant + global.

## 5. Rerank token cost
- **Choice:** 15 candidates instead of 30 (already arch's fallback [arch 12.2]); still every uncached question, because the confidence gate needs the score. Release condition: recall@6 and refusal precision within 2 points on the golden set, else 30.
- **Number:** luna 18.3k -> 9.15k per question; Build limit moves 1.8 -> 3.6 QPS (2.0M / 60 / 9.15k; Build [K40]); cost $0.00195 -> $0.000975. Keeping 30 adds $193 / $1,931 / $9,653 per month.
- **Fails:** 700 ms timeout or 429 -> RRF order, gate as in B2. **Demo / prod:** same `RERANK_CANDIDATES=15`.

## 6. Task shape, size, scaling
- **Choice:** api service = kong sidecar + api, 2 vCPU / 4 GB [C8], 2 processes; Presidio and verifiers in a thread/process pool, off the event loop. Worker = own service, 1 vCPU / 2 GB, one task (auto-replaced; lag only). Keep relay order with a transaction advisory lock so a deploy overlap cannot reorder [F28]. No split of edge and model Kong: N tasks behind the ALB isolate one overload.
- **Number:** CPU per turn 200 ms (140 Presidio/verify [F20] + 60 kong, JSON, SQL client). One task at 60% = 1.2 / 0.2 = 6 QPS. Survive one AZ (double): L1 2 (HA floor), L2 ceil(10/6 x 2) = 4, L3 50/6 x 2 = 16.7 -> 18.
- **Scaling:** target tracking on CPU 50% and open turns per task 60 (scale out on any, in on all [C16]); scheduled scale-out before business hours (cooldown 300 s [C20]). Not ALB request count, so blue/green stays possible [C18].
- **Fails:** task loss -> its turns end, client resumes or retries; ECS replaces. **Demo / prod:** demo one task 1 vCPU / 2 GB with kong, api, worker; prod above.

## 7. Database
- **Choice:** RDS PG17 Multi-AZ: t4g.medium / m7g.large / m7g.xlarge [D48-D50]; app pool 10 per process; **no RDS Proxy** because `set_config(..., true)` pins [D73], so it would not multiplex. A connection is never held across a model stream. gp3 50 / 250 / 1,000 GB. Backups 14 days with PITR (5-minute log upload [D62]), deletion protection, final snapshot, monthly restore test.
- **Number:** connections 2x2x10 = 40, 4x2x10 = 80, 18x2x10 = 360; default max ~ 8 GiB / 9,531,392 = 900 on m7g.large [D58]. HNSW at 100k chunks = (2,056 B vector [D82] + ~450 B links) x 100k = 250 MB per generation, fits 4 GiB. L3 CPU: 50 x 20 ms search (unmeasured) + 50 x 20 small queries x 1 ms = 2 vCPU busy, so 4 vCPU. Growth 8 KB/question = 1.6 / 16 / 79 GB per month.
- **RLS and ANN:** `SET LOCAL hnsw.iterative_scan=relaxed_order` [D83-D87]; upgrade to pgvector >= 0.8 as shipped [D67].
- **Erasure after restore:** write each tombstone (hashes only) to versioned S3 **before** erasing; after any restore run `erasure-replay` and keep `/readyz` red until done. This reverses part of ADR-047.
- **Fails:** failover 60-120 s [D60] -> 503, clients retry. **Demo / prod:** demo t4g.micro single-AZ, backups 0, as today; prod above.

## 8. SSE
- **Choice:** events go to a Redis Stream (XADD; resume = XREAD) after an ownership check on the Postgres turn row under RLS. Postgres keeps the idempotency row, and the released text appended per verified sentence (what a user saw must not live only in Redis).
- **Number:** 25 inserts/turn = 1,250/s [F22] -> about 10 small writes/turn = 500/s at L3 with no per-event index churn. Longest turn 4 s + 2 s queue + 1,200 tok / 80 = 21 s.
- **Deploy and scale-in:** deregistration delay 60 s (default 300 [C33]) drains before SIGTERM [C24]; stopTimeout 30 s. No scale-in protection (it blocks rolling deploys [C22]). Pings every 15 s stay under CloudFront's 30 s per-packet timeout [C40, C43]. CloudFront does not retry POST [C45]; SSE behaviour is not documented [C47]: spike S-A1 stays.
- **Fails:** producer dies -> lease expires, replay sends `UPSTREAM_INTERRUPTED` retryable; sweeper marks the turn interrupted. **Demo / prod:** same code.

## 9. Edge: rate limit and origin
- **Choice:** three layers. WAF rate rule per IP, 3,000 per 300 s (an office of 100 users x 2/min x 5 = 1,000) [C62]. Kong `local`, `limit_by: service`: an overload fuse per task, 600/min. api, after JWT verify: 6/min per user and a per-tenant rate in Redis. Kong never keys on the Authorization header (it stores the raw value [K18]) nor on IP (NAT, and raw IP in the Redis key); so no `trusted_ips` recipe is needed [K33].
- **Origin:** CloudFront VPC origin to an internal ALB, no extra cost [C52-C53], **and** an HTTPS listener with an ACM certificate on an own domain [C56]. Tasks keep public IPs for egress, inbound only from the ALB; no NAT (2 x $32.85 + data [C12-C13]).
- **Fails:** windows are approximate [C63] and fixed [K20]; Redis down -> in-process user limit. **Demo / prod:** demo keeps the public ALB fallback; its HTTP origin is accepted only for synthetic data. Prod as above.

## 10. Ingest
- **Choice:** queue = existing `ingest_jobs` table (SKIP LOCKED, lease on `claimed_at`, 3 attempts, then `failed` + alarm); run-tasks, 1 to 4 in parallel. No SQS, no Redis queue. Low-priority tokens (decision 3); small commits; index builds off-hours.
- **Number:** 100k chunks x 512 = 51M tokens at half of Launch 5M TPM [K41] = 21 min; query embeds at L3 use only 50 x 60 x 40 = 0.12M TPM.
- **Fails:** task dies -> lease expires, job re-claimed; same bytes are a no-op [arch 5.5]. **Demo / prod:** demo manual run-task; prod scheduled run-task.

## 11. Deploy, load test, observability, on-call
- **Choice:** rolling deploy, min healthy 100%, circuit breaker and alarm rollback [C25-C26]; manual approval for prod; expand/contract migrations before the service update. Load test: 1.5 x the step for 30 min against a stub upstream ($0), then 10 min live at 1 QPS (600 x $0.0094 = $6) to measure tok/s, TTFT, 429s. Logs 30 days. Langfuse Core, 10% trace sample [K96], and the Kong plugin must obey the same sample flag; 100% would cost $197 / $1,625 / $7,459.
- **Page on:** 5xx > 2%, TTFT p95 > 3.5 s, budget 80%, OpenAI tier cap 70%, RDS CPU/storage/connections, STATE eviction. Ticket only: outbox lag, breaker open, bucket rejects.
- **Fails:** bad release rolls back automatically; Langfuse down never blocks [arch 12.12]. **Demo / prod:** demo unchanged (destroy and rebuild); prod rolling.

## 12. Guard for prod
- **Choice:** prod is a **separate AWS account** on the Paid plan (Free closes the account [C78-C79]); its own state bucket and OIDC roles; no TTL reaper, `env-down`, `sweep` delete or `aws-nuke` deployed there. Also deletion protection, and each destroy workflow exits unless the caller account id equals the demo id.
- **Number:** one wrong dispatch = 100% data loss; the account boundary costs $0. **Fails:** demo credentials cannot reach prod. **Demo / prod:** two accounts.

## Topology per load step (price basis: 730 h, no scale-in, so an upper bound)
| | L1 | L2 | L3 |
|---|---|---|---|
| api tasks 2 vCPU/4 GB + worker 1/2 | 2 + 1 | 4 + 1 | 18 + 1 |
| RDS Multi-AZ, storage | t4g.medium, 50 GB | m7g.large, 250 GB | m7g.xlarge, 1,000 GB |
| Valkey state (x2) / cache (x1) | t4g.micro / t4g.micro | t4g.small / t4g.small | m7g.large / t4g.medium |
| OpenAI tier | Launch | Grow | Grow |
| Network | 2 AZ; CloudFront, VPC origin, internal ALB; api in public subnets; RDS, Valkey private | same | same |

## Monthly cost (USD)
| Line (arithmetic) | L1 | L2 | L3 |
|---|---|---|---|
| Fargate api, $0.079/h x 730 = $57.67 x 2/4/18 [C6-C7] | 115.34 | 230.68 | 1038.06 |
| Fargate worker, $0.0395 x 730 [C6-C7] | 28.84 | 28.84 | 28.84 |
| Fargate jobs, 20 h x $0.079 | 1.58 | 1.58 | 1.58 |
| Public IPv4, $3.65 x 3/5/19 [C11] | 10.95 | 18.25 | 69.35 |
| ALB hours, 0.0225 x 730 [C30] | 16.43 | 16.43 | 16.43 |
| ALB LCU, 0.5/2/8 x 0.008 x 730 [C31] | 2.92 | 11.68 | 46.72 |
| RDS instance, 0.129/0.337/0.674 x 730 [D48-D50] | 94.17 | 246.01 | 492.02 |
| RDS gp3, GB x 0.23 [D54] | 11.50 | 57.50 | 230.00 |
| Valkey state, 2 x 0.0128/0.0256/0.1264 x 730 [D8-D11] | 18.69 | 37.38 | 184.54 |
| Valkey cache, 0.0128/0.0256/0.052 x 730 [D8-D10] | 9.34 | 18.69 | 37.96 |
| CloudFront, 5 req/question, over 10M free at $0.01/10k [C50-C51] | 0.00 | 0.00 | 39.50 |
| WAF, $5 + 3 rules + $0.60/M req [C59-C61] | 8.59 | 13.94 | 37.70 |
| Logs, 5 KB/question x (0.50 + 0.03)/GB [C66-C67] | 0.52 | 5.25 | 26.23 |
| 30 metrics x 0.30 + 15 alarms x 0.10 [C68-C69] | 10.50 | 10.50 | 10.50 |
| **AWS subtotal** | **329.37** | **696.73** | **2259.43** |
| terra cached in, q x 1.8k x 0.05/M [K55] | 17.82 | 178.20 | 891.00 |
| terra fresh in, q x 4.3k x 1.00/M [K55] | 851.40 | 8514.00 | 42570.00 |
| terra out, q x 800 x 5.00/M [K55] | 792.00 | 7920.00 | 39600.00 |
| luna rerank, q x (9k x 0.10 + 150 x 0.50)/M [K56] | 193.05 | 1930.50 | 9652.50 |
| embed, q x 40 x 0.02/M [K57] | 0.16 | 1.58 | 7.92 |
| **OpenAI subtotal** | **1854.43** | **18544.28** | **92721.42** |
| Langfuse Core, 12 units x 10% sample [F19, K82-K83] | 40.01 | 197.32 | 853.20 |
| **Total** | **2223.81** | **19438.33** | **95834.05** |

Not priced (not in evidence): S3, Athena, ECR, SSM, SNS, data transfer, domain, Route 53. Not in totals: cache-write premium (1.25/M [K55]; if all fresh input is billed so, +$213 / $2,129 / $10,643); regional processing +10% [K61]; history summaries and online judge. Cognito $0 below 10,000 MAU [C74] (assumed 150 / 1,500 / 7,500). Backups $0 within free allocation [D63].

## Check of design-frame.md arithmetic
All seven rows recompute [F16-F22]. What is wrong or missing:
1. **No terra row.** Build 1M / 60 / 6.9k = 2.4 QPS; Launch 4M gives 9.7 QPS, under L2 [K40, K41].
2. Luna row shows only Build; at 30 candidates L2 = 11.0M also exceeds Launch 10M [K41].
3. **No monthly usage cap**: Build $500, Launch $5,000, Grow $200,000 [K36]. L1 already exceeds Build.
4. $0.0104 (exact 0.01034) ignores the cache-write price [K55].
5. 10.7 s is stream time only; an open turn is ~12.3 s. The ~4 QPS CPU row ignores Kong's share, so real capacity is lower.

## Three bottlenecks design-frame.md misses
- **B1. OpenAI monthly cap and terra TPM.** Spend $1.85k / $18.5k / $92.7k against $500 / $5,000 / $200,000 [K36]: L1 needs Launch, L2 needs Grow before launch; L3 is at 46% of Grow, so 2.2 x traffic or a price change stops everything. Alarm at 70%.
- **B2. The confidence gate switches off under overload.** With no rerank score the gate "answers with reason DEGRADED and no score check" [arch 12.11], exactly when luna returns 429 or is ramp-limited: unconfident paid answers reach users. Proposal: passages only when degraded (`GATE_ON_DEGRADED=passages`) until a dense-score threshold is fitted.
- **B3. Unbounded Postgres growth.** 3 ledger rows/question = 30M rows/month at L3; messages + outbox 79 GB/month, ~950 GB a year; no retention or partition exists [arch 5.3]. Add: monthly range partitions for ledger and outbox, delete published outbox after 30 days; message retention is Keshav's and legal's call.

## Not to build yet (trigger that changes it)
- RDS Proxy (connections > 60% of max, after moving to `SET LOCAL` [D72]). Read replica (search CPU > 60% on m7g.xlarge).
- Separate edge and model Kong services (Kong CPU > 30% of a task, or one side starves the other in load test).
- Answer single-flight (> 5% of turns duplicate one still running). Semantic cache (exact hit rate < 10% and an eval shows < 1% false hits).
- SQS or Redis queue (ingest backlog > 1 h). Redis cluster mode (state > 60% memory on m7g.large). Partition `chunks` by tenant (recall@10 for a small tenant drops > 2 points).
- Cross-Region snapshot copy, about $0.02/GB [C71] (a contract or regulator asks for region loss). Savings Plans (3 stable months). ECS blue/green (a rollback takes > 5 min).
- Second provider or non-OpenAI reranker: **open question for Keshav**; recommendation not now; revisit if OpenAI breaks the 99.5% target in 2 months of 3, or rerank p95 > 700 ms at 15 candidates. No uptime SLA found for this tier [K75].
- Langfuse Pro $199 [K82] (a customer asks for SOC 2 [K85]).

## Risks, what it makes harder, open questions
- Unmeasured: terra tok/s (full p95 < 8 s needs ~124 tok/s [arch 12.2]), 20 ms search CPU, 200 ms CPU/turn, quality at 15 candidates, effect of the ramp rule. The load test must close these before launch.
- Harder later: two Valkey groups and an event path split between Redis and Postgres; two accounts to keep in step; no proxy means task count is tied to DB connections; OpenAI stays a single vendor for all four model roles.
- Open: Keshav's availability target and budget; per-tenant budget values; message retention; own domain (needed for decision 9); Grow tier and reserved capacity before L2.
