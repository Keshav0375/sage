---
key: "E2-T4"
title: "Build the answer workflow and SSE mapper with the eight events"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T2", "E2-T12"]
arch_refs: ["deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#63-model-facing-contract-d1-d3-d37", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122"]
issue: {"repo":"Keshav0375/FinAdvisor","number":390,"id":7043469936,"node_id":"I_kwDOSfd6OM8AAAABo9LScA","url":"https://github.com/Keshav0375/FinAdvisor/issues/390"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
`POST /v1/chat` retrieves, answers and verifies, and streams the eight SSE events sentence by sentence; this freezes the SSE contract.

## Description
Fixed retrieve-first workflow as plain async functions, no tool loop (12.2). Paths are relative to the FinAdvisor repo.

**Files.** New: `backend/src/chat_pipeline/{__init__,pipeline,sse,sse_schema}.py`, `backend/src/api/chat.py`, `docs/contracts/sse-events.json`, `backend/tests/chat_pipeline/`, `backend/tests/integration/test_chat.py`. Change: `backend/src/config.py`, `.env.example` and `docker-compose.yml` (`x-backend-env`) for `SSE_PING_S` (default 15) and `TURN_LEASE_S`; `backend/src/main.py` (include the router; build one `httpx` client, `KongTransport`, `LLMGateway`, `EmbedClient`, `LunaRerankClient` in lifespan), `backend/src/retrieval/interfaces.py` + `retriever.py` (`RetrievalResult.embed_gen: int | None = None`, set to the generation used), `backend/tests/test_service_gate.py` `ADDED_INTEGRATION`. Pin `fastapi==0.168.1` (plan.md P4) in the lockfiles and use `fastapi.sse` if that release has it, else `sse-starlette` 3.6; ping is `: ping`; state the choice in the PR (for 11-tech-stack).

**Interface** (12.1): `answer(principal, question, idempotency_key) -> AsyncIterator[SseEvent]`, one function per stage with its own timeout; retriever, reranker, gate, gateway, cache and the guard/verify hooks are injected. Lifespan builds one `KongTransport(settings, http, Ledger(app.state.db))`. Per turn build `GatewayRequest(role="answer", model=ANSWER_MODEL, system=<static_policy_v1>, request_id, tenant_id, jurisdiction, passages, messages, question, as_of, prompt_version)`, each passage a `GatewayPassage(label, chunk_id, doc_version, title, section_path, text)`.

**API** (06 6.1): `POST /v1/chat`, header `Idempotency-Key` (required), body `{conversation_id?, message, as_of?}`; principal from `get_principal`. `GET /v1/chat/{turn_id}/events` (owner only) replays `turn_events` with `seq > Last-Event-ID`, then tails until `done`; if the producer is silent for `TURN_LEASE_S`, append `error UPSTREAM_INTERRUPTED` (retryable). `TURN_LEASE_S` is TBD in arch: the builder of this ticket picks the default, marks it ASSUMPTION in `.env.example` and states it in the PR. Headers: `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
- `turn_id` = uuid5 of tenant, user and key (ASSUMPTION). Insert `turn_events` seq 0 `ON CONFLICT DO NOTHING` with the body hash; same key and body replays that turn (gateway not called again); other body: 409 `IDEMPOTENCY_KEY_REUSED`.
- The turn runs in its own task, so a disconnect does not stop it. Each event is stored in `turn_events` (short transaction, `expires_at` = now + `ANSWER_CACHE_TTL_S`, ASSUMPTION), then sent. Use sessions from `app.state.db` with `scope_session`; hold no transaction open while a provider streams.

**Conversations** (ASSUMPTION; arch says only `conversation_id?`)
- No `conversation_id`: create a `conversations` row for the principal, id = uuid5 of `turn_id`, so a replay makes no second row.
- An id that is unknown or not the principal's (RLS hides it): 404 `NOT_FOUND` in the 06 6.1 envelope, before streaming.
- `meta` carries `conversation_id`; E3-T2 keeps it and sends it on the next turn.

**Stages**
1. Guard: message over 16 KB is 413 `INPUT_TOO_LONG`; redact with `app.state.redactor` (a redactor error gives `GUARD_ERROR`, fail closed). `guard_in` hook (E6, pass-through now). If `tenants.llm_egress_ack` is false: `refusal POLICY`, no provider call (ASSUMPTION). `as_of` = body value, else DB `current_date`.
2. Cache, only for a turn with no conversation history: read `active_embed_gen`, `acl_version`, both corpus epochs, `prompt_version` and `ANSWER_MODEL` once, before retrieval; use that key for `get` and `put`. On a hit: `refetch_cited_chunks`, verify again, stream the stored sentences.
3. `Retriever.retrieve`, `rerank_passages`, `gate`. No passages or `LOW_CONFIDENCE`: `refusal NO_FIRM_DOCUMENTATION`, gateway not called.
4. Label the passages `S1`..`S6` in rerank order, each mapped to `chunk_id@doc_version`; send them with the last 4 turns of the conversation in the `GatewayRequest` (summary of older turns: not built).
5. Sentence release: the gateway yields `delta(text, sentence, citation_count)` (E2-T2), then `citation_count` `citation` events with the same `sentence`. Release the sentence as soon as they are all in and it passes `verify_sentence`.
6. `verify_sentence` hook (E6-T1). Default now: drop a sentence with no citation or an unknown label; log that full verification is off. Dropped sentences (counted as `verifier_fail`; also one cut at the token limit) are never sent; more than 50% dropped: `refusal UNVERIFIED`; any drop: `done` has `verification: partial`.
7. After `done`: persist the message (`complete`, `refused`, `interrupted` or `failed`), one outbox row `turn.completed` v1 with ids and hashes only (ASSUMPTION), then `answer_cache.put`.

**Events** (the 8 of 12.8; schemas in `sse_schema.py`, exported to `docs/contracts/sse-events.json` for E3; `id:` is the stored seq)
- `meta {turn_id, conversation_id, as_of, retrieval_degraded}`, `status {stage: retrieving|reranking|answering}`, `delta {sentence, text}`, `citation {sentence, chunk_id, doc_version, title, section_path, quote, cited_text, start, end, licence_class}` (`quote` is the model's; `start`/`end`: offsets in the passage text sent of the span that matches the quote after normalization, else null; ASSUMPTION). The api fills the other fields, never the model: `section_path` and `cited_text` (the passage text between `start` and `end`, null when they are null) from the passage; `title` and `licence_class` from the `documents` row (`title`, `licence_class`, both NOT NULL; one SQL join on the chunk; the retrieval `Passage` has no title, and this `title` also fills `GatewayPassage`). E3-T3 and E3-T4 use these names, `refusal {reason: NO_FIRM_DOCUMENTATION|INSUFFICIENT_CONTEXT|UNVERIFIED|POLICY}`, `degraded {reason: answer_model_unavailable|retrieval_only}` (passed from the gateway), `error {code, retryable}`, `done {finish_reason, verification?}`.
- `finish_reason` (ASSUMPTION; same values as E2-T2 `stop_reason`): `stop` (normal end), `refusal` (any refusal, including the api's own), `length` (token limit), `retrieval_only`.
- `meta` is sent after rerank so its flag is true to the facts; `status` events may come before it (ASSUMPTION). `retrieval_degraded` = retrieval degraded OR rerank degraded.
- `: ping` every `SSE_PING_S=15` s of silence.

**Retrieval-only** (breaker, E2-T5, or $25 stop, E2-T6): the gateway sends `degraded retrieval_only`, `done(stop_reason=retrieval_only)` and no text. ASSUMPTION (arch names the mode, not its events): after `degraded`, for each passage of stage 4 in order, send `delta {sentence: i, text: <passage text>}` and one `citation` with `sentence: i`, `quote` = the passage text, `start: 0`, `end` = its length; then `done {finish_reason: retrieval_only}`. This is stored source text, not model text, so `verify_sentence` does not run. Store the message as `complete` with `model` null; keep it out of history and the cache. At the $25 stop embed and rerank are blocked too: full-text retrieval, RRF order, gate reason `DEGRADED`, `retrieval_degraded=true`; if full-text finds nothing, `refusal NO_FIRM_DOCUMENTATION`.

**Cache format** (existing columns, no migration): `answer` = a JSON array of the released sentence strings (index = `sentence`); `citations` = the list of `citation` payloads, each with its `sentence` and `chunk_id` (`answer_cache.put` needs `chunk_id`). A hit sends, per sentence, `delta` then its `citation` events, then `done {finish_reason: stop}`.

**Cache rules:** never `put` a degraded, retrieval-only, refused, interrupted, partial or history turn, nor one where `RetrievalResult.embed_gen` differs from the key's generation. A gate refusal is stored as `refused`, never `complete`. `source_document_ids` = documents of the cited chunks (SQL on `chunks.document_id`).

**Failures:** database down or both retrieval legs timed out before the stream starts: 503 `UNAVAILABLE`; after it starts: `error UNAVAILABLE`. A gateway `error` passes its code through (`UNAVAILABLE`, `UPSTREAM_INTERRUPTED`, `MALFORMED_OUTPUT`); message `interrupted` if text was released, else `failed`; no cache write, no retry here (E2-T2 retries before the first token only). `Busy` (E2-T5): the slot is taken after the first `status` event, so the turn ends with `error BUSY` (`retryable: true`); arch's HTTP 429 `BUSY` applies only before streaming. Errors use the 06 6.1 envelope with fixed messages.

**Open rows of 10.3, owned here**
- `doc_version` later than `as_of` (ASSUMPTION): the chunk text is valid on `as_of`, but `doc_version` is its latest version. For `citation`, send the document version whose `valid_range` holds `as_of` (current `system_range`, one SQL join); if none, send the passage's. The verifier input keeps the passage's (E6-T1 re-reads it).
- Exception text (ASSUMPTION): the chat route and task catch every exception and log only class name, `request_id` and `turn_id`; no `str(exc)`, no traceback, nothing reaches the handlers in `main.py` (E8-T8 owns those).

Out of scope: verifier and guard logic (E6), breaker and degrade (E2-T5), budget (E2-T6), history summary, other `/v1` routes, CloudFront (E7).

## Acceptance criteria
Tests use a fake retriever and reranker and the E2-T3 `openai_*.json` cassettes.
- [ ] A cited answer emits `status`*, `meta`, `status`, (`delta`, `citation`+)+, `done`; no `citation` precedes its `delta` (`backend/tests/chat_pipeline/test_sse_order.py`); 31 s of silence on a fake clock gives two `: ping`.
- [ ] `sufficient=false` gives `refusal INSUFFICIENT_CONTEXT`; no passages and a failed gate give `NO_FIRM_DOCUMENTATION` with the gateway never called; `llm_egress_ack=false` gives `POLICY` with no provider call (`test_refusals.py`).
- [ ] 3 of 4 sentences failing gives `refusal UNVERIFIED`; 1 of 4 gives `verification: partial` and its text is in no `delta` (`test_verify_gate.py`).
- [ ] A mid-stream failure gives `error UPSTREAM_INTERRUPTED`, a message with `status=interrupted`, no cache row; a repeated key replays with one gateway call; a changed body gets 409; `Last-Event-ID: 3` returns only seq > 3 (`backend/tests/integration/test_chat.py`).
- [ ] Degraded retrieval, degraded rerank, refusal, partial and history turns write no cache row, and the key inputs are read once before retrieval (`test_cache_rules.py`, `test_chat.py`).
- [ ] A fake gateway emitting `degraded retrieval_only`, `done`, also with an embedder raising `EmbedUnavailable` and a degraded reranker, gives `degraded`, one `delta` + `citation` per passage with `quote` equal to its text, `done {finish_reason: retrieval_only}`, no other answer event and no cache row (`backend/tests/chat_pipeline/test_retrieval_only.py`).
- [ ] An epoch or generation changed mid-turn is not re-read; a retriever `embed_gen` other than the key's stores nothing; a gate refusal is stored `refused`; a cached answer's `source_document_ids` are the cited chunks' documents (`backend/tests/integration/test_chat.py::test_cache_key_and_sources`).
- [ ] With the database failing before the stream, the response is 503 `UNAVAILABLE` (`test_chat.py::test_db_down`).
- [ ] An `as_of` before the latest version gets a `citation.doc_version` valid on `as_of` (`test_chat.py::test_citation_version_on_as_of`).
- [ ] A forced exception holding the question text leaves no question text in the logs or the response (`test_chat.py::test_no_exception_text`); `docs/contracts/sse-events.json` equals the generated schema (`test_sse_schema.py::test_export_is_current`).
- [ ] Given a model quote that differs from the passage only by normalization (spacing, curly quotes), then `citation.cited_text` is the stored passage text between `start` and `end`, and `title`, `section_path` and `licence_class` equal the stored values (`backend/tests/integration/test_chat.py::test_citation_fields_from_store`).
- [ ] A request without `conversation_id` creates one conversation owned by the principal, `meta.conversation_id` is its id, and a replay of the same key creates no other (`backend/tests/integration/test_chat.py::test_new_conversation`).
- [ ] An unknown id and another user's `conversation_id` both get 404 with no model call and no new row (`test_chat.py::test_foreign_conversation_404`).
- [ ] A second turn sending `meta.conversation_id` stores its message in the same conversation and `meta` returns the same id (`test_chat.py::test_meta_conversation_id`).
- [ ] A cache hit replays the same sentences and `citation` payloads in order as the stored turn, with no gateway call (`backend/tests/integration/test_chat.py::test_cache_hit_replay`).
