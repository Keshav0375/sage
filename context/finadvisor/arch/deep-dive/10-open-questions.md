> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 10. Open questions (v3, AWS)

Spikes and unverified facts only; every decided item is in `decision-logs.md` (ADR-040 to ADR-057), [decision-v3](../../library/research/r5/decision-v3.md) (D1-D28) and [decision-v3.1](../../library/research/r5/decision-v3.1.md) (D29-D39). Each spike is a phase 0 task (days 1-2, parallel, <= half a day, each blocks one decision; D26) and its result is recorded as an ADR addendum. The spikes with gates and fallbacks are also in [architecture part 6](../architecture.md#6-risks-and-unconfirmed-spikes). The v2 list (Kong `X-Serverless-Authorization`, private-DNS `run.app`, Cloud SQL start time, Model Armor latency, Identity Platform same-email, Confluent limits, BigQuery time travel, second-region prices, publisher-document legal view) is superseded and kept in git history.

### 10.1 Phase 0 spikes

| Id | Question | Gates | Fallback |
|---|---|---|---|
| S-A1 | CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings | D22 edge, D5 | ALB HTTPS with an imported self-signed cert, SPA served by api |
| S-K1 (grown) | Kong 3.9.5 without a licence: edge SSE no-buffer; which OSS plugins load unlicensed; `ai-proxy` chat SSE not buffered; pass-through of `response_format`, `reasoning_effort`, `stream_options`, `store`; body size; `preserve` for embeddings; Ollama through `upstream_url`; custom plugin loading and trace export | D22, D33, D34, 06.5 | embeddings: plain Kong service with `request-transformer` that adds the key; other parts: TBD |
| S-L1 (was S-C1) | `gpt-6.1-terra` and `gpt-6-luna` TTFT and token rate, strict-schema streaming, quote accuracy, cached-prefix behaviour, rate tier, all through Kong | D31, D37, D9 budgets | TTFT or rate: shorter quotes, new target by Keshav; schema: TBD |
| S-E1 (replaces S-V1, closed as obsolete) | `text-embedding-3-small` query latency; luna rerank latency and score stability | D35, D36 | embed: FTS only; rerank: raise the budget, 15 candidates, or RRF order only |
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
- Models: terra latency; luna rerank inside 700 ms; query-embed latency; the account's OpenAI rate tier; prompt-cache minimum prefix length and hit rate; German and French quality of `text-embedding-3-small` on our corpus (unmeasured); Ollama schema adherence; OpenAI retention terms.
- Kong: `preserve` for embeddings; pass-through of request fields (read from source at 3.9.1, not run on 3.9.5); `store: false` through Kong; `x-ratelimit-*` headers through Kong; `ai-proxy` body size default.
- Not decided: the `rate-limiting` value on `/llm/*` (TBD, after S-L1); how the Langfuse unit cap stops the plugin export (TBD, [09.3](09-observability.md#93-langfuse-hobby-and-unit-budget)).
- `/llm/answer` exposure test: the ALB accepts only the CloudFront prefix list, so how the test reaches the ALB is OPEN. Candidates: assert the ALB listener rules and security group in CI, or send the test through CloudFront and check that it never reaches Kong.
- `/readyz` path: `80-smoke` calls it through CloudFront ([09.6](09-observability.md)), but CloudFront forwards only `/v1/*` ([04](04-components-and-responsibilities.md)). OPEN: add a CloudFront behaviour, or have the smoke read the ALB target health and call a `/v1/*` route. E7 decides.
- Spend made on the GitHub runner (judge calls, the ladder, golden-gen): the runner cannot reach the private RDS, so this spend has no path into `llm_ledger` and the $25 stop does not see it. OPEN. Until it is decided, `budget_usd` caps `eval-run` only; `golden-gen` has no spend cap (its only input is `n_candidates`). E5 decides.
- `fa_eval` is read-only in [05-1](05-1-rls-indexes-versioning-and-deletion.md), and [05](05-data-model-and-storage.md) gives it `llm_ledger` INSERT as an ASSUMPTION; the role test must allow exactly that one grant.
- Cross-vendor audit: the judge vendor is OPEN. A local Ollama model is a $0 candidate (quality UNCONFIRMED); it is not decided.

Two risks of v3.1:
- Full answer p95 < 8 s is at risk with about 800 output tokens: about 124 tok/s needed (ESTIMATE). S-L1 measures it.
- Luna rerank at 2 QPS sustained needs about 18k x 120 = 2.2M tokens/min (ESTIMATE). This is above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24). Fewer candidates or a higher tier fixes it. Which tier the account has stays UNCONFIRMED (S-L1).

Source: proposal B "UNCONFIRMED list", `memory/workflows/wf-20261213-1421-3a8e/proposals/B-production.md`.

### 10.3 Open after E1

| Question | Why it matters | Owner ticket |
|---|---|---|
| Should text search use an OR query or keywords instead of the current `websearch_to_tsquery`? (measure on the golden set) | a whole question must match all its words, so the FTS leg, also the only leg when degraded, can return nothing | E5-T10 |
| Should the gate accept with no score check while luna rerank is down? | weak retrieval can reach the LLM | E5-T10 |
| Should one parent be limited among the 6 rerank places? | children of one parent can fill several places with the same parent text | E5-T10 |
| What if `doc_version` is later than `as_of`? | the citation can name a version that did not exist on that date | E2-T4 (E6-T1 re-reads by `doc_version`) |
| When does `fa_worker` get INSERT on `ingest_jobs` and `outbox`? | it has SELECT and UPDATE only, so it cannot create jobs or events | E4-T2 |
| When does `fa_worker` get INSERT on `quarantine_items`? | it has SELECT and UPDATE only, so it cannot quarantine | E4-T8 |
| When does `fa_worker` get SELECT on `erasure_ledger`? | it can write the ledger but cannot read it back | E4-T10 |
| Which policy lets `fa_owner` seed under FORCE RLS? | a data migration runs as `fa_owner` and needs its own policy | E4-T11 |
| How is role creation run on RDS? | migration 0003 must run as an admin with CREATEROLE that owns the database | E7-T5 |
| Should a client `X-Request-Id` be checked for length and format? | it goes to each log line and back in the response header with no check | E8-T8 |
| Should the handlers in `src/main.py` stop logging exception text? | they log `str(exc)` and tracebacks; driver messages can hold values (`hide_parameters` hides only bound parameters) | E8-T8 (E2-T4 for its own route) |
| Should `LANGFUSE_HOST` get the https and userinfo check of the other URLs? | it has no check, and the Langfuse keys are sent to that host | E2-T8 |
| How should the static `valid_range @>` guard cover what it misses? | it misses comma joins, built strings, quoted names and files outside `src/retrieval`, and a predicate in a comment counts as present | E6-T1 (it adds the next chunk re-read SQL) |
| Should `refetch_cited_chunks` key chunks by tenant and id? (theoretical) | the primary key is `(tenant_id, id)`, so the same UUID in the own and the public tenant would check the wrong row | E6-T1 |

### 10.4 Work outside arch/ caused by v3.1

Not done yet. The merged code and the tickets still describe the replaced providers; Keshav updates epics and tickets later.

| Area | What must change |
|---|---|
| Merged E1 code | `backend/src/retrieval/embeddings.py` and `rerank.py`, config keys, cassette and `gate_thresholds.json` use Voyage and must be replaced |
| `backend/src/main.py` | imports `anthropic` |
| Gate thresholds | the committed thresholds are invalid for the luna reranker; fit them again |
| Epics and tickets | mostly E2 (E2-T1, T2, T4, T5, T7, T8), E4 ingest, E5 arms and gate, E7 Kong |
