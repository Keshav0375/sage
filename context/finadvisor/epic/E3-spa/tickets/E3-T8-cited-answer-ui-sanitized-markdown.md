---
key: "E3-T8"
title: "Cited answer UI: sanitized markdown, citation panels"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T3", "E3-T7"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers"]
issue: {"repo":"Keshav0375/FinAdvisor","number":435,"id":7043514656,"node_id":"I_kwDOSfd6OM8AAAABo9OBIA","url":"https://github.com/Keshav0375/FinAdvisor/issues/435"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A chat screen renders streamed sentences as sanitized markdown with a numbered citation marker per sentence and a panel that shows the cited source.

## Description
Why: the SPA "renders sanitized markdown only (carried from v2)" (4.4). Model text is untrusted output (retrieved text is spotlighted but the answer can still carry markup), so the SPA must never inject raw HTML. Each sentence arrives after verification with its `citation` events (12.5), so every rendered sentence can show its source.

Build in `frontend/src/chat/`:
1. `ChatPage`: input box, send, Stop, message list from the store (E3-T7), `status` line (retrieving, reranking, answering). Default `as_of` empty (server echoes the applied date in `meta`; show it).
2. `Answer`: renders each sentence with `react-markdown` (added by E3-T1) with raw HTML disabled (no `rehype-raw`), links limited to `https:` and opened with `rel="noopener noreferrer"`, images not rendered. A sentence with no `citation` still renders but without a marker.
3. `CitationMarker` and `CitationPanel`: a numbered marker after the sentence opens a side panel with `title`, `section_path` and `cited_text` (fall back to `quote` when `cited_text` is null) from the `citation` payload, and `doc_version` as the version label. Panel content is plain text. Use only fields in the frozen contract (E2-T10); if a field is missing show nothing for it. The payload is `{sentence, chunk_id, doc_version, title, section_path, quote, cited_text, start, end, licence_class}` (E2-T10; arch 6.2 lists only chunk id and range).
4. Stable keys per sentence so streaming appends do not remount earlier sentences; focus stays in the input; markers are buttons with an accessible name.

Out of scope: refusal, degraded and footer UI (E3-T9), conversation history list, feedback buttons (the arch lists the routes, no ticket plans them).

## Acceptance criteria
- [ ] Given a sentence containing `<img src=x onerror=alert(1)>` and `<script>`, when rendered, then the DOM has no `img`, `script` or `onerror` attribute from the text (`frontend/src/chat/Answer.test.tsx::test_no_raw_html`).
- [ ] Given a `javascript:` link and an `https:` link in the markdown, then only the `https:` one is an anchor and it has `rel="noopener noreferrer"` (`Answer.test.tsx::test_links_filtered`).
- [ ] Given two sentences with citations 1 and 2, when marker 2 is clicked, then the panel shows the second citation's title and cited text (`CitationPanel.test.tsx::test_open_panel`).
- [ ] Given a third sentence arriving, then the first two DOM nodes are not remounted (`Answer.test.tsx::test_streaming_append_keeps_nodes`).
- [ ] `npm run typecheck`, `npm run lint` and `npm run test` exit 0.
