> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 10. Open questions (v3, AWS)

Spikes, unverified facts and questions for Keshav only; every decided item is in `decision-logs.md` (ADR-040 to ADR-077), [decision-v3](../../library/research/r5/decision-v3.md) (D1-D28), [decision-v3.1](../../library/research/r5/decision-v3.1.md) (D29-D40) and [decision-v3.2](../../library/research/r5/decision-v3.2.md) (D41-D50) and [decision-v3.3](../../library/research/r6/decision-v3.3.md) (platform, request path, Kong, images, rollback). Each spike is a phase 0 task (days 1-2, parallel, <= half a day, each blocks one decision; D26) and its result is recorded as an ADR addendum. The spikes with gates and fallbacks are also in [architecture part 6](../architecture.md#6-risks-and-unconfirmed-spikes). The v2 list (Kong `X-Serverless-Authorization`, private-DNS `run.app`, Cloud SQL start time, Model Armor latency, Identity Platform same-email, Confluent limits, BigQuery time travel, second-region prices, publisher-document legal view) is superseded and kept in git history.

### 10.1 Phase 0 spikes

| Id | Question | Gates | Fallback |
|---|---|---|---|
| S-A1 | CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings | D22 edge, D5 | ALB HTTPS with an imported self-signed cert, SPA served by api |
| S-K1 (grown) | Kong 3.9.5 without a licence: which OSS plugins load unlicensed; `ai-proxy` chat SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; body size; `preserve` for embeddings; custom plugin loading and trace export; `x-ratelimit-*` headers back, `prompt_cache_options` and breakpoints through, `cache_write_tokens` in `usage` | D22, D33, D34, 06.5 | embeddings: plain Kong service with `request-transformer` that adds the key; other parts: TBD |
| S-L1 (was S-C1) | `gpt-6.1-terra` and `gpt-6-luna` TTFT and token rate, strict-schema streaming, quote accuracy, cached-prefix behaviour, rate tier, all through Kong | D31, D37, D9 budgets | TTFT or rate: shorter quotes, new target by Keshav; schema: TBD |
| S-E1 (replaces S-V1, closed as obsolete) | `text-embedding-3-small` query latency; luna rerank at 15 and 30 candidates: p95, failure rate (<= 0.3% of at least 1,000 calls) and score stability | D35, D36, D44 | embed: FTS only; rerank: a second equal call at 700 ms; if that also fails, tell Keshav the full-answer rate we can reach. The gate stays on ([ADR-061](../decision-logs.md#adr-061-no-rerank-score-means-passages-only)) |
| S-O1 | Python OTLP/SigV4 exporter to X-Ray | D24 | ADOT sidecar, then logs-only ([09.1](09-observability.md)) |
| S-D1 | Athena + dbt-athena on plain Parquet rewrite + gold rebuild | D14 | Parquet rewrite + proof row; Iceberg deferred (dev 7) |
| S-C2 | Cognito: same email in two tenants; custom attribute claim in the token | D21 | none decided (D27 says no multi-login) |
| Lambda | Lambda/EventBridge on the free plan | D25 TTL layer 2 (dev 5) | GitHub cron reaper only |

### 10.2 Unverified facts carried from proposal B (UNCONFIRMED)

pgvector iterative scan flags; CloudFront disable duration (affects the 25 min destroy cap); Cost Explorer API charge; S3 `force_destroy` on versioned objects; aws-nuke dry-run default and tag filters; ADOT sidecar status; Presidio DE/FR recall (unmeasured, English only); `halfvec(1024)` vs `vector(1024)` (ASSUMPTION carried from v2); Langfuse Hobby over-limit behaviour (unspecified, 09.3); HNSW build time and re-size trigger at 100k chunks on 1 GB RAM (05).
- Langfuse erasure (delete) path: Hobby deletion is provider-bound; open.
- RDS TLS enforcement: force_ssl and client verification not decided; open.
- env-admin IAM tag condition: restricting env-admin to env-tagged resources not decided; open.

Added by v3.1, all UNCONFIRMED:
- Models: terra latency and tokens/s; luna rerank p95 < 700 ms and failures within the 1,500 ms timeout; query-embed latency; the account's OpenAI rate tier; prompt-cache minimum prefix length and hit rate; German and French quality of `text-embedding-3-small` on our corpus (unmeasured); OpenAI retention terms.
- Kong: `preserve` for embeddings; pass-through of request fields (read from source at 3.9.1, not run on 3.9.5); `store: false` through Kong; `x-ratelimit-*` headers through Kong; `ai-proxy` body size default.
- Not decided: how the Langfuse unit cap stops the plugin export (TBD, [09.3](09-observability.md#93-langfuse-hobby-and-unit-budget)).
- `/llm/answer` exposure test: CLOSED. A plan test asserts that the public ALB has no Kong target and its default action is a fixed 404 ([08 8.11](08-security-and-privacy.md#811-config-keys-failure-modes-and-done-checks)).
- `/readyz` path: the path is open. `_smoke.yml` needs `/readyz` ([09.6](09-observability.md)), but CloudFront forwards only `/v1/*` ([04](04-components-and-responsibilities.md)). OPEN: add a CloudFront behaviour, or have the smoke read the ALB target health and call a `/v1/*` route. E7 decides. Fact (v3.4): `/healthz` and `/readyz` through CloudFront give the HTML page, so the smoke uses the target health API or an authenticated `/v1` call.
- Spend made on the GitHub runner: CLOSED by D45. Runner files use the ledger export row with the `eval` tenant, and the import updates `used_usd` ([ADR-062](../decision-logs.md#adr-062-budget-per-tenant-with-reservations)). `budget_usd` still caps each eval run; `golden-gen` has no per-run cap (its only input is `n_candidates`).
- `fa_eval` writes only `llm_ledger`, `tenant_budget` and `budget_reservation`; the role test must allow exactly those ([05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)).
- Cross-vendor audit: the judge vendor is OPEN, not decided.

Added by v3.3 (UNCONFIRMED unless marked):
- Edge: FastAPI support for the Starlette `max_body_size` limit. AWS names no SSE support for CloudFront or the ALB, so test it end to end.
- Kong service: whether ECS honours `STOPSIGNAL`. Not checked: the Kong 3.9.5 keep-alive default and whether `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT` overrides it cleanly; the uvicorn and ALB 502 cause is inference (test both in E7-T8 and E8-T24). ASSUMPTION: plain HTTP from the internal ALB to Kong inside the VPC is acceptable.
- Kong OSS: no statement of support for OSS 3.9 was found.
- Images: whether a copy by digest keeps the same digest (the check fails closed, [15](15-images-and-rollback.md)); the ECR basic scan price.
- Rollback: documented rollback times; the times in [15](15-images-and-rollback.md) are ESTIMATE.
- Demo: ECS and Fargate on the free plan.

Added by v3.4 (UNCONFIRMED):
- Whether CloudFront adds the response headers to error answers.
- CORS of the Cognito `/oauth2/revoke` call from a browser.
- Whether `oasdiff` compares the `text/event-stream` body.
- The GitHub approval count when `all` calls two deploys.

Two risks of v3.1:
- Full answer p95 < 8 s is at risk with about 800 output tokens: about 124 tok/s needed (ESTIMATE). S-L1 measures it.
- OpenAI tokens per minute and the monthly usage cap of the tier limit the load before the servers do ([ADR-060](../decision-logs.md#adr-060-control-openai-tokens-not-slots)). Which tier the account has stays UNCONFIRMED (S-L1).

Source: proposal B "UNCONFIRMED list", `memory/workflows/wf-20261213-1421-3a8e/proposals/B-production.md`.

### 10.3 Open after E1

| Question | Why it matters | Owner ticket |
|---|---|---|
| Should text search use an OR query or keywords instead of the current `websearch_to_tsquery`? (measure on the golden set) | a whole question must match all its words, so the FTS leg, also the only leg when degraded, can return nothing. The OR-word search is planned in E2-T7, not merged | E5-T10 |
| Which value should `SIMILARITY_FLOOR` have? (the no-score case itself is decided, [ADR-061](../decision-logs.md#adr-061-no-rerank-score-means-passages-only)) | while it is unset, every turn without a rerank score gets passages only | E5-T10 |
| Should one parent be limited among the 6 rerank places? | children of one parent can fill several places with the same parent text | E5-T10 |
| What if `doc_version` is later than `as_of`? | the citation can name a version that did not exist on that date | E2-T10 (E6-T1 re-reads by `doc_version`) |
| When does `fa_worker` get INSERT on `ingest_jobs` and `outbox`? | it has SELECT and UPDATE only, so it cannot create jobs or events | E4-T2 |
| When does `fa_worker` get INSERT on `quarantine_items`? | it has SELECT and UPDATE only, so it cannot quarantine | E4-T8 |
| Which policy lets `fa_owner` seed under FORCE RLS? | a data migration runs as `fa_owner` and needs its own policy | E4-T10 |
| How is role creation run on RDS? | migration 0003 must run as an admin with CREATEROLE that owns the database | E7-T7 |
| Should a client `X-Request-Id` be checked for length and format? CLOSED: yes, the api edge middleware validates it (E2-T15) | it goes to each log line and back in the response header | E7-T17 takes the id from the middleware |
| Should the handlers in `src/main.py` stop logging exception text? | they log `str(exc)` and tracebacks; driver messages can hold values (`hide_parameters` hides only bound parameters) | E7-T17 (E2-T10 for its own route) |
| Should `LANGFUSE_HOST` get the https and userinfo check of the other URLs? | it has no check, and the Langfuse keys are sent to that host | E2-T14 |
| How should the static `valid_range @>` guard cover what it misses? | it misses comma joins, built strings, quoted names and files outside `src/retrieval`, and a predicate in a comment counts as present | E6-T1 (it adds the next chunk re-read SQL) |
| Should `refetch_cited_chunks` key chunks by tenant and id? (theoretical) | the primary key is `(tenant_id, id)`, so the same UUID in the own and the public tenant would check the wrong row | E6-T1 |

### 10.4 Work outside arch/ caused by v3.1

Not done yet. The merged code and the tickets still describe the replaced providers; Keshav updates epics and tickets later.

| Area | What must change |
|---|---|
| Merged E1 code | `backend/src/retrieval/embeddings.py` and `rerank.py`, config keys, cassette and `gate_thresholds.json` use Voyage and must be replaced |
| `backend/src/main.py` | imports `anthropic` |
| Gate thresholds | the committed thresholds are invalid for the luna reranker; fit them again |
| Epics and tickets | mostly E2 (E2-T4, E2-T5, E2-T10, E2-T11, E2-T14 and the removed #377), E4 ingest, E5 arms and gate, E7 Kong |

### 10.5 Open questions for Keshav (v3.2)

Work continues with the recommendation.

| # | Question | Recommendation |
|---|---|---|
| 1 | A second model provider? | No. Revisit if full answers miss 99.5% in 2 months of 3, or a contract asks. We found no uptime promise from OpenAI for this plan |
| 2 | A reranker that is not OpenAI? | No. Revisit if luna fails the 0.3% failure rule even with a second call, or the 2-point quality rule |
| 3 | A domain name for prod? | Yes; HTTPS to the origin needs it |
| 4 | Budget per tenant? | Start at $50 a month per tenant (about 5,300 questions, ESTIMATE), alert at 80% |
| 5 | How long to keep messages? | 90 days, but ask a lawyer first: financial-advice records may need years. The message part of the retention job stays off until then |
| 6 | Copy backups to a second region? | No, until a contract asks. Until then a lost region means lost service and possibly lost data |
| 7 | First load step? | L1 (about $2,257 a month at full L1 load, ESTIMATE, [2.5](02-quality-attributes.md#25-cost-monthly-us-east-1)). Buy OpenAI credit for Launch first; before L2, reach Grow and ask about the ramp limit |
| 8 | Langfuse Core ($29) or Pro ($199)? | Core. Pro when a customer asks for SOC 2 |

### 10.6 Not decided (v3.2)

| Item | Why, and who decides |
|---|---|
| Real speed and CPU: terra tokens/s, CPU per turn, memory with 2 Presidio processes in 4 GB, search time | not measured. E2-T4 and E8-T24 decide; task counts can be wrong by 2x |
| 15 rerank candidates and the similarity floor | need the golden set (E5-T10) |
| Is partial text shown before a crash a legal record? | needs a lawyer. If yes, save each released sentence in Postgres |
| SSE through CloudFront and the public ALB | not documented; E7-T1, E9-T2 (end to end) |
| VPC origin with a private ALB | free and safer, but a second network shape. Prefix list and secret header hold for now; decide at the first security review |
| OpenAI ramp limit: per model or not | NOT documented; ask OpenAI before L2 |
| Table partitions | needed near L3, when batch deletes fall behind (30M ledger rows a month) |
| Not built, with a trigger: semantic cache, read replica, Savings Plans, Kafka, microservices | triggers in [07 7.0](07-scaling-failure-modes-and-recovery.md#scale-triggers); no number justifies the last two |
| ECS or EKS | CLOSED: ECS Fargate ARM in demo and prod ([ADR-068](../decision-logs.md)); Kubernetes manifests stay outside the release path ([ADR-069](../decision-logs.md)). Review each quarter against the flip triggers in ADR-068 |
