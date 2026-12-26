# Design frame: arch v3.2 (scope, 2026-12-25)

Extends `frame.md` (binding). Labels on every number: MEASURED, SOURCED (url + date) or ESTIMATE (arithmetic shown).

## Load model (ASSUMPTION, all ESTIMATE)
- Load steps at peak: L1 = 1, L2 = 10, L3 = 50 questions per second (QPS).
- Use: business hours, 22 days x 10 h, average load 25% of peak. Questions per month = QPS x 0.25 x 22 x 36,000 = QPS x 198,000: L1 198k, L2 1.98M, L3 9.9M.
- Active users: at 2 questions per minute per active user, 1 QPS = 30 users active at the same moment.
- Tokens per question (arch 12.9): terra 1.8k cached + 4.3k fresh in + 800 out (limit 1,200); luna rerank 18k in + 300 out; embed 40. Cost $0.0104.
- 0% cache hits and 0% refusals in the base case (upper bound).
- Stream time per answer: 0.7 s TTFT + 800 / 80 tok/s = 10.7 s (tok/s is an ASSUMPTION from arch 12.2, terra not measured).

## Arithmetic already done (check it, do not trust it)
| Limit | Arithmetic | Breaks at |
|---|---|---|
| `LLM_MAX_INFLIGHT=8` | 8 / 10.7 s | 0.75 QPS, below the 2 QPS design rate |
| Luna 2.0M TPM (Build tier) | 2.0M / 60 / 18.3k | 1.8 QPS |
| $25 monthly stop | 25 / 0.0104 | 2,400 answers = 40 min at 1 QPS |
| Langfuse 50k units | ~12 units per turn (ESTIMATE) | 4,200 questions = 70 min at 1 QPS |
| Presidio + verifiers CPU | (40 + 10 x 10 ms) = 140 ms per turn on 1 vCPU shared with kong and worker | ~4 QPS at 60% CPU; and each call blocks the event loop |
| Spend `SUM` per call | 3 ledger rows per question; L2 = 6M rows per month; read 3 times per question | grows with the month; hundreds of ms late in the month at L2 |
| `turn_events` writes | ~25 rows per turn | 1,250 inserts/s at L3 |

## Found while reading arch (each must get a decision)
- `llm_ledger` has no `tenant_id`, so per-tenant budgets are not possible today.
- Edge rate limit is "6 per minute per user", but Kong does not verify the JWT: keyed on IP it limits a whole office behind one NAT; keyed on the Authorization header it puts a token in the counter key.
- FTS uses `websearch_to_tsquery` (all words must match), so "OpenAI down -> FTS only" can return nothing (10.3).
- With several workers, outbox order per aggregate is not guaranteed by `SKIP LOCKED`.
- CloudFront to ALB is plain HTTP over the internet: tokens and questions in clear.
- Backups on means erased data can come back at restore: ADR-047 dropped ledger replay because there were no backups.
- RLS filters after the ANN scan: a small tenant in a big shared index can get fewer than 30 candidates.
- OpenAI limits are tokens per minute, not concurrency: shared slots alone do not protect them.
- Prod must not be reachable by the TTL reaper, `env-down` or `aws-nuke`.

## Decisions to make
1. Redis engine and form (demo, prod); each use with key, TTL, isolation, eviction, behaviour when down.
2. Answer cache: move from Postgres to Redis or not.
3. Model capacity control: slots, token rate, breaker, ingest against chat.
4. Budgets: per tenant and global; check-then-spend race; what replaces the $25 stop in prod.
5. Rerank token cost.
6. Task shape: which containers together, size, count, scaling signal.
7. Database: class, Multi-AZ, pool or proxy, memory for HNSW, backups, restore, erasure after restore.
8. SSE: resume buffer, deploy and scale-in, CloudFront limits.
9. Edge: rate limit key, encrypted origin.
10. Ingest: queue, limits against chat.
11. Deploy method, load test, observability, alarms, on-call.
12. Guard that keeps demo destroy tools away from prod.

## Scope line (what v3.2 does NOT cover)
Second region, second model provider, Kafka, Kubernetes, microservices, customer billing or payments, new product features, legal classification of the product. These are triggers or open questions, not decisions.
