---
key: "E2-T12"
title: "Circuit breaker, terra to luna to retrieval-only, concurrency slot"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T6", "E2-T11"]
arch_refs: ["deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "deep-dive/12-ai-system.md#1210-config-keys-v31-target", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use", "deep-dive/12-ai-system.md#1215-openai-token-limits-tiers-and-shed-ladder-d43-adr-060", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-060-control-openai-tokens-not-slots"]
issue: {"repo":"Keshav0375/FinAdvisor","number":376,"id":7043456444,"node_id":"I_kwDOSfd6OM8AAAABo9KdvA","url":"https://github.com/Keshav0375/FinAdvisor/issues/376"}
branch: "feat/E2-T12-breaker-tier-degrade-concurrency"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/551"
updated: "2026-12-27"
---
## Summary
Add the circuit breaker, the `gpt-6.1-terra` to `gpt-6-luna` to retrieval-only ladder, the in-flight slot with a short queue, and the token shed ladder to `llm_gateway`.

## Description
Arch 12.3: "Circuit breaker, per process: opens after 5 failures in 30 s for 30 s ... A 429 does not open it." Arch 12.15: "Control tokens, not slots." Retry, breaker, degrade, shed ladder and concurrency live in `llm_gateway`; Kong retries are 0 on `/llm/*`. E2-T6 made `backend/src/llm_gateway/` with the one pre-first-token retry in `gateway.py`; E2-T7 the ledger in `transport.py`. All of this ticket applies to requests with role `answer` (ASSUMPTION: `offline`, `embeddings` and `aux` are not on the answer path).

**`breaker.py` (new).** One breaker per model, state in the gateway instance (one per process), clock injected.
- Opens after `BREAKER_FAILS=5` failures within `BREAKER_WINDOW_S=30`; stays open 30 s; then one probe call, success closes it, failure reopens it (the probe is an ASSUMPTION).
- A failure is each failed attempt: 5xx, transport error, or a drop after the first token. A 429 never counts and never opens the breaker. Other 4xx and `MALFORMED_OUTPUT` do not count (ASSUMPTION).

**Degrade (`gateway.py`, change).** Only before the first content token.
1. Terra: the E2-T6 retry rule applies first. When it is exhausted (429, 5xx or a transport error), or terra's breaker is open, emit `degraded(reason="answer_model_unavailable")`, then send the same request with `role="degrade"`, `model=DEGRADE_MODEL` (route `/llm/degrade`, same prompt and schema, same retry rule).
2. Luna fails or its breaker is open: emit `degraded(reason="retrieval_only")`, then `done(stop_reason="retrieval_only")`, no model text. The reason strings are ASSUMPTION. E2-T11 renders the passages.
- **Top-up.** A fallback to luna after a failed terra call first calls `top_up(tenant_id, turn_id, amount_usd)` on the budget interface that E2-T11 created (`backend/src/llm_gateway/budget.py`; it always allows until E2-T13). `amount_usd` is the worst-case cost of that call (input tokens at the cache-write price plus `max_completion_tokens` at the output price). Refused: skip the call and do step 2 (`retrieval_only`). The same-model retry uses the same rule (E2-T11). Do not change the budget implementation.
- A non-429 4xx does not degrade: `error` as today. After the first token: no retry, no degrade, `error UPSTREAM_INTERRUPTED`.

**Concurrency slot.** `asyncio.Semaphore(LLM_MAX_INFLIGHT=100)`, per process, a memory guard only, held for the whole stream including a degrade attempt, released on success, error and client disconnect. Wait at most `LLM_QUEUE_WAIT_MS=2000`, then raise `Busy` with `code="BUSY"`. The slot is taken after streaming has started, so the chat route sends `error BUSY` (arch's HTTP 429 applies only before streaming): E2-T11 builds it (`backend/src/chat_pipeline/pipeline.py`, `backend/src/api/chat.py`); add the mapping there if it is missing.

**Shed ladder (new `backend/src/llm_gateway/shed.py`; arch 12.15).** One level per model (terra, luna), state in the gateway instance, clock injected. Read OpenAI's headers in `transport.py` for every response, rerank and aux included: `x-ratelimit-remaining-tokens`, `x-ratelimit-limit-tokens`, `x-ratelimit-reset-tokens` (formats like `120ms`, `1s`, `6m0s`; names are ASSUMPTION). Use the values that E2-T6 puts in usage, and read any missing one from the response headers.
- A level starts when remaining / limit is under 20%, or on a 429. A 429 on terra starts it when its code is `slow_down` (the field name is ASSUMPTION); any real 429 from luna starts the luna level as "refused".

| Short model | Action |
|---|---|
| luna, low tokens or `slow_down` | stop the optional luna calls (history summaries, online judge): `gateway.optional_aux_allowed()` returns false. The rerank and the degrade call go on |
| terra | do not call terra: emit `degraded(reason="answer_model_unavailable")` (ASSUMPTION: reuse this reason) and answer with luna |
| terra short and luna refused (real 429) | passages only (step 2 above), no model call |

- A real 429 on the rerank gives no score, so E2-T11 already shows passages only. Do not add a second path.
- Recovery: a level ends at the time in `x-ratelimit-reset-tokens` or `retry-after`. With neither, after 10 s one call tests the model; other calls keep the level until it returns.
- Headers from Kong: first read the `x-ratelimit-*` row in `docs/spikes/S-K1.md` (E2-T1). If FAIL, only 429 and `retry-after` drive the ladder; say so in the PR.
- Do not read Kong's own `rate-limiting` headers (`x-ratelimit-remaining-minute`): they are a different limit.

**Config (`backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`):** `LLM_MAX_INFLIGHT=100`, `LLM_QUEUE_WAIT_MS=2000`, `BREAKER_FAILS=5`, `BREAKER_WINDOW_S=30`, all with defaults and `> 0` checks.

The criteria that use `/v1/chat` build on E2-T11.

Tests use `httpx.MockTransport` and a fake clock (the replay recorder drops headers whose name contains `token`). No live call.

Out of scope: the tenant budget implementation (E2-T13), request limits per user and tenant (E2-T14), a shared token bucket in Valkey.
Live run: E9-T1 (local, real OpenAI).

## Tests
- Unit: `backend/tests/llm_gateway/test_breaker.py`, `test_degrade.py`, `test_concurrency.py`, `test_shed.py`, `backend/tests/chat_pipeline/test_busy.py`
- Integration: `backend/tests/integration/test_degrade_stub_kong.py` (stub Kong; add its count to `ADDED_INTEGRATION` of the service gate)

## Acceptance criteria
- [ ] After 5 failures within 30 s the next call for that model makes no request; after 30 s one probe goes through and success closes the breaker; 5 failures spread over more than 30 s do not open it; ten 429 answers do not open it (`backend/tests/llm_gateway/test_breaker.py::test_opens_after_5_in_30s`, `::test_half_open_probe`, `::test_window`, `::test_429_does_not_open`).
- [ ] Terra 500, 500 then luna 200 gives `degraded`, `delta`+, `citation`+, `usage`, `done`, and the last request went to `/llm/degrade` with `gpt-6-luna`; with terra's breaker open only luna is called (`test_degrade.py::test_terra_to_luna`, `::test_open_breaker_skips_terra`).
- [ ] Both models failing gives `degraded` (`answer_model_unavailable`), `degraded` (`retrieval_only`), `done` and no `delta` (`test_degrade.py::test_retrieval_only`); a drop after the first delta gives `error UPSTREAM_INTERRUPTED` and no luna call (`::test_no_degrade_mid_stream`).
- [ ] With the default of 100 streams held, a 101st raises `Busy` after 2 s and succeeds if one finishes first; a cancelled stream frees its slot (`test_concurrency.py::test_queue_full_busy`, `::test_slot_freed`, `::test_cancel_releases`).
- [ ] The chat route turns `Busy` into an SSE `error` with code `BUSY`, `retryable: true` (`backend/tests/chat_pipeline/test_busy.py::test_error_busy`).
- [ ] Terra under 20% remaining tokens (or a 429 `slow_down`) sends the next request only to `/llm/degrade`; luna under 20% makes `optional_aux_allowed()` false while the degrade call still works; terra short plus a luna 429 gives passages only with no model request (`backend/tests/llm_gateway/test_shed.py::test_terra_short_uses_luna`, `::test_luna_short_stops_optional`, `::test_both_refuse`).
- [ ] A level ends when the clock passes `x-ratelimit-reset-tokens` or `retry-after`; with neither header one test call goes out after 10 s and not before (`test_shed.py::test_recovery_from_header`, `::test_recovery_after_10s`).
- [ ] With a budget fake whose `top_up` returns False, terra 500, 500 gives `degraded` (`retrieval_only`), `done` and no `/llm/degrade` request (`test_degrade.py::test_fallback_needs_top_up`).
- [ ] A transport error on terra and again on its retry gives `degraded (answer_model_unavailable)` and a `/llm/degrade` call (`backend/tests/llm_gateway/test_degrade.py::test_transport_error_degrades`).
- [ ] With the real `KongTransport` over HTTP to a local stub of Kong, where `/llm/answer` returns 500 twice and `/llm/degrade` streams an answer, the turn gives `degraded`, `delta`, `done`; a stub `x-ratelimit-remaining-tokens` under 20% of the limit on a terra reply sends the next request to `/llm/degrade` (`backend/tests/integration/test_degrade_stub_kong.py::test_degrade_and_shed_headers`).
