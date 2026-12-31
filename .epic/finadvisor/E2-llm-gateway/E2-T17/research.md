# E2-T17 research: api routes for conversations and feedback

Paths without a prefix are in the worktree `context/.runtime/sde/worktrees/E2-T17/`; `B/` = `backend/`.
Parts (evidence, full code): `research/migration-and-queries.md` (MQ), `research/pipeline.md` (PL),
`research/routes-and-tests.md` (RT). Raw output: `research/probe/`.
"Measured" = run on PostgreSQL 17.10 as `fa_app` under FORCE RLS, or with the locked Python packages.

## Criteria

1. `GET /v1/me`: six fields from the `users` row, not token claims; `display_name` null when unset; no token 401.
2. 25 conversations: 20 newest first, then 5, last `next_cursor` null.
3. After a chat turn: question, then answer; id = `meta.message_id`; `citations` = streamed; `steps` = finished `status` events without `sources`.
4. Another user (same or other tenant): get, messages, delete 404 and no change; not listed; feedback 404 and no row.
5. Delete: 204; then list omits it, and get, messages, feedback and chat with that id give 404; message rows stay.
6. Feedback 1 then -1: one row, -1, `feedback_score` -1; comment stored redacted; redactor error gives `GUARD_ERROR` and no row.
7. Score 0, unknown field, 2,001 characters, bad cursor: 422 `INVALID_REQUEST`; a cursor survives encode and decode.
8. The migration goes up and down on an empty database.
9. D19: compose ports under 32768; indexes for the history read and the replay, proven by a query plan.

## Code today

- Head is `0008` (`B/migrations/versions/0008_openai_embed_generation.py:16`). `conversations`, `messages`, `feedback`: `0002_v3_schema.py:148-176,275-283`. `messages` has no time column; no secondary index exists on `messages` or `conversations`.
- Policies: a user sees own conversations, messages through the owning conversation, own feedback on a visible message (`0003_roles_rls.py:39-48,207-222`). Grants are table-level, SELECT, INSERT, UPDATE (`:77-80`): new columns need no grant.
- `users_select_app` shows an admin **every** user of the tenant (`0003_roles_rls.py:181-185`).
- Only `/v1/chat` and its events route exist (`B/src/api/chat.py:66,77`), included at `B/src/main.py:167-171`.
- `ChatRoute` (`B/src/api/chat.py:27-52`) maps `ApiError` to the envelope, validation and `HTTPException` to 422 `INVALID_REQUEST`, all else to 503; auth errors go to `main.py:176-180`.
- `get_principal_session` does not commit (`B/src/auth/principal.py:155-161`). Principal cache: 60 s (`B/src/config.py:165`).
- All chat SQL is in `B/src/chat_pipeline/store.py`: `_HAS_CONVERSATION` :49, `_HISTORY` :58-65, `_MESSAGE` :66-71, `_STATUS` :81-84, `_SAVED` :85-91, `open_turn` :237-284, `save` :310-369, `pack` :137-165.
- The question id is made before the answer id, with no await between (`B/src/chat_pipeline/pipeline.py:293-295`). Both rows are inserted in one transaction (`store.py:316-351`).
- No code in `B/src` writes `feedback` (only `db/rls.py:41` names it).

## Arch rules

- 06 6.1: `{"error": {"code","message","request_id","retryable"}}`, "a stable code and a fixed message, never exception text"; "Another user's id = 404"; "One row per user and message; the last one wins (ASSUMPTION)". `GUARD_ERROR` has no HTTP status there.
- 06 6.2 Resume 1: "Read the turn row in Postgres under RLS first (ownership), then the Valkey stream."
- 17.4: each `/v1` route needs a fixed `operation_id`, a response model, the error body for its status codes, and the bearer scheme.
- 05 5.3: `messages` "the message delete stays OFF until Keshav answers open question 5".
- ADR-081: "The finished steps are saved in `messages.steps`."
- 15.5: "roll back the image, keep the schema".

## Library facts

- fastapi 0.168.1, starlette 1.11.2, pydantic 2.13.4, sqlalchemy 2.0.49 (`B/poetry.lock`; all measured in `probe/routes/`):
  - The exit code of a yield dependency runs **after** the response. A commit there that fails still sends 204. So commit in the handler or its service, before return: a failed commit is then 503.
  - Order: edge 429/413, broken JSON 422, `get_principal` 401/421/503, field, path and query checks 422, handler. So 401 wins over 422, except for broken JSON.
  - `Literal[-1, 1]` accepts `1.0` and `true`; `Annotated[Literal[-1, 1], BeforeValidator(f)]`, with `f` refusing `type(v) is not int`, refuses `1.0`, `true`, `"1"` and keeps `enum: [-1, 1]`.
  - `HTTPBearer` inside `get_principal` already puts the bearer scheme in OpenAPI. A 422 entry in `responses=` replaces FastAPI's own.
  - pydantic refuses a lone surrogate but accepts NUL.
