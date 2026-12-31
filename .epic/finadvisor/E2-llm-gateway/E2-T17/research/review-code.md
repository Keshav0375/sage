verdict: PASS
sha: ec04a01b138c597d6c45a56a48b73b9213804267

No blocker and no fix. The `no-store` finding is closed for every `/v1/` response tried, except the two chat streams, which keep their own `no-cache`. Integration tests were NOT run (no Docker).
Paths are under `context/.runtime/sde/worktrees/E2-T17/backend/`.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/unit/test_conversation_schemas.py:41 (guards src/api/conversations.py, `list_messages` `max_length`) | The padded-cursor case covers only the list route. | `max_length` removed from the messages route alone: `14 passed`. | Add `f"/v1/conversations/{uuid.uuid4()}/messages?cursor={too_long}"` to `paths`. Tried: passes as is, red (503 != 422) without the limit. |
| note (follow-up, not this diff) | src/api/chat.py:61 | `POST /v1/chat` and `GET /v1/chat/{turn_id}/events` send `no-cache`; arch 17.10 says `/v1/*` is `no-store`. | `no-cache` lets a browser store the resume stream, which holds answer text. E2-T11 ticket line 28 asks for `no-cache` and test_chat_route.py:175 pins it, so this ticket is right to keep it. | Settle the arch / E2-T11 conflict in a later ticket (for example `no-cache, no-store`). |

## Diff 03373ea..ec04a01
- `git diff --stat`: `backend/src/api/edge.py` (+13), `backend/tests/integration/test_conversations.py` (+9 -1), `backend/tests/unit/test_conversation_schemas.py` (+9 -3), `backend/tests/unit/test_edge.py` (+11). No other file changed, so the earlier evidence on the rest of `origin/master...HEAD` (21 files) carries over. origin/master is still the merge base (7333dc2; not fetched).
- HEAD was ec04a01 and `git status --porcelain` was empty before and after. Ignored caches were already there. Mutations and gates ran in `git archive` copies under the session scratchpad.
- Imported `src`: `<scratchpad>/t17rc.n6fQ/backend/src/__init__.py` (mutations), `<scratchpad>/t17gate.JaT7/backend/src/__init__.py` (gates). Baseline of the three unit files: `14 passed`.

## Mutations
| mutation | result line |
|---|---|
| `_no_store` wrap removed | `2 failed, 12 passed`: test_edge.py:213 (413) and test_conversation_schemas.py:58 (422), `assert None == 'no-store'` |
| same, loop reduced to `too_long`, `crashed`, `limited` in turn | each `1 failed`, `assert None == 'no-store'` |
| `setdefault` -> plain set | `1 failed, 13 passed`: test_chat_route.py:175 `assert 'no-store' == 'no-cache'` |
| wrap only what `tracked` sends (500 path keeps raw `send`) | `1 failed`: test_edge.py:213, `<Response [500 ...]>` without the header |
| `/v1/` path test removed | `1 failed`: test_edge.py:206, `/boom` has `cache-control` |
| same, `/boom` assert deleted | `1 failed`: test_edge.py:213, `/healthz` 200 has `cache-control: no-store` |
| cursor `max_length` removed (both routes; list only) | `1 failed`: test_conversation_schemas.py:57, `assert 503 == 422` |
| cursor `max_length` removed (messages only) | `14 passed`: GREEN, first note |
| test: 6060.0 clock step removed (the `(500, 429)` assert) | `1 failed`: `assert (429, 429) == (500, 429)` |
| test: padding removed and path entry dropped (`len > 200` half) | `1 failed`: `assert (104 > 200)` |
| `decode_cursor` refuses over 200 itself (decode half) | `1 failed`: test_conversation_schemas.py:62 `ApiError: INVALID_REQUEST` |

The earlier note "the over-200 case cannot fail" is closed for the list route.

