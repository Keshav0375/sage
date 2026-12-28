---
key: "E3-T7"
title: "SSE client with sentence-gated rendering"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T2", "E3-T6", "E2-T11"]
arch_refs: ["deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "deep-dive/17-frontend.md#174-api-contract", "deep-dive/17-frontend.md#176-sse-client-and-stream-state", "deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache"]
issue: {"repo":"Keshav0375/FinAdvisor","number":434,"id":7043513539,"node_id":"I_kwDOSfd6OM8AAAABo9N8ww","url":"https://github.com/Keshav0375/FinAdvisor/issues/434"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A typed `streamChat()` client posts to `/v1/chat`, parses all eight SSE event types, resumes with `Last-Event-ID` and gives a turn state that holds only released sentences.

## Description
Why: "A browser `EventSource` cannot `POST` or send `Authorization`, so the client reads the stream with `fetch` and `eventsource-parser`" (17.6). Events: `meta`, `status`, `delta`, `citation`, `refusal`, `degraded`, `error`, `done`, plus `: ping` comments (12.8, 06 6.2).

Build in `frontend/src/features/chat/`:
1. `events.ts`: event types taken from `ChatEventMap` in `schema.d.ts` (E3-T2). No hand-written copy. `citation` is `{sentence, chunk_id, doc_version, title, section_path, quote, cited_text, start, end, licence_class}` (E2-T11).
2. `sse.ts`: `streamChat({message, conversation_id?, as_of?})` uses `apiFetch` with POST and a new UUID in `Idempotency-Key` for each submit. It parses the body with `eventsource-parser` and yields typed events. Unknown events and unknown fields are ignored.
3. `chatReducer.ts`: a pure function `(state, event) -> state`. States: `submitting`, `streaming`, `resuming`, `done`, `refused`, `failed`, `stopped`. Per turn: `status`, `turn_id`, `message_id`, `conversation_id`, `as_of`, `retrieval_degraded`, `steps[]` (one entry per `stage`: `state`, `duration_ms`, `facts`; a later `status` of the stage updates it), `sentences[]` (each with its citations), `refusal`, `degraded`, `error`, `done` (`finish_reason`). Keep `message_id`: E3-T10 feedback needs it. No zustand and no other global store.
4. `useChatStream.ts`: owns the connection, `AbortController`, `send`, `retry`, `stop`.

Rules (17.6):
- **Sentence gate.** The api sends a `delta` only after the verifiers pass. The client appends it as final text and never edits it. A `citation` belongs to the `delta` with the same `sentence`.
- `conversation_id` from `meta` goes with every later turn.
- `: ping` is ignored but counts as a sign of life. No byte for 45 s means the connection is lost (ASSUMPTION).
- **Lost after `meta`** (before or after the first `delta`): `GET /v1/chat/{turn_id}/events` with `Last-Event-ID`, at most 3 tries after 1, 2 and 4 s (ASSUMPTION), with `retry: false` on `apiFetch`. Never a second POST. Ignore an event whose `id` is not greater than the last one. All tries fail: client code `CONNECTION_LOST`, retryable. Its retry resumes again with the same `turn_id` (ASSUMPTION).
- **POST fails with no answer**, or the stream ends before `meta`: one more POST with the same `Idempotency-Key`.
- **`error` event with `retryable: true`** (for example `UPSTREAM_INTERRUPTED`): no automatic retry. `retry` POSTs with a new `Idempotency-Key` and replaces the failed text.
- **HTTP error answer** (POST or resume): no automatic retry; the `ApiError` fields `code`, `retryable`, `requestId?`, `retryAfterS?` go to the state. The user's retry after an HTTP error answer POSTs with a new `Idempotency-Key`. `INPUT_TOO_LONG`, `NOT_FOUND`, `UNREADABLE` are not retryable. The one exception is the 401 rule of E3-T5, with the same key.
- A `data:` that is not valid JSON ends the turn with `UNREADABLE` (ASSUMPTION).
- **Stop or leave the page:** the client stops reading; the api finishes the turn. State `stopped`.
- After `done`, `refusal` or a failure, refresh the query keys of the conversation list and its messages (E3-T6). The live answer stays on the screen.

Out of scope: markdown and citation rendering (E3-T8), degraded, refusal and error visuals (E3-T9), the SSE producer (E2-T11), live run: E9-T2.

## Tests
- Unit: `frontend/src/features/chat/sse.test.ts`, `frontend/src/features/chat/chatReducer.test.ts`
- Integration: `frontend/src/features/chat/chatStream.int.test.tsx` (a test component with the hook, the real client and the mock api)

## Acceptance criteria
- [ ] Given a recorded stream `meta, status, delta, citation, delta, done`, then the state holds two sentences in order, the citation on the first, and `done` set (`frontend/src/features/chat/sse.test.ts::test_event_order`).
- [ ] Given `: ping` comments and a chunk boundary inside an event, then no event is lost or doubled (`sse.test.ts::test_ping_and_split_chunks`).
- [ ] Given the connection drops after `id: 5`, then the client calls `GET /v1/chat/<turn_id>/events` with `Last-Event-ID: 5`, sends no POST and does not repeat sentences 1-5 (`sse.test.ts::test_resume_last_event_id`).
- [ ] Given no byte for 45 s, then it resumes; a ping at 44 s keeps the stream (`sse.test.ts::test_idle_timeout`, fake timers).
- [ ] Given 3 failed resumes (after 1, 2, 4 s), then `CONNECTION_LOST`, no POST, and retry sends a GET (`sse.test.ts::test_connection_lost`).
- [ ] Given a POST that fails before any event, or a stream that ends before `meta`, then exactly one more POST with the same `Idempotency-Key` (`sse.test.ts::test_repost_same_key_only_without_events`).
- [ ] Given `error UPSTREAM_INTERRUPTED retryable=true`, then no automatic POST; retry POSTs with a different `Idempotency-Key` (`sse.test.ts::test_retryable_error_new_key`).
- [ ] Given a 429 `RATE_LIMITED` with `Retry-After: 12`, then the state holds the code and `retryAfterS: 12` and no automatic POST is made; `retry` then POSTs with a different `Idempotency-Key` (`sse.test.ts::test_429_retry_after`).
- [ ] Given a 413 `{"error": {"code": "INPUT_TOO_LONG", ...}}` with no `request_id`, then the state holds `INPUT_TOO_LONG`, `retryable: false`, and no second POST (`sse.test.ts::test_edge_413`).
- [ ] Given a 404 `NOT_FOUND` with no `request_id`, then `NOT_FOUND`, `retryable: false` (`sse.test.ts::test_edge_404`).
- [ ] Given a non-2xx answer with an HTML body, and one with an empty body, then `UNREADABLE` and nothing throws (`sse.test.ts::test_unreadable_body`).
- [ ] Given an `error {retryable}` event, then the stream ends and the code is in the state (`sse.test.ts::test_error_event`).
- [ ] Given a `meta` with `conversation_id`, when the next message is sent, then the POST body holds it; the first POST has none (`sse.test.ts::test_conversation_id_kept`).
- [ ] Given `start` and then `done` for two stages, then `steps` holds two entries in order with time and facts; a resume does not double them; an unknown stage is ignored (`chatReducer.test.ts::test_steps`).
- [ ] Given `meta` with `message_id`, then the turn state keeps it; given an unknown event and an unknown field, then the state does not change and nothing throws (`chatReducer.test.ts::test_message_id_and_unknown`).
- [ ] Given a `delta` already in the state, when later events arrive, then its text does not change; `refusal` gives `refused`, `degraded` and `done` are stored (`chatReducer.test.ts::test_gate_and_states`).
- [ ] Given `stop` or unmount, then the fetch is aborted, the state is `stopped` and no resume starts (`chatStream.int.test.tsx::test_stop_aborts`).
- [ ] Given the mock api, then sentences appear one by one and the query keys of the conversation are refreshed after `done` (`chatStream.int.test.tsx::test_stream_and_refresh`).
- [ ] Given a mock drop in the middle, then the hook resumes and the final text has each sentence once (`chatStream.int.test.tsx::test_drop_and_resume`).
- [ ] `npm run typecheck`, `npm run lint` and `npm run test` exit 0; the coverage limit holds.
