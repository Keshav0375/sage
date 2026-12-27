# finadvisor: deep-dive index

> Back to [architecture](../architecture.md) · [diagram](../architecture-diagram.md) · [ADRs](../decision-logs.md) · [state](../state.md)

One component or concern per file. Binding; agents read by section. v3.3 (AWS, [decision-v3.3](../../library/research/r6/decision-v3.3.md), ADR-068 to ADR-077) wins over [decision-v3](../../library/research/r5/decision-v3.md), [decision-v3.1](../../library/research/r5/decision-v3.1.md) and any older text; files marked "v2 history" keep GCP text only as history. v3.4 ([decision-v3.4](../../library/research/r6/decision-v3.4-build-first-demo-last.md), ADR-078, ADR-079) also binds.

- [00-as-built-baseline.md](00-as-built-baseline.md): the MVP as built at d6c2bd3 (history), with a v3 header.
- [01-context-and-goals.md](01-context-and-goals.md): goal, decisions, non-goals, MVP gaps mapped to v3 fixes (v3 rewrite).
- [02-quality-attributes.md](02-quality-attributes.md): latency, scale, quality gates, cost, erasure promise (v3 rewrite).
- [03-system-context-and-boundaries.md](03-system-context-and-boundaries.md): system context, trust and egress boundaries; OpenAI reached only through Kong (v3.1).
- [04-components-and-responsibilities.md](04-components-and-responsibilities.md): containers and components; the api is the edge, Kong is internal and serves `/llm/*`.
- [04-1-key-flows.md](04-1-key-flows.md): chat, ingest and other critical flows; model calls go through Kong (v3.1).
- [04-2-source-lifecycle-and-cells.md](04-2-source-lifecycle-and-cells.md): SUPERSEDED (v2 history) by ADR-046, ADR-047, ADR-049.
- [05-data-model-and-storage.md](05-data-model-and-storage.md): v3 tables, roles, S3 layers.
- [05-1-rls-indexes-versioning-and-deletion.md](05-1-rls-indexes-versioning-and-deletion.md): RLS, indexes, hybrid SQL, cache, versions, erasure.
- [06-interfaces-and-contracts.md](06-interfaces-and-contracts.md): HTTP API, SSE, outbox contract, Kong, connector (v3 rewrite).
- [07-scaling-failure-modes-and-recovery.md](07-scaling-failure-modes-and-recovery.md): partly superseded (v2 history); section 7.0 is v3-current; v3 failure table lives in [12](12-ai-system.md) and [14](14-delivery-workflows.md).
- [08-security-and-privacy.md](08-security-and-privacy.md): authentication, network, secrets, leak paths, guards on AWS.
- [09-observability.md](09-observability.md): Langfuse, X-Ray, CloudWatch, alarms, budgets, spend ledger.
- [10-open-questions.md](10-open-questions.md): spikes and unverified facts (v3 rewrite; spikes also in architecture part 6).
- [11-tech-stack.md](11-tech-stack.md): AWS stack table with pinned versions.
- [12-ai-system.md](12-ai-system.md): agent workflow, models, answer contract, RAG, guardrails, cost.
- [12-1-token-limits-and-cost.md](12-1-token-limits-and-cost.md): cost per request, OpenAI token limits, tiers and shed ladder (12.9, 12.15).
- [13-evaluation-and-llmops.md](13-evaluation-and-llmops.md): four-arm ladder, judge gate, harness, prompts, LLMOps.
- [14-delivery-workflows.md](14-delivery-workflows.md): PR CI, environments, dispatch workflows, TTL, destroy and sweep, release.
- [15-images-and-rollback.md](15-images-and-rollback.md): Docker images, promotion, signing, retention, rollback per object.
- [16-everything-as-code.md](16-everything-as-code.md): every item as code, digest ownership, manual steps.
- [17-frontend.md](17-frontend.md): React frontend as its own system: contract, modules, login, headers, deploy, tests (v3.4).
- [history/07-scaling-failure-modes-and-recovery.md](history/07-scaling-failure-modes-and-recovery.md): superseded v2 text of 07.