- PostgreSQL 17 docs: ADD COLUMN with a non-volatile default rewrites nothing; `ALTER TABLE` takes ACCESS EXCLUSIVE; a plain `CREATE INDEX` blocks writes, not reads. Leakproof operators may run before the RLS check, so the indexes work under RLS (measured: `uuid_eq`, `uuid_lt`, `uuid_gt`, `timestamptz_eq` are leakproof).
- Row locks (PG 17, 13.3): the FK check of a message insert takes FOR KEY SHARE; an UPDATE of a non-key column takes FOR NO KEY UPDATE; these two do not conflict.

## Files to change

### Migration, new `B/migrations/versions/0009_conversation_routes.py`
Exact text in MQ "Migration" (copy: `probe/0009_conversation_routes.py`):
- `conversations.deleted_at timestamptz`; `messages.created_at timestamptz NOT NULL DEFAULT now()`, `messages.steps jsonb`; `users.display_name text`; `ALTER TABLE feedback ADD UNIQUE (tenant_id, user_id, message_id)`.
- `messages_conversation_idx (tenant_id, conversation_id, id)`; `messages_turn_idx (tenant_id, turn_id)`; `conversations_list_idx (tenant_id, user_id, updated_at, id) WHERE deleted_at IS NULL`.
- Down drops them in reverse. No grant, no policy. **Do not put `deleted_at` in a policy**: the save after a delete would be refused.

### Backend source
| File | Change |
|---|---|
| `B/src/conversations.py` (new) | models, cursor codec, SQL, commit, feedback flow (`CLAUDE.md`: no logic in routers) |
| `B/src/api/me.py`, `B/src/api/conversations.py` (new) | `APIRouter(prefix="/v1", route_class=ChatRoute, responses=...)`; `operation_id`: `get_me`, `list_conversations`, `get_conversation`, `list_messages`, `delete_conversation`, `send_feedback` |
| `B/src/api/envelope.py` | `ErrorBody`, `ErrorEnvelope` models for `responses=` |
| `B/src/auth/principal.py` | `display_name(session, principal)`: `SELECT display_name FROM users WHERE tenant_id = :t AND id = :u`; the `id` test is needed, see the admin policy |
| `B/src/main.py:167-171` | include both routers |
| `B/src/chat_pipeline/store.py` | see "Pipeline" below. `pipeline.py` needs no change, although the ticket names it |
| `docs/repo-layout.md:8-15` | rows for the new modules |

### SQL of the routes (full text in MQ "SQL", all measured)
- List: `(updated_at, id) < (:at, :id)`, `ORDER BY updated_at DESC, id DESC LIMIT 21`, `deleted_at IS NULL`; `title` = `COALESCE(title, left(first user message, 80))`; first page uses the highest date and uuid.
- Messages: first the exists statement (404), then `id > :after ORDER BY id LIMIT 51`, LEFT JOIN `feedback` (RLS keeps it to the caller).
- Delete: `UPDATE ... SET deleted_at = now() ... AND deleted_at IS NULL RETURNING id`; no row = 404, also for a second delete.
- Feedback: redact with no transaction open, select the message (`role = 'assistant'`, conversation not deleted; none = 404), upsert, commit. Without the select, a hidden message fails the RLS check and would be a 503.

### Pipeline (`store.py`, code in PL "Answer")
1. `_HAS_CONVERSATION` adds `AND deleted_at IS NULL`.
2. `_STATUS` joins `conversations` on `data ->> 'conversation_id'` and needs `deleted_at IS NULL`. `resume` is its only caller (`pipeline.py:324`), so this covers the repeated key and `GET /v1/chat/{turn_id}/events`.
3. New `_TOUCH` (`updated_at = now()`) in `save`, after the two inserts, inside `if turn.question is not None:`.
4. `_MESSAGE` gets `steps`; value from a **property** `Packed.steps`: status entries with `state != "start"` (`pack` already removes `sources`). Not a fourth tuple field: `rebuild(*packed)` in tests would break. User row: null.
5. Remove the stale comments at :56-57; the docstring at :372 also names a deleted conversation. Seq 0 `data.events` stays: replay needs it.

