---
key: "E2"
title: "LLM gateway and answer workflow"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1"]
arch_refs: ["deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-edge-only-d22-r4", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-043-llm-gateway-models-and-fallback", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-048-answer-cache-in-postgres", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use", "decision-logs.md#adr-056-embeddings-text-embedding-3-small-rerank-by-gpt-6-luna", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers"]
issue: {"repo":"Keshav0375/FinAdvisor","number":355,"id":7043430672,"node_id":"I_kwDOSfd6OM8AAAABo9I5EA","url":"https://github.com/Keshav0375/FinAdvisor/issues/355"}
updated: "2026-12-25"
---
## Goal
Lane L-GATEWAY: every model call goes api -> Kong `/llm/*` -> OpenAI (or a local Ollama). One in-process `llm_gateway` (`LLMGateway.stream(GatewayRequest)`) returns a cited answer from a strict JSON contract, with a breaker, a `gpt-6.1-terra` to `gpt-6-luna` to retrieval-only ladder, a USD 25 monthly hard stop and a spend ledger. `POST /v1/chat` streams it over the SSE contract the SPA builds to. Only the Kong container holds the OpenAI key.

## Scope
Twelve tickets, in build order. `master` stays green after each one.
- E2-T9: spike S-K1, model part: prove on `kong:3.9.5` with a stub that Kong can carry every model call.
- E2-T10: the `kong/` service with six protected `/llm/*` routes, in compose and CI.
- E2-T1: spikes S-L1 and S-E1 through Kong (answer, embedding and rerank latency and quality; rate limit).
- E2-T2: gateway v0, the `GatewayRequest`/`GatewayEvent` freeze, strict JSON parser; removes the `anthropic` package.
- E2-T3: price table, `llm_ledger` appends inside the Kong transport, OpenAI cassettes.
- E2-T11: `text-embedding-3-small` embeddings through Kong, new embedding generation.
- E2-T12: `gpt-6-luna` rerank through Kong, demo gate refit; removes the last Voyage code.
- E2-T8: custom Kong plugin `langfuse-tracer`, one generation per call with no text.
- E2-T7: local Ollama route `/llm/local`, off by default; removes the Bedrock stub from the plan.
- E2-T4: answer workflow and SSE mapper (SSE contract freeze).
- E2-T5: breaker, tier degrade, concurrency slot, rate throttle.
- E2-T6: USD 25 budget stop and ledger export/import.

Out of scope:
- E3: SSE client and UI.
- E4: ingest, and the Kong sidecar it uses.
- E5: eval harness, golden set, the real gate fit, runner-side spend.
- E6: full verifiers and guards (E2 has the hooks only).
- E7: edge routes `/v1/*`, `X-FA-*` stripping of edge traffic, edge spike, AWS deployment.
- E8: api traces, metrics, `/readyz`, Langfuse unit cap.

## ADRs
- ADR-043: the in-process gateway, retrieval-only last tier and USD 25 stop.
- ADR-044: retrieve-first workflow, SSE events and sentence-gated release.
- ADR-048: the answer cache key and re-verification on a hit (consumed from E1).
- ADR-051: the `llm_ledger` is the spend truth, with a hard stop.
- ADR-054: all model egress through Kong, with the custom `langfuse-tracer` plugin.
- ADR-055: OpenAI models plus local Ollama, replacing the Anthropic and Voyage providers.
- ADR-056: `text-embedding-3-small` embeddings and `gpt-6-luna` rerank.
- ADR-057: JSON citation contract with own verifiers.

## Exit criteria
All run locally in docker compose, with a stub upstream or cassettes and no OpenAI key. Paths are in the FinAdvisor repo; `pytest` runs from `backend/`.
- [ ] `bash tests/kong/check_kong.sh` passes: 401 without `apikey`, 403 outside the allow list, optional routes 404 when off, one upstream request on a 500, and all rendered variants pass `kong config parse` (T10).
- [ ] `tests/compose/check_compose.sh` passes with `kong` healthy and fails if any other service gets `OPENAI_API_KEY` (T10).
- [ ] `bash tests/kong/check_langfuse_tracer.sh` passes: one generation per call, no `X-FA-*` upstream, no text exported, a Langfuse failure does not change the call (T8).
- [ ] `pytest tests/llm_gateway/test_payload.py tests/llm_gateway/test_parser.py tests/llm_gateway/test_retry.py` passes: exact strict-schema request; malformed output releases no unverified text (T2).
- [ ] `pytest tests/llm_gateway/test_transport_ledger.py tests/llm_gateway/test_cassettes.py tests/integration/test_llm_ledger.py` passes: chat, embedding and rerank calls are each ledgered; cassettes replay offline (T3).
- [ ] `pytest tests/unit/test_embed.py tests/unit/test_rerank.py tests/integration/test_v3_schema.py` passes, with the FTS-only and RRF fallbacks (T11, T12).
- [ ] `python scripts/fit_gate.py --check` and `python scripts/check_gate_committed.py` exit 0; the gate set is still labelled demo (T12).
- [ ] `pytest tests/llm_gateway/test_local.py` passes: `/llm/local` is off by default and keeps the same answer contract (T7).
- [ ] `pytest tests/chat_pipeline tests/integration/test_chat.py` passes: SSE event order, refusal and `sufficient=false` paths, idempotent replay, no leak of question text (T4). The 40-fixture smoke belongs to E5.
- [ ] `pytest tests/llm_gateway/test_breaker.py tests/llm_gateway/test_degrade.py tests/llm_gateway/test_concurrency.py tests/chat_pipeline/test_busy.py` passes (T5).
- [ ] `pytest tests/llm_gateway/test_budget.py tests/integration/test_ledger_export.py` passes: at USD 25 no paid call is made and the answer is retrieval-only (T6).
- [ ] `bash backend/scripts/spikes/s_k1/run.sh` and `pytest tests/spikes` pass; `docs/spikes/S-K1.md`, `S-L1.md` and `S-E1.md` are committed with their ADR addendum text. Without an OpenAI key every live number is marked `UNVERIFIED` (T9, T1).

Measured later, not E2 exit criteria (arch 12.13, `env` target): first-token p50 < 2.0 s and p95 < 3.5 s after warm-up, full answer p95 < 8 s. Owner: E7 (the environment), with the smoke set from E5.
