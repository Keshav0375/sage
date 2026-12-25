> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
### 4.14 Key flows (v3, AWS)

Source: decision-v3 D1-D9, D11, D17, D25, D28; [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29, D33-D37; the per-stage table is [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9). v2 flows 3 (ACL change by polling), 5 and 6 (`demo-up`, `demo-down` on GCP) are superseded: ACL changes are a seed or migration step ([05](05-data-model-and-storage.md) "Not carried"); build and destroy are [14.5](14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052) and [14.6](14-delivery-workflows.md#146-env-down-and-sweep-d25). Rollup diagram: [architecture-diagram.md](../architecture-diagram.md) section 3.

#### Flow 1: chat request

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser SPA
    participant K as CloudFront, ALB, Kong
    participant A as api (single task)
    participant D as RDS Postgres
    participant G as Kong llm routes (same container)
    participant O as OpenAI (Ollama in local compose only)
    participant L as Langfuse
    B->>K: POST /v1/chat, Bearer Cognito token, Idempotency-Key, optional as-of chip
    K->>K: strip identity and X-FA-* headers, rate limit, size limit, correlation-id, no buffering
    K->>A: proxy on localhost
    A->>A: verify JWT (cached JWKS), tenant and sub from claims, role from users, home_cell mismatch returns 421
    A->>D: short tx: insert turn_events seq 0 (ON CONFLICT DO NOTHING), user message
    A->>A: guard_in: size cap, Presidio, injection heuristics, as_of resolve
    par cache and embed
        A->>D: answer_cache lookup (exact key, D8)
    and
        A->>G: /llm/embeddings, query (text-embedding-3-small, dimensions 1024)
        G->>O: embeddings
    end
    A->>D: hybrid SQL under RLS (HNSW + FTS, RRF k=60, valid_range @> as_of), top 30
    A->>G: /llm/aux, gpt-6-luna scores 30 candidates, keep 6 (timeout 700 ms, else RRF order, retrieval_degraded)
    G->>O: chat, structured output
    A-->>B: SSE meta, status
    A->>A: confidence gate (top score + top1-top6 gap, D7)
    alt gate fails
        A-->>B: SSE refusal NO_FIRM_DOCUMENTATION (no answer call, rerank cost about $0.002)
    else gate passes
        A->>G: llm_gateway stream to /llm/answer, passages S1 to S6, strict JSON schema
        G->>O: chat stream (gpt-6.1-terra, reasoning_effort none)
        O-->>G: JSON deltas, usage
        G-->>A: SSE not buffered
        G-->>L: langfuse-tracer, one generation per /llm call, after the call
        A->>A: parse sufficient first, then each sentence, citation + numeric verifiers, PII-out scan
        A-->>B: SSE delta, citation (ping every 15 s), or refusal INSUFFICIENT_CONTEXT
    end
    A->>D: short tx: persist message, turn_events, outbox rows, cache write, spend ledger append
    A-->>B: SSE done
```

Notes:
1. The database is never held open across the LLM call; each `D` step is its own transaction with the tenant set for RLS (D13, 12.2).
2. Failure at any step produces one SSE `error` with a code ([06](06-interfaces-and-contracts.md) 6.1), never exception text. Retry only before the first token (D5).
3. Langfuse and OTel spans are emitted asynchronously and never block the stream (D24, [09](09-observability.md)).
4. The `worker` relays outbox rows later; chat does not wait for it (D11, D28).
5. A failed or interrupted turn is not cached (12.6). Tier degrade to `gpt-6-luna` (`/llm/degrade`) emits `degraded`; budget at $25 returns retrieval-only passages (12.2 stage 9).

#### Flow 2: ingest

```mermaid
sequenceDiagram
    autonumber
    participant GH as GitHub workflow (ingest+index)
    participant R as ecs run-task ingest (api image)
    participant S as Source
    participant S3 as S3
    participant G as Kong sidecar (same task)
    participant O as OpenAI
    participant L as Langfuse
    participant D as RDS Postgres
    participant W as worker
    GH->>R: run-task, corpus skeleton or full
    R->>S: Connector.list() / fetch() (declared User-Agent, throttled)
    R->>S3: bronze/ by sha256 (bronze cache in bootstrap bucket skips refetch)
    R->>R: parse, section, silver, then ingest scan (injection patterns, PII)
    alt scan hit
        R->>S3: quarantine/ and insert quarantine_items
    else clean
        R->>R: Presidio, chunk <= 512 tokens with section path
        R->>G: /llm/embeddings, cache misses only (sha256(chunk)+model+dim)
        G->>O: embeddings
        G-->>L: generation (langfuse-tracer)
        R->>D: publish tx: versions, chunks, HNSW, corpus_epoch bumped last, outbox IngestPublished
    end
    R->>R: dbt run (Athena gold: corpus_stats, eval_results, llm_usage)
    W->>D: relay outbox rows (SKIP LOCKED)
```

The contextual prefix (arm A3) uses `gpt-6-luna` through `/llm/aux`. Steps and tables: [05.6](05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28). Embedding generations are blue/green with an active pointer (D12); `reindex-drill` flips and rolls back ([14.5](14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)).

#### Flow 3: eval gate in PR CI

On a GitHub-hosted runner: lint, mypy, unit tests, a pgvector service container, terraform fmt/validate, tflint, checkov, then the replay eval smoke (40 fixtures, `LLM_MODE=replay`, 0 live calls, <= 5 min; target `local`) (D17). The smoke needs no Kong: cassettes are recorded and replayed in `llm_gateway`. An `eval-probe` run-task in a built env makes only retrieval, rerank and answer calls through its own Kong sidecar (D33); judge calls go through the Kong container on the GitHub runner ([14.5a](14-delivery-workflows.md)). Failure blocks the PR. The retrieval ladder and golden filters use the same `local` target; the full quality run uses `env` against the live URL in the `evals` job of `env-up` ([13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation), [14.3](14-delivery-workflows.md#143-pr-ci-d17)).

#### Flow 4: build and destroy

`bootstrap` (once) -> `infra` -> `ingest+index` -> `backend` -> `frontend` -> `evals` -> `report`; then `env-down` (export ledger, stop service, destroy edge and app, empty buckets, destroy core, call `sweep`); failure of `env-up` auto-runs `env-down` unless `keep_on_fail` (D25, ADR-052). Contracts and timings: [14](14-delivery-workflows.md).
