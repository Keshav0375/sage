---
key: "E3-T3"
title: "fetch-based SSE client with sentence-gated rendering"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T9", "E3-T1"]
arch_refs: ["deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain"]
issue: {"repo":"Keshav0375/FinAdvisor","number":434,"id":7043513539,"node_id":"I_kwDOSfd6OM8AAAABo9N8ww","url":"https://github.com/Keshav0375/FinAdvisor/issues/434"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A typed `streamChat()` client posts to `/v1/chat`, parses all eight SSE event types, resumes with `Last-Event-ID` and exposes a store that renders only released sentences.

## Description
Why: "fetch-based SSE client with `Last-Event-ID` resume and `Idempotency-Key`; sentence-gated rendering of `delta` and `citation` events" (4.4). Events: `meta`, `status`, `delta`, `citation`, `refusal`, `degraded`, `error`, `done`, plus `: ping` comments (12.8). The server releases `delta` sentence by sentence only after the verifiers pass, so the client appends each `delta` as final text and never edits it. A browser `EventSource` cannot POST or send `Authorization`, hence fetch.

Build in `frontend/src/chat/sse.ts` and `chatStore.ts` (zustand, added by E3-T1):
1. `streamChat({message, conversation_id?, as_of?})` uses `apiFetch` (E3-T2) with POST, header `Idempotency-Key` (a fresh UUID per user submit), parses the body stream with `eventsource-parser`, ignores `: ping`, and yields typed events. Keep `conversation_id` from `meta` in the store and send it with every later turn of the chat. Payload types live in `frontend/src/chat/events.ts`; `citation` fields follow the contract frozen in E2-T9 (6.2: chunk id and range; the type file is the only place to change).
2. Resume and retry. Why: "Resume by `Last-Event-ID`" (12.8) and "After a retryable error the client retries with a new `Idempotency-Key`" (06 6.2). The entry id is the turn's `seq`; remember the last one.
   - The connection drops and `meta` has arrived (before or after the first `delta`): reconnect to `GET /v1/chat/{turn_id}/events` with `Last-Event-ID`, `turn_id` taken from `meta`. Do not re-POST. Ignore an event whose `id` is not greater than the last one (ASSUMPTION: a replay keeps increasing ids).
   - The POST fails before any event arrives (network error): re-POST once with the same `Idempotency-Key`.
   - An `error` event with `retryable: true` (for example `UPSTREAM_INTERRUPTED`): no automatic retry. The retry action POSTs with a new `Idempotency-Key` and replaces the failed turn's text.
   - HTTP 429 (`RATE_LIMITED` or `BUSY`): no automatic retry. Keep the error code and `retry_after_s` from the `Retry-After` header; the user's retry uses a new `Idempotency-Key`.
3. HTTP error responses. Why: api errors are JSON `{"error": {"code", "message", "request_id", "retryable"}}`; "The WAF size rule answers a custom 413 and the ALB default rule answers a fixed 404" in the same shape without `request_id`, and "The SPA shows its general error for any body that it cannot read" (06 6.1). For any non-2xx answer of the POST or the resume GET, keep `code` and `retryable` in the store; `request_id` is optional. This covers 413 `INPUT_TOO_LONG` and 404 `NOT_FOUND`, both not retryable. A body that does not parse into this shape (HTML, empty, other JSON) becomes the client-only code `UNREADABLE`, not retryable (ASSUMPTION). No automatic retry.
4. Store state per turn: `status`, `sentences[]` (each with the `citation` ids that arrived for it), `refusal`, `degraded`, `error`, `done` (`finish_reason`). `AbortController` on unmount or Stop.

Out of scope: markdown and citation rendering (E3-T4), degraded and refusal visuals (E3-T5), the SSE producer (E2-T9).

## Acceptance criteria
- [ ] Given a recorded stream with `meta, status, delta, citation, delta, done`, when parsed, then the store holds two sentences in order with the citation attached to the first and `done` set (`frontend/src/chat/sse.test.ts::test_event_order`).
- [ ] Given `: ping` comments and a chunk boundary inside an event, when parsed, then no event is lost or duplicated (`sse.test.ts::test_ping_and_split_chunks`).
- [ ] Given the connection drops after `id: 5`, when the client reconnects, then it calls `GET /v1/chat/<turn_id>/events` with `Last-Event-ID: 5`, sends no POST and does not repeat sentences 1-5 (`sse.test.ts::test_resume_last_event_id`).
- [ ] Given a POST that fails before any event, then exactly one re-POST with the same `Idempotency-Key` (`sse.test.ts::test_repost_same_key_only_without_events`).
- [ ] Given `error UPSTREAM_INTERRUPTED retryable=true`, then no automatic POST; the retry action POSTs with a different `Idempotency-Key` (`sse.test.ts::test_retryable_error_new_key`).
- [ ] Given a 429 `RATE_LIMITED` with `Retry-After: 12`, then the store holds the code and `retry_after_s: 12` and no automatic POST is made (`sse.test.ts::test_429_retry_after`).
- [ ] Given a 413 with body `{"error": {"code": "INPUT_TOO_LONG", "message": "...", "retryable": false}}` and no `request_id`, then the store holds `INPUT_TOO_LONG`, `retryable: false`, and no second POST is made (`sse.test.ts::test_edge_413`).
- [ ] Given a 404 with code `NOT_FOUND` and no `request_id`, then the store holds `NOT_FOUND`, `retryable: false` (`sse.test.ts::test_edge_404`).
- [ ] Given a non-2xx answer with an HTML body, and one with an empty body, then the store holds `UNREADABLE` and nothing throws (`sse.test.ts::test_unreadable_body`).
- [ ] Given an `error {retryable}` event, then the stream ends and the error code is in the store (`sse.test.ts::test_error_event`).
- [ ] Given a `meta` event with `conversation_id`, when the next message is sent, then the POST body holds that id; the first POST has none (`frontend/src/chat/sse.test.ts::test_conversation_id_kept`).
