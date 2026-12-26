# Frame: arch v3.2, production with real money (boss, 2026-12-25)

Keshav: "we gonna run everything on real money in the end.. so we need to make the architecture peak.. find more
bottlenecks.. include redis".

Fixed by Keshav: Redis is included. Do not argue against it; decide its best uses. OpenAI is the only model provider (D40)
and every model call goes through Kong (D29). Postgres + pgvector stays. Voyage, Anthropic and Ollama stay out.
A second provider or a non-OpenAI reranker is an OPEN question for Keshav with your recommendation, not a decision.

Two profiles, one codebase, switched by config and Terraform variables:
- `demo`: today's design (one task, small RDS, destroyed after use). Redis is present here too: the cheapest correct form
  (a container in compose; in AWS decide container in the task or the smallest managed node, with cost).
- `prod`: always on, real users, real money. No fixed budget was given: give 2-3 load steps with a monthly cost each.
Load steps are ASSUMPTIONS to state and size against, for example 1, 10 and 50 questions per second at peak.

Boss's first list, from reading arch. Confirm, correct or drop each one with arithmetic or a source; then find more:
1. gpt-6-luna rerank uses ~18k tokens per question: ~2.2M tokens/min at 2 QPS, over the Build tier limit (12.2, 12.3).
   Probably the first limit to break. Options: fewer or shorter candidates, higher tier, rerank only when needed.
2. One Fargate task (1 vCPU / 2 GB) runs kong, api and worker: no redundancy; Presidio is CPU work in an async process.
3. Limits kept in one process: 8 model slots, circuit breaker, Kong `local` rate-limit counters. Wrong with 2+ tasks.
4. RDS db.t4g.micro, one zone, backups off, pool of 5: HNSW must fit in memory; connections with many tasks.
5. Month-to-date spend is a SUM over llm_ledger before each call; check-then-spend can race; one $25 stop for all tenants,
   so one tenant can stop the service for the others. Need per-tenant budgets.
6. The answer cache is exact-only; many equal questions at once all miss (stampede).
7. SSE resume polls turn_events in Postgres. Deploys and scale-in cut open streams.
8. Full answer p95 < 8 s is at risk (needs ~124 tokens/s); sentence gating delays the first text.
9. OpenAI down = no answers, only passages. OpenAI rate limits are shared by all tenants and by ingest.
10. Edge Kong and model Kong are one container: one overload hurts both.
11. Ingest is one job with no work queue; a large corpus or re-index is slow and competes with chat for database and OpenAI.
12. Langfuse Hobby: 50k units/month, then blind. Logs kept 3 days. The TTL reaper must never touch prod.
13. No backups, restore test, second zone, multi-region plan, blue/green deploy or load test.
Keep correctness: RLS tenant isolation, passages re-checked on every cache hit, no unverified text released, no raw personal
data in Redis keys. Redis is never the only copy of anything that must not be lost.
Do not over-build: each production part needs the load or risk that justifies it. No microservices, Kafka or Kubernetes
without numbers.

## Scope added by Keshav (later on 2026-12-25)
"fix bottlenecks in arch.. that u find.. and then fix epics and tickets". So after the decision: arch v3.2, then epics,
tickets, GitHub issues and board #7. This replaces the "no ticket or issue changed" check. AWS and FinAdvisor code stay unchanged.
The decision record must therefore list, for each fix, the ticket that builds it: an existing one to change, or a new one.