Integration asserts, read only, not run: `/v1/me` `no-store` (test_conversations.py:162); `no-store` on the four 404s (:322); the admin stranger (:300, :311). `_new(..., role="admin")` stores the role and `dataclasses.replace(..., role="admin")` gives the principal the same, so the loop does test an admin caller. The header behaviour on me 200 and 404 was reproduced by the probe below; the admin RLS refusal was not.

## Can `_no_store` change streaming or headers? No
- It only edits `http.response.start` and passes every message on, one for one. Raw probe: three body messages arrived as the same objects; `test_ping_arrives` passes.
- `X-Request-Id`: `tracked` sets it before the wrapper runs; the 500 path puts it in the response itself. Every probe response had exactly one.
- No header lost or doubled: two `set-cookie` and `x-request-id` were kept and one `cache-control` added; a start message with `cache-control: no-cache` came out unchanged.
- Real app (fake session), with the wrap / without: me 200, list 200, get 404, delete 404, slash redirect 307 (`location` kept), 405 (`allow` kept), unknown 404, unconfigured-auth 503: `['no-store']` / `[]`. Chat SSE 200: `['no-cache']` both ways, `x-accel-buffering: no` kept. 413, 422, 429, 500: the unit tests above.
- `send` is rebound only for HTTP paths under `/v1/`, the same test as the fuse.

## Gates on ec04a01 (copy, through `worktree.py run E2-T17 --`)
- `make test-unit`: `993 passed, 165 deselected, 5 warnings in 31.40s`. Two earlier runs failed from the harness only: without `.git` in the copy `test_check_no_litellm::test_real_repo_is_clean` failed, and with a `PYTEST=` override `test_make_test_unit_deselects_integration` failed.
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `182 files already formatted`
- `mypy src/`: `Success: no issues found in 56 source files` (plus a note on two unused pyproject sections)
- `python3 -m unittest discover -s tests/ci`: `Ran 72 tests in 3.535s`, `OK`

## Checked and fine
- Arch 17.10 `no-store` from the api: src/api/edge.py:49-57, :88-89; all six new routes are under `/v1/`.
- Scope: the four files serve the finding and the two earlier test notes (long cursor, admin stranger). No skip, `noqa`, ignore or lowered limit added.

## Not checked
- Integration tests, compose and image checks, diff-cover, PR checks: not run.
- Security depth and database: other reviewers.

## Earlier report (03373ea)

verdict: PASS
sha: 03373eaa5dc77f638a5fecece755f71d7858b096

No blocker and no fix. Integration tests were NOT run here (no Docker), so criteria 1-6 and 8 rest on reading code and asserts.
Paths below are under `context/.runtime/sde/worktrees/E2-T17/backend/`.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/unit/test_conversation_schemas.py:45 (guards src/api/conversations.py cursor `max_length`) | The "cursor over 200 characters" case cannot fail. | Removing `max_length=CURSOR_MAX` in a copy still gives `1 passed`: `'a'*201` is refused by the decoder anyway. The messages route's limit has no case. | Send a decodable cursor padded past 200 characters (JSON with spaces) to both list routes. |
| note | src/conversations.py:124 | `value.encode()` has no observable effect under the test. | Replaced by `pass` in a copy: `1 passed`; the lone surrogate is still 422. The behaviour is tested, the line is not. Same form as `pipeline.py`. | None needed; delete only if pydantic's refusal is confirmed. |
| note | src/conversations.py:51-58, :180-194 | Forward paging does not show a turn that saves late with smaller ids. | Turn A (ids made first) and turn B run at once in one conversation; B saves; a client walks past B's ids; A saves. That walk never returns A (its ids are below the cursor). A walk from the start returns A before B. No row is repeated. Needs concurrent turns and more than 50 rows straddling. | Follow-up for E3-T10: refetch from the first page after a turn ends. |

## Acceptance criteria

