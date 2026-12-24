---
key: "E2-T4"
title: "Answer workflow (retrieve, answer, verify) and SSE mapper, 8 events, 15 s ping"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T2", "E1-T6"]
arch_refs: ["deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":390,"id":7043469936,"node_id":"I_kwDOSfd6OM8AAAABo9LScA","url":"https://github.com/Keshav0375/FinAdvisor/issues/390"}
branch: null
pr: null
updated: "2026-12-20"
---
## Summary
Implement `chat_pipeline.answer(...)` as plain async functions with per-stage timeouts and the SSE mapper that turns pipeline output into the eight frozen SSE event types with a 15 s ping, freezing the SSE contract.

## Description
Why: "Fixed retrieve-first workflow as plain async functions; no tool loop on the default path (D1)" (12.2). Build `backend/src/chat_pipeline/` (`pipeline.py`, `sse.py`) and create `backend/src/api/chat.py` (the v2 `chat.py`, `router.py` and `dependencies.py` were deleted by E0-T16) with `POST /v1/chat`, mounted by `main.py` beside `/healthz` and `/readyz`; the principal comes from E1-T4's dependency. Tests go in new `backend/tests/chat_pipeline/`.

Interface (12.1): `answer(principal, question, idempotency_key) -> AsyncIterator[SseEvent]`, one function per stage, each with its own timeout. The stages this ticket owns are 3, 5-9 and 10-13 of the 12.2 table, calling these collaborators through injected protocols so the lane can merge before the others land: `Retriever.retrieve(principal, query, as_of) -> RetrievalResult(passages, degraded)` (E1-T6; parent text is already in the passages, so there is no later parent expansion; this ticket calls `rerank_passages` and `gate` itself), `llm_gateway` (T2), `guard_in` / `guard_out.verify_sentence` (E6; a no-op pass-through stub is the default until E6 lands, flagged in logs), `answer_cache` (E1-T9; no-op until present). Insert `turn_events` seq 0 with `ON CONFLICT DO NOTHING` on `Idempotency-Key`; a duplicate replays the stored result; DB down gives 503 `UNAVAILABLE`.

Behaviour:
- Sentence gating (stage 11): buffer the first sentence until it has a citation and passes `verify_sentence`; later sentences gate the same way. A failed sentence is dropped and counted `verifier_fail`; more than 50% dropped gives `refusal UNVERIFIED`; a sentence cut by `max_tokens` is dropped; final `done` carries `verification: partial` when anything was dropped.
- Gate fail or no passages: `refusal NO_FIRM_DOCUMENTATION`, $0 LLM, gateway not called.
- Persist (stage 13) after `done`: message, `turn_events`, outbox rows; mid-stream failure persists the partial with `status=interrupted` and skips the cache write.

SSE contract (12.8): events `meta`, `status`, `delta`, `citation` (emitted from the gateway `citation` event only after its sentence verifies), `refusal`, `degraded`, `error`, `done`; `: ping` comment every `SSE_PING_S=15` s while waiting (rerank, queue); response headers disable buffering (`Cache-Control: no-cache`, `X-Accel-Buffering: no`). Retry only before the first token. Pin FastAPI 0.168.1 and use `fastapi.sse` if the pinned release has it; else `sse-starlette` 3.6 (plan.md P4). State which one in the PR and update 11-tech-stack 11.1. The event JSON schemas live in `backend/src/chat_pipeline/sse_schema.py` and are exported to `docs/contracts/sse-events.json` for E3.

Out of scope: verifier logic (E6), retrieval SQL and rerank (E1), answer cache logic (E1-T9), tier degrade and breaker (T5), CloudFront behaviour (S-A1, E7).

