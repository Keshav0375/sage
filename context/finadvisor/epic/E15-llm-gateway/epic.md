---
key: "E15"
title: "LLM gateway and answer workflow"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-043", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":355,"id":7043430672,"node_id":"I_kwDOSfd6OM8AAAABo9I5EA","url":"https://github.com/Keshav0375/FinAdvisor/issues/355"}
updated: "2026-12-15"
---
## Goal
Lane L-GATEWAY: one in-process `llm_gateway` (`LLMGateway.stream(GatewayRequest)`) that calls Anthropic directly with native Citations, two `cache_control` breakpoints, `max_tokens` 600, a breaker, a Sonnet 5.5 to Haiku 5.5 to retrieval-only ladder, a $25/month hard stop and a ledger; plus the fixed retrieve-first answer workflow and the SSE contract the SPA builds to. Kong never proxies `/v1/messages`.

## Scope
Tickets (see plan.md section 3):
- E15-T1 spike S-C1 (citations, TTFT, rate tier, cache write cost)
- E15-T2 gateway v0 and the `GatewayRequest/GatewayEvent` freeze
- E15-T3 cost meter, `llm_ledger` appends, cassettes
- E15-T4 answer workflow and SSE mapper (SSE contract freeze)
- E15-T5 breaker, tier degrade, concurrency slot, rate throttle
- E15-T6 budget guard and ledger export
- E15-T7 Bedrock adapter stub, flag off
- E15-T8 Langfuse generation spans

Out of scope: retrieval, rerank, embeddings, answer cache logic (E16); verifiers and guards (E19); eval harness (E18); SSE client (E21); CloudFront and Kong config (E14).

## ADRs
ADR-043 (gateway, models, fallback), ADR-044 (answer contract, streaming, verifiers), ADR-048 (answer cache layout, consumed from E16), ADR-051 (spend control).

## Exit criteria
From 12.13, the parts this lane owns:
- Replay-mode smoke passes with 0 live calls: SSE event order, refusal path, sentinel path (full 40 fixtures with E18).
- Gateway test: only two `cache_control` markers in any request; no `output_config.format` on the answer call.
- `env` target (with E14, E16): first-token p50 < 2.0 s and p95 < 3.5 s after warm-up; full answer p95 < 8 s.
- Month-to-date ledger >= $25 returns retrieval-only; spike S-C1 result and ADR addendum committed.
