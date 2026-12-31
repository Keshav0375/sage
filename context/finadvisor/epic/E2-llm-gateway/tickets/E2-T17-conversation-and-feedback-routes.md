---
key: "E2-T17"
title: "Add the api routes for conversations and feedback"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T11", "E2-T16"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security", "deep-dive/17-frontend.md#174-api-contract", "deep-dive/17-frontend.md#175-api-client-error-codes-retry-query-cache"]
issue: {"repo":"Keshav0375/FinAdvisor","number":515,"id":7324010234,"node_id":"I_kwDOSfd6OM8AAAABtIuG-g","url":"https://github.com/Keshav0375/FinAdvisor/issues/515"}
branch: "feat/E2-T17-conversation-and-feedback-routes"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/549"
updated: "2026-12-27"
---
## Summary
The api serves `GET /v1/me`, the user's own conversations and messages, delete, and feedback on an answer.

## Description
Why: 06 6.1 lists these routes and no ticket built them. None exists on master (only `/healthz` and `/readyz`). The SPA needs them (17.5, 17.7). Paths are relative to the FinAdvisor repo.

Arch 06 6.1: "own conversations, messages with redacted citations; delete = 204". "Another user's id = 404." Feedback: "`{score: -1 or 1, comment?}` | 204 ... One row per user and message; the last one wins (ASSUMPTION)". All errors are `{"error": {"code", "message", "request_id", "retryable"}}`.

**Files**
- New `backend/src/api/me.py` and `backend/src/api/conversations.py` (conversation and feedback routes, `APIRouter` as `api/probes.py`). Include both in `backend/src/main.py`.
- New migration (next free number in `backend/migrations/versions/`).
- Change `backend/src/chat_pipeline/pipeline.py` (below) and `backend/tests/test_service_gate.py` `ADDED_INTEGRATION`.

**Every route** uses `get_principal` and `get_principal_session` (`src/auth/principal.py`), so RLS limits each row to its owner. It has a fixed `operation_id`, a response model, the error bodies of 6.1 and the bearer scheme (17.4). Add no `WHERE user_id` as the only guard; RLS stays the guard. A row that RLS hides is 404 `NOT_FOUND`.

**Routes**
| Route | Answer |
|---|---|
| `GET /v1/me` | `{user_id, tenant_id, display_name, role, tier, jurisdictions}`. Values from the principal; `display_name` from `users`, may be null |
| `GET /v1/conversations?cursor` | `{items: [{id, title, created_at, updated_at}], next_cursor}`, 20 per page, newest `updated_at` first |
| `GET /v1/conversations/{id}` | one item of the list |
| `GET /v1/conversations/{id}/messages?cursor` | `{items: [{id, turn_id, role, content, status, citations, refusal_code, retrieval_degraded, steps, created_at, feedback_score}], next_cursor}`, oldest first, 50 per page (ASSUMPTION), a question before its answer |
| `DELETE /v1/conversations/{id}` | 204 |
| `POST /v1/messages/{id}/feedback` | 204 |

- `title`: the stored value. If null, the first 80 characters of the first user message (ASSUMPTION; it is already redacted).
- `citations`: the stored `citation` payloads of E2-T11. `feedback_score`: the caller's score, or null.
- `cursor`: opaque, made from the sort key and the id.
- A bad cursor, a bad body or a bad id gives 422 in the 6.1 error shape, code `INVALID_REQUEST` (ASSUMPTION: 6.1 names no code). If a validation handler exists, use it.
- Feedback: only an assistant message of the caller's own, not deleted conversation; else 404. `comment` is at most 2,000 characters (ASSUMPTION) and goes through `app.state.redactor` before the insert; a redactor error gives `GUARD_ERROR` and stores nothing. Upsert with `ON CONFLICT (tenant_id, user_id, message_id) DO UPDATE`.

**Delete** (ASSUMPTION, the conservative choice): set `conversations.deleted_at`; remove no row. Reasons: `fa_app` has no DELETE grant, `eval_scores` and `feedback` point at messages, and arch 05 5.3 keeps the message delete off until the open question is answered. A deleted conversation is 404 on every route here and on `POST /v1/chat` with its id.

**Migration** (grants and policies of `0003_roles_rls.py` already allow `fa_app` SELECT, INSERT and UPDATE; add no grant)
- `conversations.deleted_at timestamptz` (null).
- `messages.created_at timestamptz NOT NULL DEFAULT now()` (the table has none).
- `messages.steps jsonb NULL` (ADR-081): the finished `status` payloads of the turn without `sources`. The save of E2-T11 writes it on the assistant row; old rows and user rows have null.
- `users.display_name text` (null).
- `UNIQUE (tenant_id, user_id, message_id)` on `feedback`.

**Pipeline changes** (E2-T11 code)
- A deleted `conversation_id` gives 404 before the stream.
- Each saved turn sets `conversations.updated_at = now()`.
- E2-T11 stores two `messages` rows per turn (`user`, `assistant`); the assistant row has the `message_id` of `meta`.

Out of scope: the OpenAPI file and typed client (E3-T2), the UI (E3-T10), erasure, retention delete (E4-T11), admin routes.
Live run: E9-T6 (history and feedback on AWS), E9-T4 (one thumbs up).

## Tests
- Unit: `backend/tests/unit/test_conversation_schemas.py`
- Integration: `backend/tests/integration/test_conversations.py` (Postgres with RLS; marker `integration`)

## Acceptance criteria
- [ ] Given a signed-in user, then `GET /v1/me` returns the six fields from the database, not from token claims; `display_name` is null when not set; no token gives 401 (`backend/tests/integration/test_conversations.py::test_me`).
- [ ] Given 25 conversations, then the first page has 20 items newest first, `next_cursor` gives the other 5, and the last `next_cursor` is null (`::test_list_pages`).
- [ ] Given a turn made through `POST /v1/chat` (fake model), then messages returns the question and then the answer, the answer id equals `meta.message_id`, `citations` equal the streamed ones and `steps` equal the finished `status` events without `sources` (`::test_messages_after_turn`).
- [ ] Given another user's conversation id, also of the same tenant, then the get, messages and delete routes return 404 and change nothing, and that conversation is not in the list; feedback on their message returns 404 and writes no row (`::test_other_user_404`).
- [ ] Given a delete, then 204; the list, get, messages, feedback and a chat turn with that id return 404 or omit it; the message rows stay (`::test_soft_delete`).
- [ ] Given feedback 1, then -1 by the same user, then one row holds -1 and `feedback_score` is -1; the comment is stored redacted; a redactor error gives `GUARD_ERROR` and no row (`::test_feedback_upsert`).
- [ ] Given score 0, an unknown field, a 2,001 character comment or a bad cursor, then 422 with code `INVALID_REQUEST`; a cursor survives encode and decode (`backend/tests/unit/test_conversation_schemas.py::test_validation_and_cursor`).
- [ ] The migration upgrades and downgrades on an empty database (`backend/tests/test_migrations.py` passes).
