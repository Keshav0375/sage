---
key: "E21-T2"
title: "fetch-based SSE client with sentence-gated rendering"
epic: "E21"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E15-T4"]
arch_refs: ["deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-behind-kong-same-origin-as-the-spa-through-cloudfront", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":434,"id":7043513539,"node_id":"I_kwDOSfd6OM8AAAABo9N8ww","url":"https://github.com/Keshav0375/FinAdvisor/issues/434"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
A typed `streamChat()` client posts to `/v1/chat`, parses all eight SSE event types, resumes with `Last-Event-ID` and exposes a store that renders only released sentences.

## Description
Why: "fetch-based SSE client with `Last-Event-ID` resume and `Idempotency-Key`; sentence-gated rendering of `delta` and `citation` events" (4.4). Events: `meta`, `status`, `delta`, `citation`, `refusal`, `degraded`, `error`, `done`, plus `: ping` comments (12.8). The server releases `delta` sentence by sentence only after the verifiers pass, so the client appends each `delta` as final text and never edits it. A browser `EventSource` cannot POST or send `Authorization`, hence fetch.

Build in `frontend/src/chat/sse.ts` and `chatStore.ts` (zustand, already in the scaffold):
1. `streamChat({message, conversation_id?, as_of?})` uses `apiFetch` (E21-T1) with POST, header `Idempotency-Key` (a fresh UUID per user submit), parses the body stream with `eventsource-parser`, ignores `: ping`, and yields typed events. Payload types live in `frontend/src/chat/events.ts`; `citation` fields follow the contract frozen in E15-T4 (ASSUMPTION: names per spike S-C1 are read from that contract; the type file is the only place to change).
2. Resume: remember the last `id`; on a network drop after at least one event, reconnect to `GET /v1/chat/{turn_id}/events` with `Last-Event-ID`, `turn_id` taken from `meta`. Retry only before the first token (12.8, D5): a failure before any `delta` re-POSTs once with the same `Idempotency-Key`; after the first token never re-POST, offer retry with a new key (12.4).
3. Store state per turn: `status`, `sentences[]` (each with the `citation` ids that arrived for it), `refusal`, `degraded`, `error`, `done` (`finish_reason`). `AbortController` on unmount or Stop.

Out of scope: markdown and citation rendering (E21-T3), degraded and refusal visuals (E21-T4), the SSE producer (E15-T4).

## Acceptance criteria
- [ ] Given a recorded stream with `meta, status, delta, citation, delta, done`, when parsed, then the store holds two sentences in order with the citation attached to the first and `done` set (`frontend/src/chat/sse.test.ts::test_event_order`).
- [ ] Given `: ping` comments and a chunk boundary inside an event, when parsed, then no event is lost or duplicated (`sse.test.ts::test_ping_and_split_chunks`).
- [ ] Given the connection drops after `id: 5`, when the client reconnects, then it calls `GET /v1/chat/<turn_id>/events` with `Last-Event-ID: 5` and does not repeat sentences 1-5 (`sse.test.ts::test_resume_last_event_id`).
- [ ] Given a failure before the first `delta`, then exactly one retry with the same `Idempotency-Key`; given a failure after a `delta`, then no POST retry and the state is `error` with a retry action (`sse.test.ts::test_retry_only_before_first_token`).
- [ ] Given an `error {retryable}` event, then the stream ends and the error code is in the store (`sse.test.ts::test_error_event`).
