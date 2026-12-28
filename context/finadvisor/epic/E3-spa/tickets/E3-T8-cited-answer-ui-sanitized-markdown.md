---
key: "E3-T8"
title: "Cited answer UI: sanitized markdown, citation panels"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T3", "E3-T7"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/06-interfaces-and-contracts.md#62-sse-event-contract-d5", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#173-routes-and-screens", "deep-dive/17-frontend.md#176-sse-client-and-stream-state", "deep-dive/17-frontend.md#178-design-system-and-accessibility", "deep-dive/17-frontend.md#179-security-headers-csp-sanitizing"]
issue: {"repo":"Keshav0375/FinAdvisor","number":435,"id":7043514656,"node_id":"I_kwDOSfd6OM8AAAABo9OBIA","url":"https://github.com/Keshav0375/FinAdvisor/issues/435"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A chat screen renders streamed sentences as sanitized markdown with a numbered citation marker per sentence and a panel that shows the cited source.

## Description
Why: model text is untrusted (retrieved text is spotlighted but the answer can still carry markup), so the SPA must never inject raw HTML (4.4, 17.9). Each sentence arrives after verification with its `citation` events (12.5), so every rendered sentence can show its source.

Build:
1. `features/chat/ChatPage`: question box, Send, "Stop showing" (17.6 rule 8), message list from `useChatStream` (E3-T7), the step list (item 6). `as_of` is empty by default; show the applied date from `meta`. After the first answer of a new chat the URL becomes `/c/<id>` with no remount of the answer (17.3).
2. `features/chat/Answer`: each sentence with `react-markdown`, raw HTML off (no `rehype-raw`), only paragraphs, lists, bold, italic, code and links. No images. Only `https:` links, with `rel="noopener noreferrer"`. `dangerouslySetInnerHTML` is forbidden by lint. A sentence with no `citation` renders with no marker.
3. `features/citations/CitationMarker` and `CitationPanel` (uses `Panel`, E3-T3): a numbered marker after the sentence opens a panel with `title`, `section_path`, `cited_text` (fall back to `quote` when `cited_text` is null) and `doc_version` as the version label. All plain text. A missing field shows nothing.
4. `features/chat` never imports `features/citations`. `ChatPage` takes the marker and the panel as render props; `app` puts them together (17.2).
5. Stable keys per sentence, so a new sentence does not remount earlier ones. `Sentence` uses `React.memo`, so a new sentence does not run the markdown of earlier ones again. Focus stays in the question box. The answer is a region with `role="log"`. A marker is a button named "Source N". Closing the panel returns the focus to its marker (17.8).
6. `features/chat/StepList` (17.6 rule 9, ADR-081): a native `<details>` above the answer with one row per step: name, state as sign and text, time, facts. Texts: "Checked the question", "Searched the documents: 30 passages", "Ranked the passages: kept 6 of 15", "Found enough evidence" with the source titles (or "Not enough evidence"), "Wrote the answer", "Checked each quote: 5 kept, 1 removed"; a cache hit says "Used a checked earlier answer". Open while it works; closes to "6 steps, 3.2 s" when the first sentence shows, but not after the user opened or closed it by hand. `StatusLine` reads out only the present step. All plain text. It never says that these are thoughts of the model.
7. Look (ADR-080): one centre column of at most 48rem, the question box at the bottom, the answer without a box, small number markers, as in the Claude chat; the source panel as in NotebookLM (the exact quote first, then title, section and version).

Out of scope: refusal, degraded, error and footer UI (E3-T9), conversation list, history and feedback (E3-T10), Playwright (E3-T13), live run: E9-T2.

## Tests
- Unit: `frontend/src/features/chat/Answer.test.tsx`, `frontend/src/features/chat/StepList.test.tsx`, `frontend/src/features/citations/CitationPanel.test.tsx`
- Integration: `frontend/src/app/chatPage.int.test.tsx` (the composed screen with the mock api)

## Acceptance criteria
- [ ] Given a sentence with `<img src=x onerror=alert(1)>` and `<script>`, then the DOM has no `img`, `script` or `onerror` from the text (`frontend/src/features/chat/Answer.test.tsx::test_no_raw_html`).
- [ ] Given a `javascript:` link, an `http:` link and an `https:` link, then only the `https:` one is an anchor and it has `rel="noopener noreferrer"` (`Answer.test.tsx::test_links_filtered`).
- [ ] Given two sentences with citations 1 and 2, when marker 2 is clicked, then the panel shows the second title and cited text; with `cited_text: null` it shows `quote` (`frontend/src/features/citations/CitationPanel.test.tsx::test_open_panel`).
- [ ] Given an open panel, when it is closed, then the focus is on its marker; `axe-core` finds no violation in the panel (`CitationPanel.test.tsx::test_focus_and_axe`).
- [ ] Given a third sentence arrives, then the first two DOM nodes are not remounted and their markdown does not run again (`Answer.test.tsx::test_streaming_append_keeps_nodes`).
- [ ] Given the mock api, when a question is sent, then the steps show one after the other and close at the first sentence, sentences with markers appear in a `role="log"` region, the applied date shows, the focus stays in the question box, and a marker opens its source (`frontend/src/app/chatPage.int.test.tsx::test_cited_answer`).
- [ ] Given running, done, skipped and failed steps, then each has its text, time and facts; the list closes at the first sentence, opens again on a click and then stays open; a title with `<b>` shows as plain text; axe-core finds no violation (`StepList.test.tsx::test_states`, `::test_open_close`, `::test_plain_text`).
- [ ] Given the first answer of a new chat, then the path is `/c/<id>` and the answer nodes are the same (`chatPage.int.test.tsx::test_url_without_remount`).
- [ ] `npm run typecheck`, `npm run lint` and `npm run test` exit 0; the coverage limit holds.
