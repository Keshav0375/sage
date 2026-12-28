---
key: "E3-T10"
title: "Conversations: list, open, delete; feedback on an answer"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T6", "E3-T8", "E3-T9", "E2-T17"]
arch_refs: ["deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#173-routes-and-screens", "deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache", "deep-dive/17-frontend.md#176-sse-client-and-stream-state", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront"]
issue: {"repo":"Keshav0375/FinAdvisor","number":520,"id":7324013708,"node_id":"I_kwDOSfd6OM8AAAABtIuUjA","url":"https://github.com/Keshav0375/FinAdvisor/issues/520"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The user can list, open and delete their conversations, and can score an answer and add a comment.

## Description
Implements 17.3 ("The conversation list is a side panel of `/` and `/c/...`, not a route"), 17.5 (query keys) and 17.6 (saved answers). The routes are those of E2-T17; the typed client is E3-T2 and E3-T6. Paths are relative to `frontend/src/`.

**Modules** (17.2: a feature never imports another feature; `app` puts them together)
- `features/conversations/`: `ConversationList` (side panel), the hooks for list, messages and delete, `index.ts`.
- `features/feedback/`: `FeedbackButtons` (score -1 or 1, optional comment, at most 2,000 characters), `index.ts`.
- `features/chat/`: `SavedAnswer` and `History`, which get messages as props.
- `app/`: passes the messages to `History` and `FeedbackButtons` to the chat page as a render prop.

**Behaviour**
- Query keys `['conversations']` and `['conversations', id, 'messages']`. "Load more" uses `next_cursor`. A finished turn refreshes both.
- The list and the history each have four states: `Skeleton` while the first page loads, an empty text, an error with Retry, and data (17.3). A refresh of data that already shows does not bring the skeleton back.
- `/c/:conversationId` shows the history, then new turns. After the first answer of a new chat the URL becomes `/c/<id>` without a remount of the answer. An unknown id shows the general error and a link to `/`.
- Delete asks first (`ConfirmDialog`). "A delete removes the conversation from the cache after the 204." A delete of the open one goes to `/`. No automatic retry; a failure keeps the item and shows Retry.
- A saved answer shows its saved `steps` in a closed `StepList` (E3-T8); null shows no list. It is one text with a numbered source list; no markers after sentences (17.6). It uses the same sanitized markdown as E3-T8. `refused`, `interrupted` and `failed` messages show their notice text of E3-T9.
- Feedback shows on a complete answer only (ASSUMPTION). A live answer uses `meta.message_id` (keep it in the stream state if it is not there yet). A saved one shows `feedback_score` as pressed. A second click changes the score. Buttons have names and `aria-pressed`, so colour is not the only sign.
- Add the routes and examples that are missing to `frontend/mock-api` and `docs/contracts/examples/` (the backend test of E3-T2 checks the examples).

Out of scope: rename, search, the routes (E2-T17), Playwright (E3-T13).
Live run: E9-T1.

## Tests
- Unit: `frontend/src/features/conversations/ConversationList.test.tsx`, `frontend/src/features/feedback/FeedbackButtons.test.tsx`, `frontend/src/features/chat/SavedAnswer.test.tsx`
- Integration: `frontend/src/app/conversations.int.test.tsx` (real client code against the mock api)

## Acceptance criteria
- [ ] Given two pages, then "Load more" adds the second page and then goes away; an empty list shows an empty text (`ConversationList.test.tsx::pages_and_empty`).
- [ ] Given a saved message with `steps`, then a closed step list shows; with null there is none (`SavedAnswer.test.tsx::saved_steps`).
- [ ] Given a slow first page, then the skeleton shows and goes away with the data; a 503 shows an error with Retry; a later refresh shows no skeleton (`ConversationList.test.tsx::loading_error_data`, `History` too in `conversations.int.test.tsx::history_states`).
- [ ] Given a click on delete, then no request goes out before the confirm; after a 204 the item is gone; after a 503 it stays and Retry shows (`ConversationList.test.tsx::delete_confirm`).
- [ ] Given score 1 and then -1, then each click calls the callback once with the value, `aria-pressed` follows, and a failed call restores the old state with an error text (`FeedbackButtons.test.tsx::score_and_comment`).
- [ ] Given a saved message with two citations and `<img onerror>` in its content, then two numbered sources show and no `img` node; a `refused` message shows the refusal notice (`SavedAnswer.test.tsx::saved_answer_safe`).
- [ ] Against the mock api: open a conversation, see its history, score an answer, delete the open conversation and land on `/` with it gone from the list (`conversations.int.test.tsx::open_score_delete`).
- [ ] Against the mock api: the first answer of a new chat changes the URL to `/c/<id>`, the answer node is not remounted, the list shows the new item, and feedback posts to `meta.message_id` (`conversations.int.test.tsx::new_chat_to_history`).
- [ ] `npm run lint`, `npm run typecheck` and `npm run test` exit 0; coverage stays at or above the gate.
