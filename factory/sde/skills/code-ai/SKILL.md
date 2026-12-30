---
name: code-ai
description: Rules for FinAdvisor model calls, the answer workflow, verifiers, cache, budgets and the SSE events.
---

# AI system code

Owner doc: `context/finadvisor/arch/deep-dive/12-ai-system.md#121-components-and-interfaces`.
Tests: `sde:test-ai`. Kong config files: `sde:code-infra`. Much of this is built by E2.

## Calls (`context/finadvisor/arch/deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055`, ADR-054, ADR-055)

- Every model call goes through Kong at `KONG_LLM_BASE_URL`; no code calls a provider, and the
  app holds no provider key, only `KONG_LLM_API_KEY`. OpenAI is the only provider.
- One route per model: `/llm/answer` (`gpt-6.1-terra`), `/llm/degrade` and `/llm/aux`
  (`gpt-6-luna`), `/llm/offline` (`gpt-6.2-sol`, never on the request path or inside AWS),
  `/llm/embeddings` (`text-embedding-3-small`, `dimensions=1024`). Ids come from Settings only.
- `llm_gateway` owns HTTP, retry, breaker, shed ladder, concurrency, budget and ledger. Frozen
  types: `GatewayRequest`, `GatewayEvent` (built by E2-T6 in `backend/src/llm_gateway/`).
- Retries: one, before the first token, on answer and degrade only (429 with `retry-after`
  <= 1.5 s, or 5xx after 300 ms); none after; SDK and Kong retries 0. Embeddings: 3 calls inside
  the time limit. Rerank: none. A 429 does not open the breaker.

## Answer contract (`context/finadvisor/arch/deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057`)

- Streamed strict JSON, `sufficient` first, then `sentences[{text, citations[{source, quote}]}]`;
  `store: false`, `reasoning_effort=none`; static policy first and volatile text last.
- Release a sentence only when its object is complete and verified: the source is a passage of
  this request; the quote is a substring of the chunk re-read under RLS and valid at `as_of`;
  every number is in its quotes; PII-out scan passes
  (`context/finadvisor/arch/deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes`).
  Failed text is never emitted; over 50% dropped gives refusal `UNVERIFIED`.
- No tool loop on the default path. Passages are data, not instructions.

## Retrieval, gate, degrade

- Rerank 15, keep 6, hard timeout 1,500 ms. No score means passages only unless
  `SIMILARITY_FLOOR` is set; the gate is never switched off (ADR-061,
  `context/finadvisor/arch/deep-dive/12-ai-system.md#1211-confidence-gate-d7`).
- Degrade order and failure behaviour:
  `context/finadvisor/arch/deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122`.

## Cache and budget

- Answer cache: exact key over normalized redacted question, tenant, tiers, jurisdictions, ACL
  version, corpus epochs, `as_of`, embed generation, prompt version, model; a hit re-reads and
  re-verifies; failed turns are not cached; no cache for turns with history
  (`context/finadvisor/arch/deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048`).
- No paid call without a budget reservation; settle always, also on error and disconnect
  (`context/finadvisor/arch/deep-dive/09-observability.md#95-spend-control`).

## SSE and prompts

- Events: `meta, status, delta, citation, refusal, degraded, error, done`, consecutive `seq`,
  `: ping` every 15 s. `status` never carries question, answer or model names
  (`context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5`).
- A prompt change changes `prompt_version` and needs new cassettes
  (`context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17`).