From E1: Rules for this ticket: (a) use the answer cache only for a turn without conversation history, because the cache key has no history; (b) redact the question with Presidio and check the tenant's `llm_egress_ack` before `Retriever.retrieve` (it sends the question to Voyage), before the rerank call (also Voyage) and before the LLM call; (c) map the gate reason `LOW_CONFIDENCE` to `refusal NO_FIRM_DOCUMENTATION`; (d) when both retrieval legs time out, the retriever raises the database driver error: return 503 `UNAVAILABLE`, limit the question length, and never log the driver exception text (it can hold the question); (e) open question: a passage's `doc_version` is the chunk's latest version and can be later than `as_of`, so do not treat it as the version in force on `as_of` (E6-T1 re-reads by `doc_version`). (f) Read every cache key input once, before retrieval, and use that same key for `get` and `put`. (g) A turn is degraded when `RetrievalResult.degraded` OR `RerankResult.degraded`; never store a degraded turn (`put` cannot know it). (h) Store a gate refusal as `refused` or do not pass it to `put`; never store it as `complete`. (i) Open need: the retriever result has neither the generation it used nor the source document ids. `Retriever.retrieve` (`src/retrieval/retriever.py`) reads `tenants.active_embed_gen` and drops it. The document id is `chunks.document_id`, and `Passage` (`src/retrieval/interfaces.py`) has no field for it. This ticket must get both: the generation to check it against the key, the document ids for `put(source_document_ids)`, which erasure uses.

## Acceptance criteria
- [ ] Given the T3 cited-answer cassette and a fake retriever, when `answer()` runs, then the emitted event types are exactly `meta`, `status`*, `delta`+, `citation`+, `done` in that order, and `citation` never precedes the delta of its sentence (`backend/tests/chat_pipeline/test_sse_order.py::test_event_order_cited_answer`).
- [ ] Given a clock advanced 31 s with no gateway output, when the stream is read, then it contains two `: ping` comments (`test_sse_order.py::test_ping_every_15s`).
- [ ] Given the sentinel cassette, then the stream is `meta`, `refusal INSUFFICIENT_CONTEXT`, `done` with $0 further LLM; given a retriever returning no passages, `refusal NO_FIRM_DOCUMENTATION` and the gateway is never called (`test_refusals.py::test_sentinel_path`, `::test_no_passages_skips_llm`).
- [ ] Given a verifier stub that fails 3 of 4 sentences, then `refusal UNVERIFIED`; given 1 of 4 fails, then `done` has `verification: partial` and the failed sentence text is absent from all `delta` events (`test_verify_gate.py::test_over_half_dropped`, `::test_failed_sentence_never_emitted`).
- [ ] Given the mid-stream failure cassette, then `error UPSTREAM_INTERRUPTED` is emitted, the message row has `status=interrupted` and no answer-cache write occurs (`tests/integration/test_interrupted.py::test_partial_persisted_no_cache`).
- [ ] Given two requests with the same Idempotency-Key, then the second replays the stored result and the gateway is called once (`tests/integration/test_idempotency.py::test_duplicate_replays`); `docs/contracts/sse-events.json` equals the generated schema (`test_sse_schema.py::test_export_is_current`).
- [ ] Given a corpus epoch or active generation that changes between the key read and the end of the turn, then the key inputs were read once, before retrieval, and no answer is served from the cache under the new key; if the retriever used another generation than the key names, nothing is stored (`backend/tests/integration/test_chat_cache.py::test_key_read_once_before_retrieval`).
- [ ] Given only `RetrievalResult.degraded` is true, and given only `RerankResult.degraded` is true, then no cache write occurs (`backend/tests/chat_pipeline/test_cache_rules.py::test_degraded_turn_not_cached`, parametrised).
- [ ] Given a gate refusal, then no cache entry exists and the turn is not stored as `complete` (`test_cache_rules.py::test_gate_refusal_not_cached`).
- [ ] Given a turn with conversation history, then the cache is neither read nor written (`test_cache_rules.py::test_history_turn_skips_cache`).
- [ ] Given a cached answer, then its `source_document_ids` are the documents of the cited chunks (`backend/tests/integration/test_chat_cache.py::test_source_document_ids_of_cited_chunks`).
