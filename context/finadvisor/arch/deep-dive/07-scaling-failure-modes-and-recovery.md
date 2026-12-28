> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
> **v3 status (AWS, ADR-040..067; D29-D40 of [decision-v3.1](../../library/research/r5/decision-v3.1.md), D41-D50 of [decision-v3.2](../../library/research/r5/decision-v3.2.md)):** section 7.0 below is the current design, updated by [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-074). The v2 (GCP) text of 7.1-7.6 is in [history](history/07-scaling-failure-modes-and-recovery.md); each heading stays here with its v3 note.
## 7. Scaling, failure modes and recovery

### 7.0 v3 (AWS): failure modes, scale and recovery

Two profiles come from one codebase ([ADR-059](../decision-logs.md#adr-059-two-profiles-demo-and-prod)), on ECS Fargate ARM ([ADR-068](../decision-logs.md#adr-068-platform-is-ecs-fargate-arm-not-eks)). **Demo:** one task `[api | worker | valkey]` (1 vCPU / 2 GB) and a `kong` service (1 x 0.5 vCPU / 1 GB) behind an internal ALB, with RDS PG17 `db.t4g.micro` in one zone, destroyed after use. Its single points of failure are accepted: it is rebuilt, not repaired. **Prod:** always on, two zones, three services `api`, `kong` and `worker`, Multi-AZ RDS, ElastiCache for Valkey with a replica ([prod topology](#prod-topology), [ADR-072](../decision-logs.md#adr-072-three-services-and-scaling-on-open-streams)). Nothing below is measured. Per-request failure handling is in [12 section 12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9).

| Failure | Detection | Behaviour | Recovery |
|---|---|---|---|
| Task lost (crash) or deploy | ALB unhealthy host, healthy-task and 5xx alarms | demo: outage until ECS replaces the task (about one minute). prod: other tasks serve; a deploy [drains first](#deploy-drain). A resume whose producer died replays the saved message, else a retryable `UPSTREAM_INTERRUPTED` and a new `Idempotency-Key` ([ADR-063](../decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain)). A turn is dead when its `turn_events` seq 0 is older than 5 min and `data.status` is still `running`: the api sets `done` or `failed` when it saves the message, the worker sets `interrupted` | automatic |
| Zone lost (prod) | alarms | tasks in the other zone serve; RDS fails over to the standby; the Valkey replica takes over ([RPO and RTO](#rpo-and-rto)) | automatic |
| Valkey down or key evicted | Redis-down or eviction alarm; client timeout 50 ms. `/readyz` does not check it | per use. Answer cache: a miss (full price, correct answer). Request limits: allow (fail open); WAF, slots and the Postgres budget still hold. Resume stream: the live stream goes on; resume replays the saved message or returns a retryable error. A Valkey error never fails a turn ([ADR-058](../decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume)) | replica takes over (prod) |
| CloudFront blocked or SSE buffered (UNCONFIRMED, spike S-A1) | `_smoke.yml` SSE order check | fall back to demo: ALB HTTPS with an imported self-signed cert, SPA served by api (D22) | flag in Terraform |
| RDS down | `/readyz`, 503 | chat 503 `UNAVAILABLE`; worker retries | demo: rebuild env (no backups). prod: Multi-AZ failover; bad data: [restore](#backup-restore-and-tombstone-replay) |
| terra 429/5xx before the first token, or breaker open | `degraded_total` | retry once in the gateway, then `gpt-6-luna` (`/llm/degrade`), then retrieval-only. 429 does not open the breaker | automatic after breaker window |
| Token shortage (remaining tokens < 20% or 429 `slow_down`) | OpenAI `x-ratelimit-*` headers (pass-through of Kong UNCONFIRMED), 429 rate | shed ladder, per model. luna short: stop the optional luna calls (history summaries, online judge), rerank goes on. terra short: answer with luna, marked degraded. Passages only on a real 429 from luna, or when both refuse ([ADR-060](../decision-logs.md#adr-060-control-openai-tokens-not-slots)) | at the time in `x-ratelimit-reset-tokens` or `retry-after`; with neither, one test call after 10 s |
| OpenAI fully down (answer, degrade, rerank and embeddings together) | errors and stage timeouts on every `/llm/*` call | FTS only with OR words, retrieval-only passages ($0); `retrieval_degraded`. One vendor serves all four | automatic |
| One Kong task fails (the demo has one, so see the next row) | internal ALB health check on 8100 `/status/ready`; prod alarm on healthy < 2 | the ALB removes it. A stream on it breaks; the client uses the resume route | ECS replaces the task |
| All Kong tasks fail, or `/llm/*` fails (every model call) | call errors; prod `/llm` error alarm | no generated answer and no query embedding: **every question gets passages only** (full-text search, `retrieval_degraded`), not only questions with a cached embedding. Exact answer-cache hits are still served. When only the `kong` service tasks are down, ingest jobs use their Kong sidecar and are not affected; a plugin, image or config fault also hits the job sidecars, because they run the same `fa-kong` image. No direct call to OpenAI (D29). Passages only needs the OR-word search of ticket E2-T8: do not count on it before that is merged | ECS replaces the tasks; a bad image or config rolls back ([15](15-images-and-rollback.md)) |
| Embedding call down | stage timeout | FTS only with OR words, `retrieval_degraded` | automatic |
| Rerank slow (over the 1,500 ms hard timeout; p95 target < 700 ms), failed or malformed | stage timeout, 429 | no score = passages only. When `SIMILARITY_FLOOR` is set (it is unset now): below it refuse, above it answer marked degraded ([ADR-061](../decision-logs.md#adr-061-no-rerank-score-means-passages-only)) | automatic |
| Presidio error | `GUARD_ERROR` | fail closed | fix and redeploy |
| Cognito JWKS fetch fails | auth exception | last good keys kept 1 h; none: 503 | automatic |
| Langfuse export fails (api SDK or `langfuse-tracer`), or X-Ray down | drop counters | no effect on the request or model call; the plugin queue is bounded, drops with a counter | none needed |
| Outbox relay stalled | `fa-outbox-lag` alarm | chat unaffected | restart `worker` |
| Tenant monthly budget used up | the reserve before the first paid call; alarm at 80% (prod) | the cached answer if there is one, else passages only, for that tenant only ([ADR-062](../decision-logs.md#adr-062-budget-per-tenant-with-reservations)) | next month, or `tenants.monthly_budget_usd` is raised |
| Demo spend reaches USD 20 | `fa-llm-spend` alarm on `llm_spend_mtd_usd` (worker emits it every 60 s). 20, not 25: with a limit per tenant, 25 is reached only when every tenant is at its limit | alarm only; the tenant budgets are the stop | Keshav |
| `env-up` job fails | workflow status | `env-down` runs automatically unless `keep_on_fail` (D25) | re-dispatch |
| TTL passes with the env still up | GitHub cron reaper (layer 1); bootstrap Lambda reaper at TTL+2h (layer 2, only if Lambda/EventBridge pass the free-plan spike) | env destroyed | none |
| Sweep finds a crumb | `sweep-report.json`, red job | fail the workflow; names the resource | fix Terraform or the allowlist and run `env-down` again; import a resource outside state, then destroy it |
| Free-plan account ends (6 months) | preflight (14-day check) | `env-up` refuses | new account or plan: out of scope |

Scale envelope. **Demo** (frame): 3 synthetic firms, <= 20 users, <= 2 QPS sustained, 10 QPS burst; corpus S1-S4 ~2,000-2,600 chunks. **Prod** load steps (ASSUMPTION): L1 / L2 / L3 = 1 / 10 / 50 questions per second at peak, with 12 / 123 / 615 open turns. Design headroom 100k chunks on one HNSW index. Each process holds 100 model slots (wait 2 s), as a memory guard only; OpenAI tokens per minute are the real limit ([ADR-060](../decision-logs.md#adr-060-control-openai-tokens-not-slots)). The full answer p95 < 8 s target is at risk: about 124 tok/s needed for about 800 output tokens (ESTIMATE, S-L1; [10](10-open-questions.md)). Monthly cost: [2.5](02-quality-attributes.md#25-cost-monthly-us-east-1).

#### Prod topology

```
browser -> CloudFront + WAF -> public ALB -> api -> internal ALB -> kong /llm/* -> OpenAI (chat project)
                                                    worker -> internal ALB -> kong
  api, worker -> RDS PostgreSQL 17 Multi-AZ, ElastiCache Valkey (primary + replica)
  ingest, eval-probe run-task [ kong sidecar | job ] -> OpenAI (own project key)
SPA: S3 behind CloudFront
demo: task [ api | worker | valkey ] + kong service behind an internal ALB, RDS micro in one zone
demo fallback (only if the 25 min destroy cap fails): 1 task [ kong | api | worker | valkey ], no internal ALB
```

No user request reaches Kong ([ADR-070](../decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only); Kong's contract: [6.5](06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054)). Prod: public subnets hold the public ALB and one NAT gateway per zone; private app subnets hold the services, jobs and internal ALB; private data subnets hold RDS and Valkey; no task has a public IP. The demo uses public subnets with public IPs and no NAT. Security groups and edge-job owners: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22).

#### Tasks per load step and scaling signal

| Service (Fargate ARM, sizes ESTIMATE; vCPU/GB) | L1 | L2 | L3 |
|---|---|---|---|
| `api`: peak tasks x size / off-hours | 2 x 1/2 / 2 | 4 x 2/4 / 2 | 12 x 2/4 (max 18) / 2 |
| `kong` (spread over 2 zones) | 2 x 0.5/1 | 2 x 1/2 | min 2, about 3 on average, max 6, x 1/2 |
| `worker` (no autoscaling) | 1 x 0.5/1 | 2 x 0.5/1 | 2 x 0.5/1 |
| `api`, one zone lost, before new tasks start | 1 task: 3 QPS at 60% CPU | 2 tasks: 12 QPS at 60% | 6 tasks: 50 QPS needs 83% CPU, tight until scale-out |

`api` scales on three signals ([ADR-072](../decision-logs.md#adr-072-three-services-and-scaling-on-open-streams)):
1. Target tracking on `open_streams`: **60** per 2 vCPU task, **30** per 1 vCPU task (ESTIMATE). Each uvicorn process emits its own count, so the CloudWatch target is per process: per-task target / `API_WORKERS` = 30 in both sizes (`API_WORKERS` = vCPU count). The fuse is divided the same way. Test with `API_WORKERS=2`; the load test sets the final value. Metric: [9.2](09-observability.md#92-metrics-and-logs).
2. Target tracking on CPU 50% (ESTIMATE). Either policy can scale out.
3. A scheduled floor for 12 h on working days (1 h before to 1 h after the 10 business hours), because the default cooldown is 300 s ([target tracking](https://docs.aws.amazon.com/autoscaling/application/userguide/target-tracking-scaling-policy-overview.html)).

ALB request count is not used: a 30 s stream counts as one request. At L3, 615 streams / 12 tasks = 51 per task, and 50 q/s x 0.2 s = 10 vCPU busy of 24 (42%) (ESTIMATE). `kong` uses target tracking on CPU 50% (ESTIMATE). `worker` has an alarm on outbox age. No scale-in protection: it blocks deploys. One api process per vCPU. Presidio runs in a process pool, off the event loop.

#### Database size and connections

| Prod, Multi-AZ | L1 | L2 | L3 |
|---|---|---|---|
| Class / storage (ESTIMATE) | db.t4g.medium 50 GB | db.m7g.large 100 GB | db.m7g.xlarge 400 GB |
| Connections, `api` + `worker`, pool 10 per process (demo: 5) | 2 x 10 + 10 = 30 | 4 x 20 + 20 = 100 | 12 x 20 + 20 = 260; 380 at 18 tasks |

- A deploy can double each count. All counts stay below 60% of the maximum, also in a deploy.
- L3 storage: 3 months x 79 GB = 237 GB plus indexes; 400 GB also gives 12,000 IOPS. Storage autoscaling is on, because message deletion stays off until [open question 5](10-open-questions.md#105-open-questions-for-keshav-v32) is answered.
- Default `max_connections` on 16 GB is about 1,700 ([RDS limits](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Limits.html)). No RDS Proxy: our session setting pins connections ([pinning](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy-pinning.html)).
- No transaction is open during a model stream; a test asserts 0 checked-out connections while streaming.
- Search sets `SET LOCAL hnsw.iterative_scan = relaxed_order`, so row-level security does not starve a small tenant.

#### Deploy drain

Prod deploys the images that passed the demo release gate (manual approval, expand-only migration). Each service rolls 100% / 200% with [circuit breaker](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html) and [alarm rollback](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-alarm-failure.html). No blue/green ([ADR-066](../decision-logs.md#adr-066-production-delivery-alarms-and-load-tests)). Promotion, deploy order and rollback: [15](15-images-and-rollback.md).

| Service | Deregistration | Stop |
|---|---|---|
| `api` | 120 s (ADR-063) | `stopTimeout` 120 s; SIGTERM comes after the drain; the longest turn is about 30 s (ESTIMATE) |
| `kong` | 90 s | the entrypoint turns SIGTERM into `kong quit` with a 90 s timeout; `stopTimeout` 120 s (Fargate maximum). Whether ECS honours `STOPSIGNAL` is UNCONFIRMED |

#### Load test

Before each load step: 1.5x the peak for 30 min against a stub OpenAI that runs as its own Fargate task in the VPC ($0 of tokens), with one task killed and one Valkey failover. It also checks the api fuse ([08 8.6](08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate)), that Kong answers no 429 on `/llm/*`, and `open_streams` with `API_WORKERS=2`. Then 10 min live at 1 QPS: 600 x $0.00937 = $5.62 (ESTIMATE).

#### RPO and RTO

Prod targets (ASSUMPTION), one region. Availability targets: [2.2](02-quality-attributes.md#22-availability).

| Failure | RPO | RTO | How |
|---|---|---|---|
| Task or Valkey node lost | 0 for saved data | seconds to 1 min | replacement; [replica takes over](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/AutoFailover.html) |
| Zone lost | 0 | 1 to 2 min ([RDS failover](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.MultiAZ.Failover.html)) | RDS standby |
| Bad delete or migration | about 5 min ([PITR](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_PIT.html)) | 2 h | PITR to a new instance, erasure replay, switch |
| Region lost | not covered | not covered | [open question 6](10-open-questions.md#105-open-questions-for-keshav-v32) |

#### Backup, restore and tombstone replay

([ADR-065](../decision-logs.md#adr-065-recovery-backups-and-erasure-replay))

- **Prod backup:** 14 days, deletion protection, final snapshot. Restore drill before launch, then every 3 months.
- **Erasure after a restore:** a tombstone (hashes and ids only) is written **before** erasing, to `erasure/tombstones/` in the persist bucket of the same account (versioned; it stays when an environment is destroyed). After a restore the operator starts the replay run-task for the newer tombstones; `/readyz` stays red until done.
- **Jobs:** retention runs once a day in the worker, under the same kind of advisory lock as the outbox relay. The worker's Valkey purge check is in [08 8.9](08-security-and-privacy.md#89-erasure-d13-d14-adr-047). Erased data can live in backups for up to 14 days: tell customers.
- **Demo:** no backups (`backup_retention_period=0`) and no PITR; the environment is rebuilt by `env-up` (target <= 60 min excluding bootstrap), and bronze and embedding caches in the bootstrap bucket make the rebuild re-embed only misses. Destroy target <= 25 min; sweep must find 0 env-tagged and 0 untagged billable resources (ADR-052).

#### Scale triggers

Each is a new decision or step, not a default.

| Trigger | Move |
|---|---|
| Next load step | load test first; OpenAI tier Launch before L1, Grow before L2; ask for a higher ramp limit before L2 |
| OpenAI spend at 70% of the tier cap (`llm_spend_mtd_usd` = SUM of `tenant_budget.used_usd`, one row per tenant, open reservations included; prod has 15 custom metrics) | move up a tier |
| Load test shows > 250 ms CPU per turn | raise the L3 floor to 18 tasks |
| DB connections > 60% of the maximum outside a deploy | re-plan the connection budget |
| One tenant alone passes about 50 QPS | budgets leave the single Postgres row for Valkey |
| Live streams get evicted (Valkey memory over 100% of usable, about 60 QPS) | first step `cache.m7g.large`, +$108.62 a month |
| 429s over 1% of calls for 15 min although shedding works (expected near L3) | Lua token bucket in Valkey |
| > 5% of turns duplicate one that is still running | single-flight lock |
| Exact cache hits < 10% and an eval shows < 1% wrong hits | semantic cache |
| DB CPU > 60% at peak | read replica |
| 3 stable months | Savings Plans |
| Near L3, batch deletes fall behind (30M ledger rows a month) | table partitions |
| Chunks approach 100k, or a recall or p95 miss for any tenant ([13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation)) | demo: measure HNSW build memory (1 GB RAM); then bigger RDS class, LIST partitions (deferred, D12) |
| Full answers miss 99.5% in 2 months of 3, or a contract asks | second model provider, a new ADR |
| Need durable events | Kafka relay lane using the D28 outbox contract |
| Real client data | new ADR: compliance, egress, retention; out of scope here |
| Second region | cells runtime, tenant move (deferred, D27) |

### 7.1 Failure modes (Superseded v2, GCP)

> **v3 (AWS):** see 7.0 (v3 failure modes). The v3 stack has no Kafka, Model Armor or Identity Platform on the request path; chat depends on RDS Postgres, Kong, OpenAI and Cognito JWKS (cached). It uses Valkey, but a Valkey failure never fails a turn.

v2 text: [history](history/07-scaling-failure-modes-and-recovery.md).

### 7.2 Scale triggers (Superseded v2, GCP)

> **v3 (AWS):** see 7.0 (scale envelope and scale triggers, demo and prod).

v2 text: [history](history/07-scaling-failure-modes-and-recovery.md).

### 7.3 Recovery (Superseded v2, GCP)

> **v3 (AWS):** see 7.0 (RPO and RTO; backup, restore and tombstone replay).

v2 text: [history](history/07-scaling-failure-modes-and-recovery.md).

### 7.4 Edge-case catalogue (ADR-026 to ADR-039) (Superseded v2, GCP)

> **v3 (AWS):** edge cases that still apply in v3 (silent edit, A-B-A text, duplicate across tenants, as_of, injection, numeric gate) are covered by the leak matrix and verifier tests in [05-1 section 5.16](05-1-rls-indexes-versioning-and-deletion.md#516-failure-modes-and-done-checks) and [12 section 12.13](12-ai-system.md#1213-done-checks); the Kafka, canary, backup-window and warehouse-DML rows are deferred.

v2 text: [history](history/07-scaling-failure-modes-and-recovery.md).

### 7.5 Scale envelope: provider limits and re-embed times (Superseded v2, GCP)

> **v3 (AWS):** v3.1 provider limits: the OpenAI rate tier is UNCONFIRMED (S-L1); the gateway throttles from OpenAI's `x-ratelimit-*` response headers (UNCONFIRMED through Kong, S-K1); token limits and model slots are in 7.0; Athena scan cap 1 GB per workgroup.

v2 text: [history](history/07-scaling-failure-modes-and-recovery.md).

### 7.6 Regional cells, control plane and tenant move (Superseded v2, GCP)

> **v3 (AWS):** one cell `use1-a`, no cells runtime, no tenant move (D27, ADR-049); static signed directory in the repo.

v2 text: [history](history/07-scaling-failure-modes-and-recovery.md).
