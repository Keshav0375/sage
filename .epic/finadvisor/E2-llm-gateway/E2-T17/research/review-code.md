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