### Pins and tests that go red (complete list; with these patched, 124 integration and 991 unit tests passed on old code + 0009, 29 skipped for lack of Valkey and Kafka)
| Path:line | New value |
|---|---|
| `B/tests/test_migrations.py:36` | `HEAD = "0009"` |
| `B/tests/integration/test_v3_schema.py:50` | users: `display_name: text` |
| `:111` / `:127` | conversations: `deleted_at`; messages: `created_at`, `steps` |
| `:269` | feedback unique `(tenant_id, user_id, message_id)` |
| `:307` / `:334` | nullable: the three nullable columns; default: `messages.created_at` = `now()` |
| `B/tests/integration/test_leak_matrix.py:138-139` | inserts a second feedback row for one user and message: point it at the new message (code in MQ "Pins") |
| `B/tests/docker/check_image.sh:139,140` | `0009` (not a gate, red on master) |
| `tests/compose/check_compose.sh:152,155` | `0009` |
| `tests/compose/check_compose.sh:42-46,153-154` | Postgres 13432, Kafka 13092, api 13000, Valkey 13379, Kong 13100 |
| `tests/compose/check_compose.sh:158-162,166` | 14432, 14092, 14000, 14379, 14100 |
| `B/tests/test_service_gate.py:33` | `test_migrations.py`: 8 |
| `:60` / `:39-63` | `test_chat.py`: 20; new `"integration/test_conversations.py": 7` |

No change: `B/tests/test_entrypoint.py:190` (its fake revision "0009" runs alone; passed), `B/tests/integration/test_rls_roles.py` (imports `HEAD`), `B/src/db/rls.py`. No test pins a route list, `operation_id` or non-unique index; no new setting. `tests/kong` ports 28100 and 28110 are already under 32768. No file outside `check_compose.sh` uses the old ports, and `tests/ci` does not pin them.

## Tests

`B/tests/integration/test_conversations.py` (7 tests; helpers and fixtures with lines in RT "Test plan"):

| Criterion | Test | Points |
|---|---|---|
| 1 | `test_me` | real token path (override cleared, `helpers/cognito.py`); token claims `admin`, row says `advisor`; an admin still gets the own name; name null, then set; no token 401 |
| 2 | `test_list_pages` | new user, 25 rows, two with equal `updated_at` at the page border |
| 3 | `test_messages_after_turn` | `running(...)` and `run.post`; steps compared on a copy |
| 4 | `test_other_user_404` | colleague and other tenant; an `assistant` message; rows and `deleted_at` unchanged |
| 5 | `test_soft_delete` | chat turn, delete, all routes, second delete 404; row count equal |
| 6 | `test_feedback_upsert` | phone number in the comment is stored redacted; `redact` patched to raise: 503 `GUARD_ERROR`, no row, no text in logs |
| 9 | `test_query_plans` | below |

- 7: `B/tests/unit/test_conversation_schemas.py::test_validation_and_cursor`. The app needs `app.state.settings` (edge) and `app.state.db = FakeDb()` (`B/tests/chat_pipeline/support.py:116`), else 503 comes before 422.
- 8: `B/tests/test_migrations.py`, plus one new test: 0008 with a conversation, message and feedback row, up, rows kept, down, schema equals 0008 (shape of `:319-335`).
- `test_query_plans`: as `fa_app` with the `app.*` settings, `SET LOCAL enable_seqscan = off`, `plan_cache_mode = force_generic_plan`, `PREPARE` the module's own SQL, `EXPLAIN (FORMAT JSON) EXECUTE`. Assert index names: history and messages page `messages_conversation_idx`, replay `messages_turn_idx`, list `conversations_list_idx`. Measured: chosen with 8 rows and with 20,000; without the indexes the plan falls to the primary keys, so the test goes red.
- Pipeline: `B/tests/chat_pipeline/test_turn_stream.py` new `test_packed_steps` (unit). `B/tests/integration/test_chat.py`: `check_saved` (:347-362) checks `steps`; `test_foreign_conversation_404` (:720-740) adds a deleted own conversation; `test_meta_conversation_id` (:743-764) checks `updated_at`; new `test_delete_during_turn` with `FakeGateway(pause_at=2)`: delete while paused, stream ends with `done`, rows saved, `deleted_at` still set, then events, same key and new key all 404.
- Tests that check order use `new_id`; fixture ids are `uuid4` (D7). The tests post at most twice per user, under the limit of 6.

## Same-file risk

- E2-T12 (`pipeline.py`, `gateway.py`) and E2-T13 (a migration, `test_v3_schema.py`, `test_service_gate.py`) do not run beside this ticket (`execution.md`). After a rebase check the head again; a second `0009` makes two heads.
- E3-T2 reads the OpenAPI of these routes.

## Decisions

