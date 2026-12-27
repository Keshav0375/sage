# Decision v3.2: production profile, Redis, bottlenecks (2026-12-26)
> Ticket keys in this file are the old numbers (before 2026-12-27). Old to new: `context/finadvisor/epic/ticket-renumber.md`.
Status: CHECKED 2026-12-26. Skeptic round 1 found 3 blocking and 13 minor items; all corrected; recheck 3 = PASS (skeptic-v3.2.md). Nothing is measured yet. Inputs: frame.md, proposals A and B, evidence/*.md.

Labels: `[Dn]` `[Cn]` `[Kn]` `[Gn]` = SOURCED, line n of evidence/aws-data.md, aws-compute-edge.md, kong-openai-langfuse.md, gaps.md.
`[arch x]` = arch section. **Every other number is ESTIMATE** (arithmetic beside it, or a chosen setting). MEASURED: none; no load test has run.

Load steps (ASSUMPTION): L1 / L2 / L3 = 1 / 10 / 50 questions per second at peak = 198k / 1.98M / 9.9M questions a month
(QPS x 0.25 average-to-peak x 22 days x 10 h x 3,600 s). An open turn lasts 12.3 s (1.6 s + 10.7 s stream), so 12 / 123 / 615 turns are open at peak.
Targets (ASSUMPTION): 99.5% full answers, 99.9% "answer or passages"; RPO 5 min; RTO 2 min for a lost zone, 2 h for a restore; one region.
Main finding: OpenAI is 87% to 98% of the bill and the real capacity limit. Money guards, token control and recovery come first; server size second.

## 1. Bottlenecks, ranked by how early and how hard they hit
"Boss" = number in the frame's list. Tickets marked + are new (section 6).

| # | Boss | Limit today | Breaks at | Arithmetic or evidence | Fix | Demo / prod | Ticket |
|---|---|---|---|---|---|---|---|
| 1 | 5 | One $25 monthly stop for all tenants; check, then spend | 44 min at 1 QPS; one tenant stops all | $25 / $0.00937 = 2,669 questions; two checks can pass at once | Atomic reserve per tenant in Postgres (D45) | both; limits differ | E2-T6 |
| 2 | new | OpenAI monthly usage cap: Build $500, Launch $5,000, Grow $200,000 [K36] | Build: 27% into an L1 month | $500 / $0.00937 = 53k of 198k questions | Launch before L1, Grow before L2; alarm at 70% of the cap | prod | E8-T9+, runbook E7-T20+ |
| 3 | 3 | 8 model slots per process | 0.75 QPS | 8 / 10.7 s | 100 slots per process, as a memory guard only | both | E2-T5 |
| 4 | 2 | One task, 1 vCPU / 2 GB, runs all | Any crash or deploy = outage; CPU at 3 QPS (60%) | 200 ms CPU per turn: 1 / 0.2 x 0.6 | N equal tasks in 2 zones; Presidio off the event loop | demo 1 task, prod 2+ | E6-T2, E7-T18+ |
| 5 | 13 | No backup, one zone, no restore test | First disk or operator error = total loss | backup retention is 0 [arch ADR-052] | Multi-AZ, PITR, restore drill, erasure replay (D48) | prod | E7-T17+, E7-T21+, E4-T12+ |
| 6 | 1 | Rerank of 30 candidates: 18.3k luna tokens | 1.8 QPS on Build (2M TPM [K40]) | 2.0M / 60 / 18.3k; at 15 candidates 3.6 QPS | 15 candidates, if the eval holds (D43) | both | E2-T12, E5-T10 |
| 7 | new | terra tokens per minute | 2.4 QPS on Build (1M), 9.7 on Launch (4M [K41]) | TPM / 60 / 6.9k | Tier per step; shed ladder (D43) | both | E2-T5 |
| 8 | new | The confidence gate switches off when rerank is missing [arch 12.11] | Any luna 429 or 700 ms timeout | Unconfident answers reach users exactly under overload | No rerank score = passages only, until a similarity floor is fitted; hard timeout 1,500 ms so that this stays rare (D44) | both | E2-T1, E2-T4, E2-T12, E5-T10 |
| 9 | new | A DB connection held across a model stream (risk) | 1.4 QPS per process | 15 connections / 10.7 s | Short transactions only; a test asserts 0 checked out while streaming | both | E2-T4 |
| 10 | 3 | Limits counted in one process or one Kong | 2 tasks: every user limit doubles | N tasks x limit | User and tenant limits in Redis (D47); slots and breaker stay local, on purpose | both | E2-T14+ |
| 11 | new | Kong cannot verify the token: `limit_by header` stores the raw token and the client picks its bucket [K18]; by IP, one office shares a limit | First real office; any abuser | [K18], [K33] | Limit in the api after the token check; WAF per IP; Kong only as a fuse | both | E2-T14+, E7-T15 |
| 12 | 12 | Langfuse Hobby: 50k units a month [K81] | 69 min at 1 QPS | 50k / 12 units = 4,167 questions | Core plan, 10 / 10 / 2% sample, same flag in the Kong plugin | prod | E2-T8, E8-T5, E8-T9+ |
| 13 | 12 | TTL reaper and destroy tools could reach prod | One wrong dispatch = total loss | - | Separate AWS account; destroy refuses the prod account id | prod | E7-T16+ |
| 14 | 5 | Spend is a SUM over the ledger | About L2 | 3 rows x 1.98M = 5.9M rows per scan | One row per tenant and month, plus one small row per open turn | both | E2-T6 |
| 15 | 7 | Deploys and scale-in cut streams | Every deploy | SIGTERM comes after the drain [C24] | Drain 120 s (longest turn ~30 s), stop timeout 120 s | both | E7-T6 |
| 16 | new | OpenAI ramp rule: over 1M input TPM, at most +50% per 15 min [K50] | L2 mornings | terra 1M to 3.66M = 4 steps = 60 min; luna to 5.4M = 5 steps = 75 min | Shed ladder; ask OpenAI for a higher ramp before L2. Scope per model is NOT documented [G9] | prod | E2-T5 |
| 17 | 7 | Resume events in Postgres | L3 | 25 x 50 = 1,250 inserts/s, 247M rows a month | Redis stream (D46) | both | E2-T4 |
| 18 | 8 | Full answer p95 < 8 s needs ~124 tokens/s [arch 12.2] | Possibly at any load | Speed for terra NOT FOUND [K78] | Measure in the spike; if slower, cut output tokens or change the target | both | E2-T1 |
| 19 | 9 | OpenAI down = passages only | About 35 min a month | 99.92% measured uptime [K76]: 0.08% x 730 h | Accept. When embeddings are also down, search uses OR words, not all words | both | E2-T11; question 1 |
| 20 | 9, 11 | Ingest and evals share OpenAI limits with chat | Each large ingest | 100k chunks x 512 = 51M tokens = 51 min of the whole Build embedding limit | Own OpenAI project and key with a project limit [K46-K47]; run off-hours | both | E4-T2, E5-T11 |
| 21 | new | Default prompt caching bills fresh input at 1.25x [G4] | From the first call | +$0.0013 a question = +$257 / $2,574 / $12,870 a month | Explicit cache mode [G5] (D43) | both | E2-T9, E2-T2, E2-T12 |
| 22 | new | No retention: tables only grow | L3 | 8 KB x 9.9M = 79 GB a month | 90 days of messages (question 5); published outbox 30 days | prod | E4-T13+ |
| 23 | new | CloudFront to ALB is HTTP [arch 4.2] | First real user | Tokens cross that hop unencrypted | Own domain and certificate, HTTPS only [C56] | prod | E7-T19+ |
| 24 | 6 | Answer cache in Postgres | L3 | 450k inserts and deletes a day | Redis (D41) | both | E2-T13+ |

Corrected or dropped from the boss list:
- **6, stampede:** real but not first. Add a single-flight lock when more than 5% of turns duplicate one that is still running.
- **10, edge and model Kong together:** dropped. N equal tasks behind the ALB contain one overload. Split when Kong uses more than 30% of a task's CPU.
- **4, HNSW memory:** not the limit. 100k chunks x ~2.6 KB = 0.26 GB [D82], which fits 4 GB. A second zone and backups matter more.
- **11, no work queue:** `ingest_jobs` with `SKIP LOCKED` is already a queue. It needs a lease, a retry limit and its own OpenAI limit, not SQS.

## 2. Redis
| Form | Demo | Prod |
|---|---|---|
| Engine | Valkey 8 container, in compose and in the one ECS task | ElastiCache for Valkey, node-based, cluster mode off |
| Copies | 1, no disk | primary + replica in 2 zones, automatic failover in seconds [D28] |
| Security | localhost only | TLS required, encryption at rest, RBAC user [D19-D24]; private subnets; only the task security group |
| Eviction | `volatile-lru` | `volatile-lru`, the default [D32]; every key has a TTL |
| Size | `maxmemory 128mb` | t4g micro / small / medium. Need 41 / 408 / 2,040 MB; usable 0.40 / 1.10 / 2.49 GB after the 25% reserve [D17, D34] |
| Cost a month | $0 | $18.69 / $37.38 / $75.92 |

"Redis" in the arch means this Valkey: 20% cheaper per node than Redis OSS [D8], same commands. Not serverless: no choice of eviction [D37]. Kong does not use it, so missing facts about Kong 3.9 with Valkey [G15-G16] do not matter.

**Exactly three uses**
| Use | Key | TTL | Tenant isolation | If evicted | When Redis is down |
|---|---|---|---|---|---|
| Answer cache | `fa:ac:{tenant_id}:{sha256}`, same hash fields as [arch 12.6] | 24 h | Tenant from the verified token. Every hit re-reads the cited passages under RLS and re-runs the verifiers | miss | miss: full price, correct answer |
| Request limits | `fa:rl:{tenant_id}:{user_id}:{minute}`, `fa:rl:{tenant_id}:{minute}`; INCR + EXPIRE | 2 min | Internal uuids from the token | one window restarts | allow (fail open) and alarm. WAF, slots and the Postgres budget still hold |
| SSE resume stream | `fa:turn:{tenant_id}:{turn_id}`; XADD, XREAD; entry id `{seq}-0` = `Last-Event-ID` | 10 min | First read the turn row in Postgres under RLS, then Redis | falls back to Postgres | the live stream goes on; resume replays the saved message, or returns a retryable error |

- Keys hold only uuids, a hash and a minute. Never a question, name, email, IP or token. The stream gets an event only after the verifiers released it.
- Client timeout 50 ms, except the blocking XREAD (15 s, longer than the heartbeat). A Redis error never fails a turn. `/readyz` does not check Redis.
- The producer adds a heartbeat entry (`{seq}-{n}`) every 10 s; the reader does not send it on. No entry for 30 s = the producer died: first look for the saved message in Postgres and replay it; only if there is none, send `UPSTREAM_INTERRUPTED`, retryable; the client retries with a new `Idempotency-Key`.
- The reader requires consecutive `seq`. On a gap (failover or eviction) it stops reading and replays the saved message, or returns the retryable error. It never sends `done` after a gap.
- One-minute windows allow up to 2x at a window edge. Accepted; the budget limits money.
- **Erasure:** in the demo a run-task cannot reach a container in another task. So erasure writes a `cache.purge` row to the outbox, and the worker deletes `fa:ac:{tenant}:*` and `fa:turn:{tenant}:*` by SCAN (all tenants for a public document). The worker deletes at once and again when the row is 2 min old, to catch turns that were running; only then it sets `published_at`. After a crash or a Redis error the row is still open, so the delete runs again. The row has its own aggregate, so it does not delay other events. The proof waits for `published_at`. Same code in both profiles.

**Stays in Postgres:** messages and citations, the turn row with the idempotency key (`turn_events` seq 0 only), budgets and spend ledger, ingest jobs, outbox, erasure ledger, tenants, users, documents, chunks, vectors. Table `answer_cache` is dropped.

**Where A and B differed**
| Topic | Chosen | The other one becomes necessary when |
|---|---|---|
| Budgets | B: Postgres row, atomic UPDATE | One tenant alone passes ~50 QPS (2 locked transactions a question = 100/s; ~5 ms each = ~200/s on one row, keep half free; to measure in E7-T22) |
| Valkey groups | B: one group; losing any key is harmless | Live streams get evicted: memory over 100% of usable, about 60 QPS. First step: m7g.large, +$108.62 a month |
| Token control | B: OpenAI's own remaining-token headers [K51], shared by nature | 429s stay over 1% of calls for 15 min although shedding works (expected near L3): then a Lua token bucket in Redis |
| Tasks | B: one task shape with a worker in each; one relays at a time by advisory lock | Worker or Kong uses more than 30% of a task's CPU |
| Released text per sentence in Postgres | B: save the message at the end | Legal says partial text shown before a crash is a record (section 8) |

## 3. Production topology
```
browser -> CloudFront + WAF -> HTTPS -> ALB (2 zones; CloudFront prefix list + secret header)
  -> ECS service, N equal tasks [ kong | api | worker ]
       api -> kong /llm/* -> OpenAI (chat project)
       api -> RDS PostgreSQL 17 Multi-AZ     api, worker -> ElastiCache Valkey (primary + replica)
  ingest run-task [ kong | ingest ] -> OpenAI (ingest project), S3, RDS
demo: 1 task [ kong | api | worker | valkey ], RDS micro in one zone, destroyed after use
```

| Tasks (Fargate ARM) | L1 | L2 | L3 |
|---|---|---|---|
| Peak tasks x size / off-hours | 2 x 1 vCPU/2 GB / 2 | 4 x 2/4 / 2 | 12 x 2/4 (max 18) / 2 |
| One zone lost, before new tasks start | 1 task: 3 QPS at 60% CPU | 2 tasks: 12 QPS at 60% | 6 tasks: 50 QPS needs 83% CPU, tight until scale-out |

- **Scaling signal:** CPU target 50% (ESTIMATE; metrics: [C16]), plus a scheduled floor for 12 h on working days (1 h before to 1 h after the 10 business hours) (cooldown is 300 s [C20]). No scale-in protection: it blocks deploys [C22]. One api process per vCPU. If the load test shows more than 250 ms CPU per turn, raise the L3 floor to 18.
- **Database:** L1 db.t4g.medium 50 GB, L2 db.m7g.large 100 GB, L3 db.m7g.xlarge 400 GB, all Multi-AZ. L3 storage: 3 months x 79 GB = 237 GB plus indexes; 400 GB also gives 12,000 IOPS [D56]. Storage autoscaling on, because message deletion stays off until question 5 is answered.
- **Connections:** pool 10 per process: L1 2 x 20 = 40; L2 4 x 30 = 120; L3 12 x 30 = 360 (720 during a deploy); at the maximum of 18 tasks 540 (1,080 during a deploy, 64%); default maximum on 16 GB ~1,700 [D58]. No RDS Proxy: our session setting pins connections [D73]. Trigger: over 60% of the maximum outside a deploy.
- **Search:** `SET LOCAL hnsw.iterative_scan = relaxed_order` [D84], so row-level security does not starve a small tenant.
- **Network:** tasks in public subnets with a public IP for outbound, inbound only from the ALB; RDS and Valkey private; no NAT (saves ~$33 a month each [C12]); S3 gateway endpoint. Own domain and ACM certificate, HTTPS only to the ALB (self-signed is not allowed [C56]).
- **Request limits:** WAF 2,000 per 5 min per IP. Kong `local`, `limit_by: service`, 600/min on `/v1/chat`: a fuse for each task. api: 6/min per user, default 120/min per tenant.
- **Deploy:** the image that passed the demo release gate, manual approval, expand-only migration, ECS rolling (100% / 200%) with circuit breaker and alarm rollback [C25-C26]. Drain 120 s, stop timeout 120 s. No blue/green.
- **Load test before each step:** 1.5x the peak for 30 min against a stub OpenAI ($0 of tokens), with one task killed and one Redis failover. Then 10 min live at 1 QPS: 600 x $0.00937 = $5.62.

| Failure | RPO | RTO | How |
|---|---|---|---|
| Task or Valkey node lost | 0 for saved data | seconds to 1 min | replacement; replica takes over |
| Zone lost | 0 | 1 to 2 min [D60] | RDS standby |
| Bad delete or migration | about 5 min [D62] | 2 h | PITR to a new instance, erasure replay, switch |
| Region lost | not covered | not covered | question 6 |

- **Backup:** 14 days, deletion protection, final snapshot. Restore drill before launch, then every 3 months.
- **Erasure after a restore:** write a tombstone (hashes only) to versioned S3 **before** erasing. After a restore, replay the newer tombstones; `/readyz` stays red until done. Erased data can live in backups for up to 14 days: tell customers.
- **Observability:** logs 30 days, 15 metrics, 12 alarms: 5xx, healthy tasks, TTFT p95 > 3.5 s, 429 rate, breaker open, tenant at 80% of budget, OpenAI spend at 70% of the tier cap, RDS CPU, RDS storage, RDS connections, Redis down or evictions, outbox age. Langfuse Core; SDK and Kong plugin sample by the same hash of the trace id. One person on call.

**Budgets per tenant (D45)**
- Tables. `tenants.monthly_budget_usd` = the limit; seed or onboarding sets it, `fa_app` can only read it. `tenant_budget(tenant_id, month, used_usd)`. `budget_reservation(turn_id PK, tenant_id, month, amount_usd, created_at)`. `llm_ledger` gets `tenant_id`, `turn_id`, `estimated`. RLS on the two budget tables; `fa_app` may INSERT and UPDATE `tenant_budget`, and INSERT, UPDATE and DELETE `budget_reservation`, for its own tenant only. No new SECURITY DEFINER function.
- **Rule that is always true:** `used_usd` = settled spend + open reservations. There is **no nightly reset**.
- **Reserve**, one short transaction before the first paid call of a turn:
  1. `INSERT INTO tenant_budget ... VALUES (:t, :m, 0) ON CONFLICT DO NOTHING`. So a new month or tenant needs no job.
  2. `SELECT ... FOR UPDATE` that row. This is the lock for every budget change.
  3. Settle this tenant's reservations older than 5 min (a turn has a hard deadline of 60 s, `TURN_DEADLINE_S`) by the dead-turn rule below.
  4. If `used_usd + :r` is over `tenants.monthly_budget_usd`: passages only, for that tenant only. Else add `:r` to `used_usd` and insert the reservation row.
- `:r` = the larger of $0.015 and the worst case computed for this request. A normal turn at worst: 6.1k x $1.25/M + 1.2k x $5/M + luna $0.0011 = $0.0147. A retry, a second rerank call or a fallback after billed output reserves again: the same row grows.
- **Settle**, one transaction at the end of the turn, also after an error or a client disconnect: lock the budget row, delete the reservation and read its amount; no row = already settled, stop. Then `used_usd = used_usd + actual - amount`, where actual = SUM of the ledger rows of this `turn_id`. If a ledger append failed or `usage` is missing, first add an `estimated` ledger row for the missing part, up to the amount. If E2-T3 already wrote its own upper bound for an interrupted stream, that row counts, also when it is above the amount: real or bounded spend always wins over the reservation.
- **Dead turn** (process died, or settle failed): same steps, but always add an `estimated` ledger row for amount - ledger sum when that is above 0. Money is over-counted, never lost. A settle that comes later finds no reservation and does nothing.
- A turn belongs to the month of its reservation. `used_usd` is never recomputed in normal work. Only `ledger_export import` sets it. The import runs after a demo rebuild and also in a live environment at the end of each eval run (E5-T11). For each (tenant, month) in the file, in its own transaction with that tenant set for RLS and under the same row lock: `used_usd` = SUM(ledger rows whose `turn_id` has no open reservation) + SUM(open reservations). So a running turn is counted once.
- `llm_ledger` keeps today's policy (any runtime role with the grant reads and inserts all rows; it holds ids and costs, no text), so the export as `fa_app` is complete. The tenant policy is on the two budget tables only; `fa_app`, `fa_worker` and `fa_eval` also get SELECT on them. The policies in migration 0003 name roles, so `fa_worker` and `fa_eval` each need a new `llm_ledger` policy as well as the grant (`fa_worker`: SELECT, INSERT; `fa_eval`: INSERT, SELECT).
- The export row gets `tenant_id`, `turn_id` and `estimated`. The export also writes one `estimated` row for each open reservation, for amount minus the ledger rows of that turn (id made from the `turn_id`, so a second import adds nothing). Runner files (E5-T3, E5-T10, E5-T11) use the same row with the `eval` tenant.
- Ingest spends on the row of the tenant it loads (`public` for public documents), evals on the existing `eval` tenant. Same code, one reservation per batch with its own uuid as `turn_id`; the 5-min rule does not fit batches, so a batch is at most 2 min. `fa_worker` and `fa_eval` get the same budget grants, and read `tenants.monthly_budget_usd`; `fa_worker` also gets INSERT on `outbox` for `cache.purge` (E4-T2 already has that open grant question).
- Demo limits: 3 firms x $4 + `public` $5 + `eval` $8 = $25. One full eval run needs about $3.75 for 400 answers, plus judge calls; `budget_usd` still caps each run. So $8 pays for one full run a month; raise `eval` for more. The env-up preflight keeps its stop at $20 of total ledger spend on purpose: do not build a new environment with less than $5 left. Prod: limits per contract. The OpenAI project hard limit is the last stop; it is not instant [K69].
- Tests in E2-T6: first turn of a new month; 20 parallel reserves near the limit never pass it; process death after reserve; settle twice; export and import keep each tenant's total; an import while a turn is open does not count it twice.

**OpenAI token limits (D43)**
| | L1 | L2 | L3 |
|---|---|---|---|
| Tier; spend / monthly cap | Launch; $1.9k / $5k | Grow; $18.5k / $200k | Grow; $92.7k / $200k |
| terra need (6.9k a question) / limit | 0.41M / 4M | 4.14M / 40M | 20.7M / 40M |
| luna need (9.15k) / limit | 0.55M / 10M | 5.49M / 180M | 27.5M / 180M |

- Shed ladder per model, when remaining tokens < 20% or on 429 `slow_down`: luna short = stop the optional luna calls (history summaries, online judge), rerank goes on; terra short = answer with luna, marked degraded. Passages only on a real 429 from luna, or when both refuse. A level ends at the time in `x-ratelimit-reset-tokens` or `retry-after`; with neither, after 10 s one call tests it. If Kong does not pass the headers (spike), only 429 and `retry-after` drive it.
- SDK retries off, Kong retries 0, one retry in our gateway; failed calls count against the limits [K49]. Breaker per process: 5 failures in 30 s; 429 does not open it.
- **Rerank time (D44):** target p95 < 700 ms, hard timeout 1,500 ms, one call, no retry. Pass rule in E2-T1 and E5-T10: timeouts + errors <= 0.3% of calls (at least 1,000 calls), because each one costs a full answer and 99.5% allows 0.5% for all causes. If it fails: send a second equal call at 700 ms and use the first valid reply. If that also fails: tell Keshav the full-answer rate we can reach; do not switch the gate off.
- **Rerank:** luna, 15 candidates, every uncached question. Released only if recall@6 and refusal precision stay within 2 points of 30 candidates; else 30 cut to 300 tokens each. The gate must be refitted for luna in any case.

## 4. Load steps and monthly cost (USD)
Prices: us-east-1, on demand. ElastiCache published 2026-12-24, RDS 2026-12-18 [D2-D3]; other AWS, OpenAI and Langfuse pages read 2026-12-25. Quantities are ESTIMATE. Cache hits: 0%, the worst case.

| Line | Arithmetic | L1 | L2 | L3 |
|---|---|---|---|---|
| Fargate | 1,460 h x $0.0395; 1,988 h and 4,100 h x $0.079; jobs 20 h x $0.079 [C6-C7] | 59.25 | 158.63 | 325.48 |
| Public IPv4 | (service task hours + 2 x 730) x $0.005 [C11] | 14.60 | 17.24 | 27.80 |
| ALB | 730 x $0.0225 + 0.5 / 2 / 8 units x 730 x $0.008 [C30-C31] | 19.35 | 28.11 | 63.15 |
| RDS Multi-AZ | 730 x $0.129 / $0.337 / $0.674 [D48-D50] | 94.17 | 246.01 | 492.02 |
| RDS storage | 50 / 100 / 400 GB x $0.23 [D54] | 11.50 | 23.00 | 92.00 |
| Valkey, 2 nodes | 2 x 730 x $0.0128 / $0.0256 / $0.052 [D8-D10] | 18.69 | 37.38 | 75.92 |
| WAF | $5 + 3 rules + 0.99M / 9.9M / 49.5M requests x $0.60/M [C59-C61] | 8.59 | 13.94 | 37.70 |
| CloudFront | first 10M requests free; 39.5M x $0.01/10k [C50-C51] | 0.00 | 0.00 | 39.50 |
| Logs, metrics, alarms | 1 / 10 / 50 GB x $0.53 + 15 x $0.30 + 12 x $0.10 [C66-C69] | 6.23 | 11.00 | 32.20 |
| Cognito | users over 10,000 x $0.015; 300 / 3,000 / 15,000 users [C73-C74] | 0.00 | 0.00 | 75.00 |
| **AWS subtotal** | | **232.38** | **535.31** | **1,260.77** |
| terra fresh input | 4.3k x $1.00/M a question [K55] | 851.40 | 8,514.00 | 42,570.00 |
| terra cached input | 1.8k x $0.05/M | 17.82 | 178.20 | 891.00 |
| terra output | 800 x $5.00/M | 792.00 | 7,920.00 | 39,600.00 |
| luna rerank, 15 candidates | 9k x $0.10/M + 150 x $0.50/M [K56] | 193.05 | 1,930.50 | 9,652.50 |
| query embedding | 40 x $0.02/M [K57] | 0.16 | 1.58 | 7.92 |
| **OpenAI subtotal** | $0.0093658 a question | **1,854.43** | **18,544.28** | **92,721.42** |
| Langfuse Core | $29 + overage; 12 units, sample 10 / 10 / 2% [K82-K83] | 40.01 | 197.32 | 197.32 |
| **Total** | | **2,126.82** | **19,276.91** | **94,179.51** |

- What moves the total: 30 candidates +$193 / +$1,931 / +$9,653; default caching +$257 / +$2,574 / +$12,870; regional processing +10% of OpenAI [K61]; each 10% of real cache hits about -10% of OpenAI.
- Not priced: S3, Athena, ECR, SSM, SNS, cross-zone traffic, domain, Route 53, snapshots, tax, history summaries, online judge.
- Demo: unchanged, about $22.3 of AWS per 160 h [arch ADR-052, ESTIMATE]; the Valkey container adds $0.

## 5. Decisions
| Id | ADR | Decision | Supersedes or amends |
|---|---|---|---|
| D41 | ADR-058 | Valkey holds the answer cache, request limits and the SSE resume stream, and nothing else. Container in demo, ElastiCache primary + replica in prod. Never the only copy of data that must not be lost | Supersedes ADR-048 (Postgres store, "No Valkey"); its key fields stay |
| D42 | ADR-059 | Two profiles from one codebase. Prod is always on: 2 zones, N equal tasks, Multi-AZ RDS, a separate AWS account without destroy tools | Amends ADR-040, ADR-049; limits ADR-052 to demo |
| D43 | ADR-060 | Control tokens, not slots: 15 candidates, explicit prompt caching, shed ladder with a recovery rule from OpenAI headers, 100 slots and the breaker per process, OpenAI tier per load step | Amends ADR-043, ADR-056 |
| D44 | ADR-061 | No rerank score = passages only. Rerank timeout 1,500 ms, failures <= 0.3%. When `SIMILARITY_FLOOR` is set (value from E5-T10): below it refuse, above it answer marked degraded | Amends ADR-056 and the "no score check" rule of [arch 12.11] |
| D45 | ADR-062 | Budget per tenant and month: reserve before, settle after, one row per open turn, all under one row lock in Postgres. No reset job | Supersedes the $25 global stop of ADR-051; demo rows still add up to $25 |
| D46 | ADR-063 | SSE resume reads a Redis stream after an ownership check in Postgres; drain 120 s; no transaction open during a model stream | Amends ADR-044 |
| D47 | ADR-064 | Limits: WAF per IP, Kong as a fuse per task, api per user and tenant after the token check. HTTPS to the origin in prod | Amends ADR-041 |
| D48 | ADR-065 | Recovery: Multi-AZ, 14 days PITR, restore drill, erasure tombstones in S3 and replay after a restore; retention job | Amends ADR-047 ("no ledger replay") |
| D49 | ADR-066 | Prod delivery: approved rolling deploy with alarm rollback, stub load test before each step, 12 alarms, Langfuse Core with sampling | Amends ADR-051, ADR-052 |
| D50 | ADR-067 | Ingest and evals use their own OpenAI projects with limits; the queue stays in Postgres | Amends ADR-046, ADR-054 |

**Strongest dissent.** A wants budgets and a token bucket in Redis: faster, and overload stops before OpenAI refuses. Not chosen: money must survive a Redis failover, and OpenAI already reports the shared count.
D44 costs one full answer for each rerank timeout. Chosen because an unchecked answer about money is worse than passages. The 1,500 ms timeout and the 0.3% rule keep the loss inside the target; both are unmeasured until E2-T1.

**Arch files that change:** `architecture.md`, `architecture-diagram.md`, `state.md`, `decision-logs.md` (ADR-058 to ADR-067 and the status lines above); in `deep-dive/`: 01, 02, 03, 04 (4.1-4.3, 4.5-4.8, new Valkey component), 04-1, 05 (5.1-5.4, 5.6, 5.8-5.10), 05-1 (5.12, 5.15, 5.16), 06 (6.1, 6.2, 6.5, 6.6, 6.9), 07 (7.0), 08 (8.3, 8.6, 8.9, 8.11), 09 (9.2-9.6, 9.8), 10, 11, 12 (12.2-12.4, 12.6, 12.8-12.13), 13 (15 vs 30, floor), 14 (14.4-14.10, prod deploy).

**Diagrams that change** (white background). Must show Redis: `big-picture.py`, `main-02`, `main-03`, `main-05`, `03-3`, `04-1-flow-1`. Others: `main-06` (gate without rerank), `main-07` (fuse), `main-08` (ladder, tenant budget), `main-09` (sampling), `main-10` and `14-142` (prod deploy), `04-1-flow-2` (ingest project), `05-52` (drop `answer_cache`, add `tenant_budget`). New: prod topology. `00-*` stays: as-built baseline.

## 6. Tickets
E0 and E1 are done. Do not reopen E1-T9 (Postgres cache); E2-T13 replaces its store.

| Existing open ticket | Change |
|---|---|
| E2-T9 | Also check through Kong: `x-ratelimit-*` headers come back; `prompt_cache_options` and breakpoints pass; `cache_write_tokens` is in `usage` |
| E2-T1 | Measure terra tokens/s and TTFT against the 8 s target; rerank at 15 and 30: p95 and the 0.3% failure rule |
| E2-T2 | Explicit cache breakpoint after the static policy; return `cache_write_tokens` and remaining tokens; SDK retries off |
| E2-T3 | Ledger columns `tenant_id`, `turn_id`, `estimated`; price of cache writes |
| E2-T4 | Events go to the Redis stream, `turn_events` seq 0 only; heartbeat, dead-producer and gap rules; turn deadline 60 s; no connection during a stream; the gate: no score = passages only unless `SIMILARITY_FLOOR` is set; the text "cache format, no migration" is replaced by the Valkey store. **depends_on adds E2-T13** |
| E2-T5 | 100 slots per process; shed ladder; 429 does not open the breaker |
| E2-T6 | New title "Per-tenant monthly budgets and ledger export": `tenants.monthly_budget_usd`, `tenant_budget`, `budget_reservation`; reserve, settle, dead-turn rule, new-month test. The criteria for the global $25 stop (`test_hard_stop_at_25` and others) are replaced, and `LLM_MONTHLY_HARD_STOP_USD` is removed; export row gets the 3 new ledger columns. Size S to M |
| E2-T8, E2-T10 | T8: plugin follows the sample flag header. T10: `/llm/*` limit stays `local`, set high as a loop guard |
| E2-T11, E2-T12 | T11: OR-word search when the embedding is missing. T12: `RERANK_CANDIDATES=15`, `RERANK_TIMEOUT_MS=1500`, no cache writes, returns "no score" to the gate |
| E3-T2, E3-T4 | T2: resume by `Last-Event-ID`; retryable error = new `Idempotency-Key`; 429 with `Retry-After`. T4: messages for budget used up, busy, too many requests |
| E4-T2 | Ingest task has its own Kong sidecar and OpenAI project key; job lease, 3 attempts |
| E4-T7 | One relay at a time; handles `cache.purge`; marks dead turns interrupted (the money side is in E2-T6). **depends_on adds E2-T4, E2-T13** |
| E4-T10 | Purge Redis through the outbox, twice; tombstone to S3 before erasing; proof checks Redis, not `answer_cache`. **depends_on adds E4-T7** |
| E5-T3, E5-T10, E5-T11 | T3: spend-file rows carry the `eval` tenant id, a `turn_id` and `estimated`. T10: compare 15 and 30; fit the luna gate and set `SIMILARITY_FLOOR`; repeat the 0.3% check. T11: fail if 15 loses more than 2 points; use the eval project key; the `fa_eval` criterion becomes: writes only `llm_ledger`, `tenant_budget` and `budget_reservation`; the import also updates `used_usd`; at the `eval` budget the run aborts, it does not go on with passages only |
| E5-T12 | The online judge reserves on the tenant of the turn with its own uuid as `turn_id`, settles after, and skips the call if refused (ruling 17). **depends_on adds E2-T6** |
| E6-T1, E6-T2 | T1: `refetch_cited_chunks` moves with the cache module. T2: Presidio in a process pool, off the event loop |
| E7-T2, E7-T15 | Rate limit on `/v1/chat`: `limit_by: service`, 600/min; no per-user limit in Kong |
| E7-T5, E7-T6 | T5: variable `profile`, demo values unchanged. T6: Valkey container in the demo task; drain and stop timeout 120 s |
| E7-T8, E7-T9, E7-T12 | Refuse to run when the account id is the prod account |
| E7-T11 | Smoke: a repeated question hits the cache; resume works. "A turn works with Valkey stopped" is tested in compose (E2-T13), not on Fargate |
| E8-T3, E8-T5 | T3: metrics for Redis errors, shed level, 429s, budget use. T5: sample by hash of the trace id |
| E8-T6, E8-T7 | T6: use the new export row; the import sets `used_usd`. T7: `/readyz` ignores Redis; red while an erasure replay runs |

| New ticket | Title | Size | depends_on | For |
|---|---|---|---|---|
| E2-T13 | Add Valkey to compose and CI, and move the answer cache to it (migration drops `answer_cache`) | M | - | demo |
| E2-T14 | Limit requests per user and tenant in the api after the token check | S | E2-T4, E2-T13 | demo |
| E4-T12 | Replay erasures from S3 after a database restore | S | E4-T10 | prod |
| E4-T13 | Delete old messages and published outbox rows in batches | S | E4-T7 | prod |
| E7-T16 | Create the prod AWS account stack (Paid plan: a Free plan account closes and loses its data [C78-C79]) and block destroy tools there | M | E7-T4, E7-T9 | prod |
| E7-T17 | Terraform prod data: RDS Multi-AZ with backups, ElastiCache Valkey | M | E7-T5, E7-T16 | prod |
| E7-T18 | Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor | M | E7-T6, E7-T17 | prod |
| E7-T19 | Prod edge: own domain, HTTPS origin, WAF rate rule | S | E7-T7, E7-T18 | prod |
| E7-T20 | deploy-prod workflow with approval, rolling update, alarm rollback | M | E7-T14, E7-T18, E8-T4 | prod |
| E7-T21 | Restore drill: PITR, erasure replay, measured RTO | M | E7-T17, E7-T18, E4-T12 | prod |
| E7-T22 | Load test with a stub OpenAI, a task kill and a Redis failover | M | E7-T19, E7-T20, E2-T5, E2-T6, E2-T14 | prod |
| E8-T9 | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling | M | E8-T4, E8-T5, E7-T18 | prod |

Order inside E2: T9, T10, T1, T2, T3, T11, T12, T13, T4, T5, T6, T14, T8. T13 has no dependency and can start at any time. No E2 ticket depends on a later epic.
The phase 1 gate E7-T11 gets no prod dependency, so prod work cannot block the demo. E2-T7 is not reused. Count: 36 changed (E8-T4 by ruling 14, E4-T11 by ruling 21, E5-T12 by ruling 17), 12 new. The planner must run the cycle check after editing. E7 and E8 now mix (E7-T20 needs E8-T4; E8-T9 needs E7-T18), so plan.md needs a prod lane after the phase 1 gate.

## 7. Open questions for Keshav (work continues with the recommendation)
1. **A second model provider?** Recommend no. Revisit if full answers miss 99.5% in 2 months of 3, or a contract asks for it. We found no uptime promise from OpenAI for this plan [K75].
2. **A reranker that is not OpenAI?** Recommend no. Revisit if luna fails the 0.3% failure rule even with a second call, or the 2-point quality rule.
3. **A domain name for prod?** Recommend yes; HTTPS to the origin needs it.
4. **Budget per tenant?** Recommend $50 a month per tenant to start (about 5,300 questions), alert at 80%.
5. **How long to keep messages?** Recommend 90 days, but ask a lawyer first: financial-advice records may need years. The message part of the retention job stays off until then.
6. **Copy backups to a second region?** Recommend no until a contract asks. Until then a lost region means lost service and possibly lost data.
7. **First load step?** Recommend L1 (about $2,127 a month at full L1 load). Buy OpenAI credit for Launch first; before L2, reach Grow and ask about the ramp limit.
8. **Langfuse Core ($29) or Pro ($199)?** Recommend Core. Pro when a customer asks for SOC 2 [K82, K85].

## 8. Not decided, and why
- **Real speed and CPU:** terra tokens/s, CPU per turn, memory with 2 Presidio processes in 4 GB, search time are not measured. E2-T1 and E7-T22 decide; task counts can be wrong by 2x (AWS is at most 11% of the bill).
- **15 candidates and the similarity floor:** need the golden set (E5-T10).
- **Whether partial text shown before a crash is a legal record:** needs a lawyer. If yes, save each released sentence in Postgres.
- **SSE through CloudFront and header pass-through in Kong:** not documented [C47]; spikes E7-T1, E2-T9.
- **VPC origin with a private ALB:** free [C53] and safer, but a second network shape. Prefix list and secret header hold for now; decide at the first security review.
- **Table partitions:** needed near L3, when batch deletes fall behind (30M ledger rows a month).
- **Not built, with trigger:** semantic cache (exact hits < 10% and an eval shows < 1% wrong hits); read replica (DB CPU > 60% at peak); Savings Plans (3 stable months); Kafka, Kubernetes, microservices (no number justifies them).

## 9. Rulings on gaps found while writing (boss, 2026-12-26)
1. **Retries.** "One retry" is for `/llm/answer` and `/llm/degrade`. The embedding client keeps its 3 calls; for a question all of them fit in the 350 ms limit. Rerank: no retry.
2. **Erasure proof and Valkey.** The worker does the check: after its second delete it scans again and sets `published_at` only when no key is left. The proof job only waits for `published_at`; it never connects to Valkey.
3. **Types.** Money is `numeric(12,6)`. `month` is a `date`, the first day of the UTC month.
4. **`fa_worker` grants**, each in the migration of the ticket that needs it: SELECT and UPDATE on `turn_events` (E4-T7); SELECT on `erasure_ledger` (E4-T12); DELETE on `messages`, `turn_events` and published `outbox` rows (E4-T13).
5. **Dead turn.** `turn_events` seq 0 is older than 5 min, and its `data.status` is still `running`. The api sets `done` or `failed` when it saves the message; the worker sets `interrupted`.
6. **Jobs.** Retention runs once a day in the worker, under the same kind of advisory lock as the relay. Erasure replay is a run-task that the operator starts after a restore.
7. **Tombstones** go to `erasure/tombstones/` in the persist bucket of the same account (versioned; it stays when an environment is destroyed). They hold hashes and ids only.
8. **`SIMILARITY_FLOOR`** is compared with the cosine similarity of the best vector hit. With no query vector there is no similarity: passages only. The reason code for passages only is the existing `retrieval_only`.
9. **Prompt cache fields** (evidence G4-G7): request `prompt_cache_options: {"mode": "explicit"}` and `prompt_cache_breakpoint` on the last content part of the static policy; rerank and aux send explicit mode with no breakpoint. Read `usage.prompt_tokens_details.cache_write_tokens`. E2-T9 must prove that Kong passes them.
10. **Kong fuses per task:** `/v1/chat` 600/min, `chat-resume` 600/min, all other `/v1/` routes together 1,200/min (ESTIMATE; E7-T22 checks them).
11. **Metrics.** `llm_spend_mtd_usd` = SUM(`tenant_budget.used_usd`), so it reads one row per tenant, not the ledger. It includes open reservations. Prod has 14 custom metrics, not 15; the cost table keeps 15 (30 cents more, safe side).
12. **Names.** Sample flag from the api to Kong on `/llm/*`: `X-FA-Trace-Sample: 1|0` (absent = 1). `VALKEY_URL` is one SSM SecureString with user and password; `rediss://` in prod, `redis://localhost` in demo.
13. **Worker and RLS.** The worker handles one tenant at a time: it lists the tenant ids, then opens one short transaction per tenant with `app.tenant_id` set. So `llm_spend_mtd_usd` is a sum over that loop, with no policy that sees all tenants. For `fa_worker`, the policies on `messages` and `turn_events` match the tenant only, not `app.user_id`, for SELECT, UPDATE and DELETE.
14. **Demo spend alarm.** The worker emits `llm_spend_mtd_usd` every 60 s. The alarm `fa-llm-spend` moves from 25 to 20 USD: with a limit per tenant, 25 is reached only when every tenant is at its limit. So E8-T4 also changes.
15. **Kept values and names.** The wait for a model slot stays 2 s, then `BUSY`. The database pool is 10 per process in prod and stays 5 in the demo. Settings: `RATE_LIMIT_USER_PER_MIN=6`, `RATE_LIMIT_TENANT_PER_MIN=120`. ADR-055 also gets "Amended by ADR-062" (the $25 stop).
16. **Budget used up.** No paid call. The api still looks in the answer cache; on a miss: full text search without an embedding, passages only.
17. **No paid call without a reservation.** The history summary (after the turn) and the sampled online judge make their own reservation on the same tenant, with their own uuid as `turn_id`; if refused, the step is skipped.
18. **Clean-up before a reserve.** Each stale reservation is settled in its own transaction that locks the row of its own month. This replaces step 3 of Reserve in section 3. One transaction never holds two budget rows.
19. **Message not saved.** One retry, then a log line. The turn stays `running`; the worker marks it `interrupted` after 5 min.
20. **Search and rerank.** Search returns 30; the first 15 in RRF order go to the rerank. After a demo rebuild, `env-up` step 1d runs `ledger_export import` (a change in the env-up ticket, E7-T8).
21. **Fixed tenant ids.** The three firms get fixed ids in the seed (E4-T11), the same in every rebuild, as `public` and `eval` have. Without them an imported ledger does not find its tenant.
22. **Top-up.** A top-up locks the month row of the existing reservation, checks the limit, and adds to `amount_usd` and to `used_usd` of that month. If refused, the extra call is skipped.
23. **`llm_ledger.month`**, copied from the reservation (runner rows: month of `ts`), is a fourth new column and also in the export row (E2-T3, E2-T6, E5-T3, E5-T10, E5-T11). The import sums by this column.
24. **Runner calls** in GitHub have no database: `budget_usd` limits them and the import counts them. The e2e quality run logs in as a user of the `eval` tenant; leak tests use firm users.
25. Because of rulings 21 and 20, E4-T11 also changes, and because of ruling 17, E5-T12 changes: 36 existing tickets change in total.