| # | code | test (all `backend/`) | state |
|---|---|---|---|
| 1 me, six fields from DB, null name, 401 | src/api/me.py:29-41; src/auth/principal.py `display_name` | tests/integration/test_conversations.py:129 `test_me` | met; test not run |
| 2 25 conversations, 20 then 5, null cursor | src/conversations.py:41-45, :156-168 | test_conversations.py:182 `test_list_pages` | met; not run |
| 3 question then answer, message_id, citations, steps | src/conversations.py:51-58, :180-194; src/chat_pipeline/store.py `Packed.steps`, `save` | test_conversations.py:251 `test_messages_after_turn`; tests/chat_pipeline/test_turn_stream.py:239 `test_packed_steps` (run, passed) | met |
| 4 another user 404, no change, not listed, no feedback row | src/conversations.py:171-177, :184, :197-204, :227; RLS 0003 `_OWN_SUBJECT`, `_OWN_MESSAGE` (owner only, no admin-wide policy) | test_conversations.py:290 `test_other_user_404` | met; not run |
| 5 delete 204, 404 everywhere incl. chat, rows stay | src/conversations.py:38, :47-66, :197-204; src/chat_pipeline/store.py `_HAS_CONVERSATION`, `_STATUS` | test_conversations.py:322 `test_soft_delete`; tests/integration/test_chat.py:729, :882 | met; not run |
| 6 upsert -1, redacted comment, GUARD_ERROR no row | src/conversations.py:68-73, :207-236 | test_conversations.py:356 `test_feedback_upsert` | met; not run |
| 7 422 INVALID_REQUEST, cursor round trip | src/conversations.py:107-127, :134-147; src/api/chat.py `ChatRoute` | tests/unit/test_conversation_schemas.py:21 `test_validation_and_cursor` (run, passed) | met |
| 8 migration up and down on empty database | migrations/versions/0009_conversation_routes.py | tests/test_migrations.py:287 (existing), :338 | met by reading; not run |

## Commands run (through `worktree.py run E2-T17 --`)
- pytest `tests/unit/test_conversation_schemas.py tests/chat_pipeline`: `55 passed in 0.76s`
- `make test-unit`: `993 passed, 165 deselected, 5 warnings in 28.85s`
- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `182 files already formatted`
- `mypy src/`: `Success: no issues found in 56 source files`
- `python3 -m unittest discover -s tests/ci`: `Ran 72 tests ... OK`

## Vacuity: unit tests (mutations in a `git archive` copy; `src.__file__` was `<scratchpad>/mut.9Ug1/backend/src/__init__.py`; both baselines passed)

`test_validation_and_cursor`

| mutation | result |
|---|---|
| no `_whole`; score `int`; `extra="forbid"` removed; no comment `max_length`; no NUL check | red (test_chat_route.py:49, got 503 `UNAVAILABLE` instead of 422) |
| exists query before cursor decode; `if cursor:` instead of `is not None` | red (same assert) |
| naive time accepted | red: `DID NOT RAISE ApiError` |
| `OverflowError` / `AttributeError` not caught | red: `OverflowError: date value out of range` / `'int' object has no attribute 'replace'` |
| cursor drops microseconds | red at test_conversation_schemas.py:57 |
| `route_class=ChatRoute` removed | red: `KeyError: 'error'` |
| no `value.encode()`; no cursor `max_length` | GREEN, see notes |

`test_packed_steps`: keeps `start`, only `done`, no event filter, sources kept: all red at test_turn_stream.py:255. `"state" in payload` in place of the event test stayed green; with today's events it is equivalent.

## Vacuity: new or changed integration tests (read only, not run)