1. **Messages sort by `id` alone**, as the history read does. Both rows of a turn share `created_at`, and all rows older than 0009 get one `created_at` (measured on 500,190 rows), so `created_at` cannot order them; `id` is unique, so no page loses or repeats a row. ids are 48 bits of ms plus a value that only rises inside a process (`B/src/ids.py:27-42`); a question comes before its answer also with two api processes (measured; two turns opened in the same ms may give q, q, a, a). This replaces "created_at, id" of RT and is the first index form of D19.
2. **One cursor codec**: base64url of `[time ISO with microseconds, id]`, for `updated_at` in the list and `created_at` in messages, where the query uses only the id. Bad input gives 422 (catch `ValueError, TypeError, AttributeError, OverflowError, RecursionError`); `max_length=200`; test `cursor is not None`, so `?cursor=` is 422. Code in RT "Names".
3. **List cursor** `(updated_at, id)`: 25 rows with one equal `updated_at` came once each at page sizes 1, 3 and 20 (measured). A turn between two reads moves its conversation to the top: that walk can miss it but never repeats a read row; page 1 shows it on refresh.
4. **Indexes**: the three above. Measured, before to after, 500,000 messages in one tenant: history 177 to 0.08 ms, replay 117 to 0.02, messages page 131 to 0.12, list 192 to 0.07. The list index is not in D19; without it the list scans all conversations of the tenant (8 to 13 ms at 50,000, and it grows). Partial, because deleted rows are never removed. It is not unique, so an `updated_at` change keeps the weak row lock.
5. **Delete during a running turn**: write the rows and keep them hidden; no code. The stream runs to its end. `_TOUCH` writes only `updated_at`; nothing clears `deleted_at`. No deadlock: two saves share the FK lock, the second `_TOUCH` waits for the first commit; the delete updates one row and holds nothing else. The wait counts against the 2 s save limit but lasts one short transaction.
6. **Replay of a deleted conversation is 404** (same key, and the events route): else the answer text comes back after a delete. The ticket does not name it. An already open stream runs on; the Valkey stream ends by its TTL of 600 s; the answer cache holds no conversation data. The same key with another body stays 409.
7. `updated_at` moves for each turn that writes message rows; a guard failure or replay does not move it.
8. **No dedupe before the UNIQUE**: nothing writes feedback yet, and a duplicate fails the upgrade cleanly at 0008 (measured, error 23505). A dedupe would need NO FORCE, delete, FORCE, as 0007 does.
9. **Up and down with rows** (measured, 500,190 messages): no rewrite, 1.8 s in all, rows kept, schema after down equals 0008. All in one transaction, so reads of `messages` and `users` also wait until commit. Down loses `deleted_at` (deleted conversations show again), `steps`, `created_at`, `display_name`. Plain `CREATE INDEX`: no live database exists (ASSUMPTION); a `shortcut:` comment names CONCURRENTLY.
10. **Image rollback needs no downgrade** for 0009: the old image runs on it (measured) but ignores `deleted_at` in chat. The new image fails on 0008, so migrate first. A rollback past E2-T8 still needs `alembic downgrade 0007`, which also undoes 0009.
11. `GUARD_ERROR` on feedback is **503, retryable false** (ASSUMPTION: 6.1 names no status; E2-T11 also sends it as not retryable).
12. Raise `ApiError(404, "NOT_FOUND", "Not found.")`, never `HTTPException(404)`: `ChatRoute` would make it 422.
13. `ChatRoute` is imported from `src.api.chat` as it is.
14. `title` and `display_name` may be null (a running or failed first turn has no message). `citations` is `[]` for a user row (ASSUMPTION). A null or empty comment is stored as null and skips the redactor; a later feedback replaces the comment. Redacted text may be longer than 2,000 characters and is stored whole.
15. `list_messages` uses `response_model_exclude_unset=True`, else `steps` get null keys and criterion 3 fails; declare response fields without defaults.
16. Page sizes, comment and cursor lengths are contract constants, not settings.
17. **Ports 13xxx and 14xxx**, not the 15432 and 25432 of the follow-up: 15432 is in `.env.integration:25`, and 20000 to 29999 are the factory's ticket ports.
18. Sage change after the run, not in this PR: 05 5.3 (new columns and indexes), 06 6.1 (`steps`, `INVALID_REQUEST`, the status of `GUARD_ERROR`).

## Unverified

- Not run: the `_STATUS` join, the `_MESSAGE` insert with `steps`, and parallel saves or a delete against a save. They rest on code and the PostgreSQL docs; `test_delete_during_turn` and `check_saved` prove the first two, no test proves two parallel saves.
- 29 tests (Valkey, Kafka, all of `test_chat.py`) were skipped in the probe: the PR checks run them.
- `check_compose.sh`, `check_image.sh` and the new ports were not run (Docker limit): the PR check `compose` proves them.
- Migration under live traffic (lock wait, possible deadlock with a save; no `lock_timeout` is set), index write cost, RDS.
- `GET /v1/me` can be up to 60 s old for role, tier and jurisdictions (principal cache); accepted, the values still come from `users`.
- Demo values: tokens from `B/tests/helpers/cognito.py`, a fake model, names and phone numbers made up in tests.
- The probe left a gitignored `backend/.venv` in the worktree.
