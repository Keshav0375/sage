---
key: "E2-T11"
title: "Build the answer workflow and SSE mapper with the eight events"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T6", "E2-T9", "E2-T10"]
arch_refs: ["deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#63-model-facing-contract-d1-d3-d37", "deep-dive/12-ai-system.md#1212-failure-modes-summary-per-stage-table-in-122", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/09-observability.md#95-spend-control", "deep-dive/12-ai-system.md#1211-confidence-gate-d7", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "deep-dive/05-data-model-and-storage.md#53-tables"]
issue: {"repo":"Keshav0375/FinAdvisor","number":390,"id":7043469936,"node_id":"I_kwDOSfd6OM8AAAABo9LScA","url":"https://github.com/Keshav0375/FinAdvisor/issues/390"}
branch: "feat/E2-T11-answer-workflow-sse-mapper"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/546"
updated: "2026-12-27"
---
## Summary
`POST /v1/chat` retrieves, answers and verifies, and streams the eight SSE events sentence by sentence; this freezes the SSE contract.

## Description
Fixed retrieve-first workflow as plain async functions, no tool loop (12.2). Paths are relative to the FinAdvisor repo.

Arch 12.2: "A turn has a hard deadline of 60 s (`TURN_DEADLINE_S`). No DB connection or transaction is held during a model stream; use short transactions only. `turn_events` holds seq 0 only; released events go to the Valkey resume stream".

**Files.** New: `backend/src/chat_pipeline/{__init__,pipeline,sse,sse_schema,turn_stream}.py`, `backend/src/llm_gateway/budget.py`, `backend/src/api/chat.py`, `docs/contracts/sse-events.json`, `backend/tests/chat_pipeline/`, `backend/tests/integration/test_chat.py`. Change: `backend/src/config.py`, `.env.example` and `docker-compose.yml` (`x-backend-env`) for `SSE_PING_S` (default 15), `TURN_DEADLINE_S` (default 60, > 0) and `SIMILARITY_FLOOR` (float, -1 to 1, unset by default; E5-T10 sets the value); `backend/src/llm_gateway/gateway.py` (top-up before a retry), `backend/src/retrieval/gate.py` (no-score branch), `backend/tests/unit/test_gate.py`; `backend/src/main.py` (include the router; build one `httpx` client, `KongTransport`, `LLMGateway`, `EmbedClient`, `LunaRerankClient` in lifespan; use `app.state.valkey` of E2-T10), `backend/src/retrieval/interfaces.py` + `retriever.py` (`RetrievalResult.embed_gen: int | None = None`, set to the generation used; `RetrievalResult.top_similarity: float | None = None`, ASSUMPTION name: 1 minus the smallest cosine distance of the dense leg, None when that leg did not run), `backend/tests/test_service_gate.py` `ADDED_INTEGRATION`. Pin `fastapi==0.168.1` (plan.md P4) in the lockfiles and use `fastapi.sse` if that release has it, else `sse-starlette` 3.6; ping is `: ping`; state the choice in the PR (for 11-tech-stack).

**Interface** (12.1): `answer(principal, question, idempotency_key) -> AsyncIterator[SseEvent]`, one function per stage with its own timeout; retriever, reranker, gate, gateway, cache and the guard/verify hooks are injected. Lifespan builds one `KongTransport(settings, http, Ledger(app.state.db))`. Per turn build `GatewayRequest(role="answer", model=ANSWER_MODEL, system=<static_policy_v1>, request_id, tenant_id, jurisdiction, passages, messages, question, as_of, prompt_version)`, each passage a `GatewayPassage(label, chunk_id, doc_version, title, section_path, text)`.

**API** (06 6.1): `POST /v1/chat`, header `Idempotency-Key` (required), body `{conversation_id?, message, as_of?}`; principal from `get_principal`. `GET /v1/chat/{turn_id}/events` (owner only) resumes after `Last-Event-ID` (rules under **Turn stream**). Headers: `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
- `turn_id` = uuid5 of tenant, user and key (ASSUMPTION). Insert `turn_events` seq 0 `ON CONFLICT DO NOTHING` with the body hash; same key and body replays that turn through the resume path from the start (gateway not called again); other body: 409 `IDEMPOTENCY_KEY_REUSED`.
- Seq 0 is the only `turn_events` row (`expires_at` = now + `ANSWER_CACHE_TTL_S`, ASSUMPTION). Its `data.status` is `running` at insert. When the api saves the message it sets, in the same transaction, `done` (message `complete` or `refused`) or `failed` (`interrupted` or `failed`; ASSUMPTION for the mapping). The worker alone sets `interrupted` (E4-T7).
- The turn runs in its own task, so a disconnect does not stop it. Events 1, 2, ... go to the client through an in-process queue (so Valkey is not on the live path) and to the Valkey stream. Use sessions from `app.state.db` with `scope_session`; hold no connection or transaction while a provider streams.
- The whole turn has a deadline of `TURN_DEADLINE_S=60`. On expiry (ASSUMPTION for the code): `error UPSTREAM_INTERRUPTED`, retryable; message `interrupted` if text was released, else `failed`; no cache write; `settle` still runs.
- On SIGTERM the lifespan shutdown waits for the running turn tasks, each up to its deadline, before it closes the DB and Valkey clients (arch 12.2 turn rules).

**Turn stream** (`turn_stream.py`; arch 04 4.13, 06 6.2)
- Key `fa:turn:{tenant_id}:{turn_id}`, `XADD` with entry id `{seq}-0`, fields `event` and `data`, TTL 10 min (`EXPIRE 600`). `seq` is the SSE `id`. An event enters the stream only after it is released.
- The producer adds a heartbeat entry `{seq}-{n}` (seq of the last event, n from 1) every 10 s until the turn ends. The reader does not send it on.
- Client timeout 50 ms; the blocking `XREAD` uses 15 s (a second client from E2-T10's `build_valkey(settings, socket_timeout_s=15)`; all other calls use `app.state.valkey`). Every Valkey error is caught and logged by class name; it never fails a turn.
- Resume: first read the seq 0 row in Postgres under RLS (no row visible: 404 `NOT_FOUND`), then `XREAD` the stream from `Last-Event-ID` until `done` or `error`. It requires consecutive `seq`.
- Gap in `seq`: stop reading, replay the saved message, or return `error UPSTREAM_INTERRUPTED`, retryable. Never send `done` after a gap.
- No entry for 30 s = the producer died: look for the saved message and replay it; only if there is none, send `error UPSTREAM_INTERRUPTED`, retryable. The client retries with a new `Idempotency-Key`.
- Valkey down or stream gone: replay the saved message, or send the same retryable error.
- Replay of a saved message (ASSUMPTION; arch names no format): `messages.content` = the released sentences joined by one space; `messages.citations` = the `citation` payloads; seq 0 `data` also holds `conversation_id` and `events`, one entry per released event: `seq`, `event`, and the payload without answer or source text (for `delta` the start and end offsets in `content`; for `citation` the index in `messages.citations`). The replay sends only entries with `seq` > `Last-Event-ID`, with the same ids, so no sentence is sent twice. A `complete` or `refused` message is replayed; an `interrupted` or `failed` one gives the retryable error.
- Saving the message fails: one retry, then a log line. The turn stays `running`; the worker marks it `interrupted` after 5 min.

**Budget** (`backend/src/llm_gateway/budget.py`, new). A `Budget` protocol and `AlwaysAllowBudget`; E2-T13 replaces the implementation and nothing else in this ticket's code changes. All methods are async.
- `reserve(tenant_id, turn_id, amount_usd: Decimal) -> Reservation | None`: `Reservation.month` is the first day of the UTC month; None = refused.
- `top_up(tenant_id, turn_id, amount_usd: Decimal) -> bool`
- `settle(tenant_id, turn_id) -> None`

Order in a turn: `reserve` comes before the first paid call, then the cache lookup (arch 12.2 stage 5). `amount_usd` (ASSUMPTION) = the worst case of the turn: `cost_usd` of `ANSWER_MODEL` with 6,100 input tokens at the cache-write price and `ANSWER_MAX_COMPLETION_TOKENS` output, plus 0.0011 for rerank (E2-T13 applies the 0.015 floor). `settle` runs in a `finally` at the end of every turn, also after an error, the deadline or a disconnect. Bind `tenant_id` and `turn_id` in structlog contextvars so the ledger rows carry them (E2-T7). Refused: the cache is still read; on a miss there is no paid call at all: full-text search (an embedder that raises `EmbedUnavailable`, so E2-T8 uses OR words), no rerank, the first `RERANK_TOP_N` in RRF order, passages only.

**Top-up before a retry.** `LLMGateway` gets the budget object. Before the E2-T6 retry it calls `top_up(tenant_id, turn_id, amount_usd)` with the worst case of that call (input tokens at the cache-write price plus `max_completion_tokens` at the output price). Refused: no retry, the call ends as after a failed retry. E2-T12 uses the same `top_up` for its fallback. The rerank call has no retry.

**Conversations** (ASSUMPTION; arch says only `conversation_id?`)
- No `conversation_id`: create a `conversations` row for the principal, id = uuid5 of `turn_id`, so a replay makes no second row.
- An id that is unknown or not the principal's (RLS hides it): 404 `NOT_FOUND` in the 06 6.1 envelope, before streaming.
- `meta` carries `conversation_id`; E3-T7 keeps it and sends it on the next turn.

**Stages**
1. Guard: message over 16 KB is 413 `INPUT_TOO_LONG`; redact with `app.state.redactor` (a redactor error gives `GUARD_ERROR`, fail closed). `guard_in` hook (E6, pass-through now). If `tenants.llm_egress_ack` is false: `refusal POLICY`, no provider call (ASSUMPTION). `as_of` = body value, else DB `current_date`.
2. `reserve` (see **Budget**). Then start the cache `get` and `Retriever.retrieve` (its first step is the query embed) together; a hit cancels the retrieval. The cache (Valkey store of E2-T10), only for a turn with no conversation history: read `active_embed_gen`, `acl_version`, both corpus epochs, `prompt_version` and `ANSWER_MODEL` once, before retrieval; use that key for `get` and `put`. On a hit: `refetch_cited_chunks`, verify again, stream the stored sentences.
3. `Retriever.retrieve`, `rerank_passages`, `gate`. No passages or `LOW_CONFIDENCE`: `refusal NO_FIRM_DOCUMENTATION`, gateway not called.
   - No rerank score (timeout, 429, error, bad scores, shed call). Arch 12.11: "`SIMILARITY_FLOOR` unset: passages only. Set (value fitted in E5-T10): below it refuse; above it answer, marked degraded." and "With no query vector there is no similarity: passages only." The floor is compared with `top_similarity`; a value equal to it answers (ASSUMPTION). "Marked degraded" = `meta.retrieval_degraded` true, which the rerank flag already sets (ASSUMPTION).
   - `gate(passages, config, similarity=..., floor=...)`: when no passage has a score it returns `answer=False, reason="retrieval_only"` (floor or similarity None), `LOW_CONFIDENCE` (below the floor) or `answer=True, reason="DEGRADED"` (else). Add `retrieval_only` to `GateDecision.reason`. `decide` and the fit script do not change; a partly scored result still refuses.
4. Label the passages `S1`..`S6` in rerank order, each mapped to `chunk_id@doc_version`; send them with the last 4 turns of the conversation in the `GatewayRequest` (summary of older turns: not built).
5. Sentence release: the gateway yields `delta(text, sentence, citation_count)` (E2-T6), then `citation_count` `citation` events with the same `sentence`. Release the sentence as soon as they are all in and it passes `verify_sentence`.
6. `verify_sentence` hook (E6-T1). Default now: drop a sentence with no citation or an unknown label; log that full verification is off. Dropped sentences (counted as `verifier_fail`; also one cut at the token limit) are never sent; more than 50% dropped: `refusal UNVERIFIED`; any drop: `done` has `verification: partial`.
7. After `done`: persist two `messages` rows with the same `turn_id`: `role` `user` (the redacted question, `status` `complete`) and `role` `assistant` (the answer, `status` `complete`, `refused`, `interrupted` or `failed`, `id` = `meta.message_id`) (ASSUMPTION for the role names), one outbox row `turn.completed` v1 with ids and hashes only (ASSUMPTION), then `answer_cache.put`.

**Events** (the 8 of 12.8; schemas in `sse_schema.py`, exported to `docs/contracts/sse-events.json` for E3; `id:` is the event `seq`)
- `meta {turn_id, message_id, conversation_id, as_of, retrieval_degraded}` (`message_id`: the id of the assistant `messages` row; the api makes it at the start of the turn, saves the message with it, and a replay sends the same id), `status {stage, state, duration_ms?, facts?}` (see **Steps**), `delta {sentence, text}`, `citation {sentence, chunk_id, doc_version, title, section_path, quote, cited_text, start, end, licence_class}` (`quote` is the model's; `start`/`end`: offsets in the passage text sent of the span that matches the quote after normalization, else null; ASSUMPTION). The api fills the other fields, never the model: `section_path` and `cited_text` (the passage text between `start` and `end`, null when they are null) from the passage; `title` and `licence_class` from the `documents` row (`title`, `licence_class`, both NOT NULL; one SQL join on the chunk; the retrieval `Passage` has no title, and this `title` also fills `GatewayPassage`). E3-T8 and E3-T9 use these names, `refusal {reason: NO_FIRM_DOCUMENTATION|INSUFFICIENT_CONTEXT|UNVERIFIED|POLICY}`, `degraded {reason: answer_model_unavailable|retrieval_only}` (passed from the gateway), `error {code, retryable}`, `done {finish_reason, verification?}`.
- **Steps** (ADR-081). Each stage sends one `status` with `state: start` and one with `done`, `skipped` or `failed` and its `duration_ms`. An event goes out when the step really starts or ends; there is no made-up delay.

  | `stage` | Work | `facts` on `done` |
  |---|---|---|
  | `checking` | stage 1 | `{}` |
  | `searching` | cache read, embed, SQL search | `{cached: bool, passages: int}` |
  | `reranking` | rerank | `{scored: int, kept: int}`; no score: `state: failed` |
  | `deciding` | gate | `{answer: bool, sources: [{title, section_path}]}`; `sources` only when `answer` is true |
  | `answering` | the model call | `{}` |
  | `verifying` | sentence checks | `{kept: int, dropped: int}`; sent after the last sentence, before `done` |

  A cache hit sends `skipped` for `reranking`, `deciding` and `answering`. Passages only: `answering` and `verifying` are `skipped`. A refusal leaves out the stages that did not run. `facts` never hold question text, answer text, a dropped sentence, a prompt, a model name or a price. Seq 0 keeps the `status` payloads without `sources`.
- `finish_reason` (ASSUMPTION; same values as E2-T6 `stop_reason`): `stop` (normal end), `refusal` (any refusal, including the api's own), `length` (token limit), `retrieval_only`.
- `meta` is sent after rerank so its flag is true to the facts; `status` events may come before it (ASSUMPTION). `retrieval_degraded` = retrieval degraded OR rerank degraded.
- `: ping` every `SSE_PING_S=15` s of silence.

**Passages only** (`retrieval_only`). Three sources: the gateway (breaker or shed ladder, E2-T12) sends `degraded retrieval_only`, `done(stop_reason=retrieval_only)` and no text; or the gate returns `retrieval_only`; or `reserve` was refused. In the last two the api sends `degraded {reason: retrieval_only}` itself and does not call the gateway. ASSUMPTION (arch names the mode, not its events): after `degraded`, for each passage of stage 4 in order, send `delta {sentence: i, text: <passage text>}` and one `citation` with `sentence: i`, `quote` = the passage text, `start: 0`, `end` = its length; then `done {finish_reason: retrieval_only}`. This is stored source text, not model text, so `verify_sentence` does not run. Store the message as `complete` with `model` null; keep it out of history and the cache.

**Cache store** (Valkey, E2-T10; this ticket calls `get(app.state.valkey, tenant_id, key)`, `put(app.state.valkey, tenant_id, key, ...)` and `refetch_cited_chunks`): `answer` = a JSON array of the released sentence strings (index = `sentence`); `citations` = the list of `citation` payloads, each with its `sentence` and `chunk_id` (`put` needs `chunk_id`). A hit sends, per sentence, `delta` then its `citation` events, then `done {finish_reason: stop}`. A Valkey error or timeout is a miss.

**Cache rules:** never `put` a degraded, retrieval-only, refused, interrupted, partial or history turn, nor one where `RetrievalResult.embed_gen` differs from the key's generation. A gate refusal is stored as `refused`, never `complete`. `source_document_ids` = documents of the cited chunks (SQL on `chunks.document_id`).

**Failures:** Valkey down: the turn goes on (miss, no resume stream). Database down or both retrieval legs timed out before the stream starts: 503 `UNAVAILABLE`; after it starts: `error UNAVAILABLE`. A gateway `error` passes its code through (`UNAVAILABLE`, `UPSTREAM_INTERRUPTED`, `MALFORMED_OUTPUT`); message `interrupted` if text was released, else `failed`; no cache write, no retry here (E2-T6 retries before the first token only). `Busy` (E2-T12): the slot is taken after the first `status` event, so the turn ends with `error BUSY` (`retryable: true`); arch's HTTP 429 `BUSY` applies only before streaming. Errors use the 06 6.1 envelope with fixed messages.

**Open rows of 10.3, owned here**
- `doc_version` later than `as_of` (ASSUMPTION): the chunk text is valid on `as_of`, but `doc_version` is its latest version. For `citation`, send the document version whose `valid_range` holds `as_of` (current `system_range`, one SQL join); if none, send the passage's. The verifier input keeps the passage's (E6-T1 re-reads it).
- Exception text (ASSUMPTION): the chat route and task catch every exception and log only class name, `request_id` and `turn_id`; no `str(exc)`, no traceback, nothing reaches the handlers in `main.py` (E7-T18 owns those).

Out of scope: verifier and guard logic (E6), breaker and degrade (E2-T12), budget tables and limits (E2-T13), request limits (E2-T14), the dead-turn job (E4-T7), the fit of `SIMILARITY_FLOOR` (E5-T10), history summary, other `/v1` routes, CloudFront (E7).
Live run: E9-T1 (local, real OpenAI).

## Tests
- Unit: `backend/tests/chat_pipeline/` (`test_sse_order.py`, `test_steps.py`, `test_refusals.py`, `test_verify_gate.py`, `test_cache_rules.py`, `test_retrieval_only.py`, `test_sse_schema.py`, `test_gate_branch.py`, `test_turn_stream.py`, `test_budget_calls.py`, `test_turn_limits.py`), `backend/tests/llm_gateway/test_retry_top_up.py`, `backend/tests/unit/test_gate.py`
- Integration: `backend/tests/integration/test_chat.py` (Postgres, Valkey)

## Acceptance criteria
Tests use a fake retriever and reranker and the E2-T7 `openai_*.json` cassettes.
- [ ] A cited answer emits `status`*, `meta`, `status`*, (`delta`, `citation`+)+, `status`, `done`; no `citation` precedes its `delta` (`backend/tests/chat_pipeline/test_sse_order.py::test_order_and_ping`); 31 s of silence on a fake clock gives two `: ping`.
- [ ] `sufficient=false` gives `refusal INSUFFICIENT_CONTEXT`; no passages and a failed gate give `NO_FIRM_DOCUMENTATION` with the gateway never called; `llm_egress_ack=false` gives `POLICY` with no provider call (`test_refusals.py::test_refusal_reasons`).
- [ ] 3 of 4 sentences failing gives `refusal UNVERIFIED`; 1 of 4 gives `verification: partial` and its text is in no `delta` (`test_verify_gate.py::test_dropped_sentences`).
- [ ] A mid-stream failure gives `error UPSTREAM_INTERRUPTED`, a message with `status=interrupted`, no cache row; a repeated key replays with one gateway call; a changed body gets 409; `Last-Event-ID: 3` returns only seq > 3; `turn_events` holds one row (seq 0) with `data.status` `done` after a full turn and `failed` after the failure (`backend/tests/integration/test_chat.py::test_failure_replay_resume`).
- [ ] Degraded retrieval, degraded rerank, refusal, partial and history turns write no cache row, and the key inputs are read once before retrieval (`test_cache_rules.py::test_no_cache_write`, `test_chat.py::test_no_cache_write`).
- [ ] A fake gateway emitting `degraded retrieval_only`, `done`, also with an embedder raising `EmbedUnavailable`, and separately a reranker with no score (the gateway is then not called), gives `degraded`, one `delta` + `citation` per passage with `quote` equal to its text, `done {finish_reason: retrieval_only}`, no other answer event and no cache row (`backend/tests/chat_pipeline/test_retrieval_only.py::test_passages_only`).
- [ ] An epoch or generation changed mid-turn is not re-read; a retriever `embed_gen` other than the key's stores nothing; a gate refusal is stored `refused`; a cached answer's `source_document_ids` are the cited chunks' documents (`backend/tests/integration/test_chat.py::test_cache_key_and_sources`).
- [ ] With the database failing before the stream, the response is 503 `UNAVAILABLE` (`test_chat.py::test_db_down`).
- [ ] An `as_of` before the latest version gets a `citation.doc_version` valid on `as_of` (`test_chat.py::test_citation_version_on_as_of`).
- [ ] `backend/tests/chat_pipeline/test_steps.py`: `::test_each_stage_starts_and_ends` (six stages in order, `duration_ms` from a fake clock), `::test_cache_hit_skips`, `::test_refusal_and_passages_only`, and `::test_facts_hold_no_text` (a question, an answer, a dropped sentence and a prompt with marker words: no marker in any `status`; no `sources` when the gate refuses) pass.
- [ ] A forced exception holding the question text leaves no question text in the logs or the response (`test_chat.py::test_no_exception_text`); `docs/contracts/sse-events.json` equals the generated schema (`test_sse_schema.py::test_export_is_current`).
- [ ] Given a model quote that differs from the passage only by normalization (spacing, curly quotes), then `citation.cited_text` is the stored passage text between `start` and `end`, and `title`, `section_path` and `licence_class` equal the stored values (`backend/tests/integration/test_chat.py::test_citation_fields_from_store`).
- [ ] A request without `conversation_id` creates one conversation owned by the principal, `meta.conversation_id` is its id, and a replay of the same key creates no other (`backend/tests/integration/test_chat.py::test_new_conversation`).
- [ ] An unknown id and another user's `conversation_id` both get 404 with no model call and no new row (`test_chat.py::test_foreign_conversation_404`).
- [ ] A second turn sending `meta.conversation_id` stores its message in the same conversation and `meta` returns the same id (`test_chat.py::test_meta_conversation_id`).
- [ ] A cache hit replays the same sentences and `citation` payloads in order as the stored turn, with no gateway call (`backend/tests/integration/test_chat.py::test_cache_hit_replay`).
- [ ] With no rerank score: floor unset, or no query vector, gives passages only and no gateway call; similarity below the floor gives `refusal NO_FIRM_DOCUMENTATION`; at or above it the model answers with `meta.retrieval_degraded` true and no cache entry (`backend/tests/chat_pipeline/test_gate_branch.py::test_similarity_floor`).
- [ ] With a fake Valkey and clock: entries are `fa:turn:{tenant_id}:{turn_id}` ids `{seq}-0` with TTL 600; heartbeats come every 10 s and are never sent to the client; a `seq` gap, or 30 s without an entry, replays the saved message with only seq > `Last-Event-ID`, or without one gives `error UPSTREAM_INTERRUPTED` retryable; no `done` follows a gap without a saved message (`backend/tests/chat_pipeline/test_turn_stream.py::test_entries_gap_and_replay`).
- [ ] With Valkey stopped, a whole `POST /v1/chat` turn completes with `done`, and resume replays the saved message (`backend/tests/integration/test_chat.py::test_valkey_stopped`); another user's resume of the turn gets 404 (`::test_foreign_resume_404`).
- [ ] A fake budget records `reserve` before the cache lookup and the first Kong request, and `settle` once after a full turn, a gateway error, a disconnect and the deadline; a refused `reserve` gives the cached answer if there is one, else passages only, with no Kong request (`backend/tests/chat_pipeline/test_budget_calls.py::test_reserve_and_settle`).
- [ ] With `top_up` returning False, a 500 from `/llm/answer` is sent once, not retried; with True it is retried after one `top_up` call (`backend/tests/llm_gateway/test_retry_top_up.py::test_retry_needs_top_up`).
- [ ] On a fake clock, a turn longer than `TURN_DEADLINE_S=60` ends with `error UPSTREAM_INTERRUPTED` and `settle` runs; while the fake gateway streams, the DB pool has 0 checked-out connections (`backend/tests/chat_pipeline/test_turn_limits.py::test_deadline_and_no_held_connection`).
- [ ] A lifespan shutdown during a running turn returns only after the turn has saved its message and called `settle`, and a turn that hangs holds it no longer than `TURN_DEADLINE_S` (`backend/tests/integration/test_chat.py::test_shutdown_waits_for_turns`).
- [ ] The seq 0 row has `expires_at` = insert time + `ANSWER_CACHE_TTL_S` (`test_chat.py::test_seq0_expires_at`).
- [ ] A finished turn writes exactly one outbox row `turn.completed` v1 with no question or answer text (`test_chat.py::test_turn_completed_outbox`).
- [ ] With a cache `get` that blocks, the embed call has already started (`backend/tests/chat_pipeline/test_cache_rules.py::test_lookup_parallel_with_embed`).
- [ ] With no scored passage, `gate` returns `retrieval_only` (floor or similarity None), `LOW_CONFIDENCE` below the floor and `DEGRADED` at or above it; a partly scored result still refuses (`backend/tests/unit/test_gate.py::test_retrieval_only_branch`).
- [ ] `meta.message_id` equals the id of the saved assistant message, and a replay of the same key sends the same value (`backend/tests/integration/test_chat.py::test_meta_message_id`).
- [ ] A finished turn stores one `user` and one `assistant` row, and the next turn's `GatewayRequest.messages` holds that question and answer (`test_chat.py::test_history_rows`).