| test | removal it catches | gap |
|---|---|---|
| `test_me` | role taken from token claims; `display_name` query; its `u.id` filter (admin sees two rows); auth dependency | none seen |
| `test_list_pages` | page size, `n+1`, DESC order, the `id` half of the keyset (tied times), stored title | none seen |
| `test_message_pages` | order by id, page size 50, `m.id > after`, split pair, `citations or []` | none seen |
| `test_messages_after_turn` | steps not saved or with sources, citations, title fallback and its 80 cut, get = list item | `ORDER BY m.id` and `role='user'` of the title subquery (one user message only) |
| `test_other_user_404` | `_EXISTS`, row check of `_DELETE`, `_FEEDBACK_TARGET` | get and list rest on RLS, as the ticket wants |
| `test_soft_delete` | each `deleted_at IS NULL` (`_SELECT`, `_EXISTS`, `_DELETE`, `_FEEDBACK_TARGET`, `_HAS_CONVERSATION`), the delete commit | none seen |
| `test_feedback_upsert` | redaction, `ON CONFLICT`, comment/score update, assistant-only, fail-closed 503, no text in logs | empty-string comment to null |
| `test_query_plans` | any of the three new indexes | none seen (database reviewer runs it) |
| test_chat `check_saved` | `steps` not stored, or stored on the user row | |
| test_chat `test_foreign_conversation_404` | `deleted_at` in `_HAS_CONVERSATION` | |
| test_chat `test_meta_conversation_id` | `_TOUCH` (`updated_at > created_at`), touch on replay | |
| test_chat `test_delete_during_turn` | the `_STATUS` join (resume while running, same-key replay) | |
| `test_conversation_routes_roundtrip_with_rows` | a missing drop in downgrade (schema dump), lost rows | |
| test_v3_schema, test_leak_matrix, test_service_gate, test_migrations `HEAD` | pins of the new columns, unique key, counts, head | |

## Checked and fine
- Page walk, equal times: `_LIST` compares and orders by `(updated_at, id)`, a total order; the cursor keeps microseconds (mutation above). `_MESSAGES` orders by the unique `id` alone, so equal `created_at` cannot lose or repeat a row. A turn's two ids are made with no await between them (`pipeline.py:294-295`) and saved in one transaction.
- Page walk, concurrent change: a conversation touched between two list pages moves to the top. One already returned is not repeated; one not yet returned is missed by that walk only. Normal keyset behaviour.
- OpenAPI from `create_app().openapi()` on the copy: scheme `HTTPBearer` (http bearer) on all 6; ids `get_me`, `list_conversations`, `get_conversation`, `list_messages`, `delete_conversation`, `send_feedback`; 200 models `Me`, `ConversationPage`, `ConversationOut`, `MessagePage`; 204 on delete and feedback; `ErrorEnvelope` on 401/421/429/503, plus 422 (all but me), 404 (the four id routes), 413 (feedback).
- Old stored data: `sse_schema.py` has one commit (E2-T11, a58ae02), and events are stored with `exclude_unset`. Probe through the real route with a fake session: a stored citation with null `cited_text/start/end` and steps with partial or empty `facts` returned 200 and came back equal; a user row gave `citations []`, `steps null`. Rows older than 0009 have `steps` NULL, typed `| None`.
- Callers: `seq0_status` has one caller (`pipeline.resume`), which covers GET events and same-key replay; `_STATUS` needs `data.conversation_id`, which `open_turn` always writes. `replay` is reached only after it. `pack` callers unaffected (tuple shape unchanged).
- Failure paths: delete during a turn (saved, hidden); second delete 404; redactor error stores nothing and runs before the first query; DB error in a route gives 503 through `ChatRoute`.
- Scope: all 19 files serve the ticket, its plan or D19. `pipeline.py` needs no change, as the plan says.
- Gates: no skip, xfail, `type: ignore` or lowered limit added; the `noqa F401/F811` lines are for the imported `seed` fixture. `test_leak_matrix` still inserts feedback. Service-gate counts only rise (8, 20, +8).
- Compose ports: `git grep` finds no other reader of the old or the new ports.
- Head `0009` pins: test_migrations.py, check_compose.sh, check_image.sh; no `0008` pin left in them.
- `git status --porcelain` empty before and after; HEAD 03373ea; `HEAD..origin/master` empty after a `git fetch`. Mutation copy moved to `~/.Trash/E2-T17-review-code-mut.9Ug1`.

## Not checked
- Integration tests, `check_compose.sh`, `check_image.sh`: not run (no Docker, by instruction).
- diff-cover, `tests/compose` run, PR check results: not run or read.
- Security (RLS depth) and database (indexes, migration locks): other reviewers.
