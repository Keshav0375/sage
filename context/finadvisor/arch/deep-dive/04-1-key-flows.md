> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
### 4.14 Key flows (v3, AWS)

Source: decision-v3 D1-D9, D11, D17, D25, D28; [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29, D33-D37; the per-stage table is [12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9). v2 flows 3 (ACL change by polling), 5 and 6 (`demo-up`, `demo-down` on GCP) are superseded: ACL changes are a seed or migration step ([05](05-data-model-and-storage.md) "Not carried"); build and destroy are [14.5](14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052) and [14.6](14-delivery-workflows.md#146-env-down-and-sweep-d25). Rollup diagram: [architecture-diagram.md](../architecture-diagram.md) section 3.

#### Flow 1: chat request

![Flow 1: chat request](../diagrams/04-1-flow-1-chat-request.png)

[Diagram source](../diagrams/04-1-flow-1-chat-request.mmd)

Notes:
0. Path: Browser -> CloudFront + WAF -> public ALB -> api; SSE returns the same way. Kong is not on the user path. The api middleware strips headers, counts the fuse and sets `X-Request-Id` ([4.5](04-components-and-responsibilities.md#45-api-modules-container-api); owners: [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). The api sends each `/llm/*` call through the internal ALB to the `kong` service ([4.3](04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34)).
1. The database is never held open across the LLM call; each `D` step is its own transaction with the tenant set for RLS (D13, 12.2). Order: request limits in Valkey, turn row (`turn_events` seq 0, the idempotency key), `guard_in`, budget reserve (before the first paid call), then the cache lookup and the query embed.
2. A cache hit re-reads the cited passages under RLS and re-runs the verifiers. Released events go to the Valkey stream only after the verifiers pass; resume, heartbeat and gap rules are in [4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058). The turn ends by saving the message and settling the reservation, also after an error or a client disconnect ([09.5](09-observability.md#95-spend-control)).
3. Failure at any step produces one SSE `error` with a code ([06](06-interfaces-and-contracts.md) 6.1), never exception text. Retry only before the first token (D5).
4. Langfuse and OTel spans are emitted asynchronously and never block the stream (D24, [09](09-observability.md)).
5. The `worker` relays outbox rows later; chat does not wait for it (D11, D28).
6. A failed or interrupted turn is not cached (12.6). Tier degrade to `gpt-6-luna` (`/llm/degrade`) emits `degraded`. A tenant over its monthly budget gets the cached answer if there is one, else passages only; other tenants are not affected ([09.5](09-observability.md#95-spend-control)). No rerank score also returns passages only ([12.11](12-ai-system.md#1211-confidence-gate-d7)).

#### Flow 2: ingest

![Flow 2: ingest](../diagrams/04-1-flow-2-ingest.png)

[Diagram source](../diagrams/04-1-flow-2-ingest.mmd)

The ingest task uses its own OpenAI project and key and reserves budget for each batch ([09.5](09-observability.md#95-spend-control)). The contextual prefix (arm A3) uses `gpt-6-luna` through `/llm/aux`. Steps and tables: [05.6](05-data-model-and-storage.md#56-ingest-pipeline-outbox-and-connectors-d11-d28). Embedding generations are blue/green with an active pointer (D12); `reindex-drill` flips and rolls back ([14.5](14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052)).

#### Flow 3: eval gate in PR CI

On a GitHub-hosted runner: lint, mypy, unit tests, a pgvector service container, terraform fmt/validate, tflint, checkov, then the replay eval smoke (40 fixtures, `LLM_MODE=replay`, 0 live calls, <= 5 min; target `local`) (D17). The smoke needs no Kong: cassettes are recorded and replayed in `llm_gateway`. An `eval-probe` run-task in a built env makes only retrieval, rerank and answer calls through its own Kong sidecar (D33); judge calls go through the Kong container on the GitHub runner ([14.5a](14-delivery-workflows.md)). Failure blocks the PR. The retrieval ladder and golden filters use the same `local` target; the full quality run uses `env` against the live URL in the `evals` job of `env-up` ([13.5](13-evaluation-and-llmops.md#135-offline-and-online-evaluation), [14.3](14-delivery-workflows.md#143-pr-ci-d17)).

#### Flow 4: build and destroy

`bootstrap` (once) -> `infra` -> `ingest+index` -> `backend` -> `frontend` -> `evals` -> `report`; then `env-down` (export ledger, stop services, destroy edge and app, empty buckets, destroy core, call `sweep`); failure of `env-up` auto-runs `env-down` unless `keep_on_fail` (D25, ADR-052). Contracts and timings: [14](14-delivery-workflows.md).

#### Flow 5: erasure

The `erasure-drill` run-task erases; the steps and checks are in [5.15](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047). Order: ledger row in Postgres, tombstone to S3, erase Postgres and S3, `cache.purge` outbox row, the `worker` purges Valkey twice ([4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058)), then the proof.
