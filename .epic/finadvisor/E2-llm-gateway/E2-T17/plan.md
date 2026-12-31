# E2-T17 plan

`W/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T17/`, `B/` = `W/backend/`,
`R/` = `/Users/keshav/Projects/sage/.epic/finadvisor/E2-llm-gateway/E2-T17/research/`.
`TC` = `B/tests/integration/test_conversations.py`, `TS` = `B/tests/unit/test_conversation_schemas.py`.
One PR: 6 routes, migration 0009, `store.py`, pins, D19 ports. Where a part in `R/` differs from
`research.md`, `research.md` wins.

## Criteria
1. `GET /v1/me`, six fields from the database, null `display_name`, 401 -> `TC::test_me` (integration).
2. 25 conversations, 20 then 5, null last cursor -> `TC::test_list_pages` (integration).
3. Question then answer, `meta.message_id`, citations, steps -> `TC::test_messages_after_turn` (integration); `B/tests/chat_pipeline/test_turn_stream.py::test_packed_steps` (unit).
4. Another user (same and other tenant) 404, no change, not listed, no feedback row -> `TC::test_other_user_404` (integration).
5. Delete 204; list omits; get, messages, feedback, chat 404; rows stay -> `TC::test_soft_delete`; `B/tests/integration/test_chat.py::test_delete_during_turn` and `::test_foreign_conversation_404` (integration).
6. Feedback 1 then -1, redacted comment, redactor error -> `TC::test_feedback_upsert` (integration).
7. 422 `INVALID_REQUEST`, cursor round trip, cursor decoded before the exists query -> `TS::test_validation_and_cursor` (unit).
8. Migration up and down on an empty database -> `B/tests/test_migrations.py` (existing `test_downgrade_to_base_leaves_only_alembic_version` runs 0009 both ways); on a database with rows -> `::test_conversation_routes_roundtrip_with_rows` (integration).
9. D19 ports of both sets under 32768 -> `W/tests/compose/check_compose.sh` itself, run by the PR check `compose` (and locally, `--slot compose`), plus the grep in "Commands". No unit test: nothing else reads these ports.
10. D19 both `messages` indexes, query plan as `fa_app` -> `TC::test_query_plans` (integration).
11. A question before its answer when both have one `created_at`, and more than 50 rows with one `created_at` each once -> `TC::test_message_pages` (integration); the same for equal `updated_at` in the list -> `TC::test_list_pages`.

## Edits (in order)

### Contract the tests use (does not exist yet)
- Routes: `GET /v1/me`, `GET /v1/conversations?cursor`, `GET /v1/conversations/{id}`, `GET /v1/conversations/{id}/messages?cursor`, `DELETE /v1/conversations/{id}`, `POST /v1/messages/{id}/feedback` `{score, comment?}`.
- Bodies: me `{user_id, tenant_id, display_name, role, tier, jurisdictions}`; pages `{items, next_cursor}`; conversation `{id, title, created_at, updated_at}`; message `{id, turn_id, role, content, status, citations, refusal_code, retrieval_degraded, steps, created_at, feedback_score}`.
- `src.conversations`: `encode_cursor(at: datetime, row_id: UUID) -> str`, `decode_cursor(cursor: str) -> tuple[datetime, UUID]` (raises `ApiError` 422), SQL constants `_LIST`, `_MESSAGES`.
- `src.chat_pipeline.store`: `_HISTORY`, `_SAVED` (exist), `Packed.steps` (property).

### Test-writer (tests first)

1. `TS` (new, unit, no marker). `test_validation_and_cursor`: app = `build_app()` of `tests.unit.test_chat_route` plus `app.state.db = FakeDb()` (`tests.chat_pipeline.support`; without it 503 comes before 422); reuse `client_of`, `check_error`. Each case is 422 `INVALID_REQUEST`, not retryable:
   - feedback POST on a random uuid: score 0, `"1"`, `1.0`, `true`, unknown field, comment of 2,001 characters, NUL, lone surrogate (raw JSON bytes `\ud800`);
   - `GET /v1/conversations?cursor=bad`, `?cursor=` (empty), a cursor over 200 characters; `GET /v1/conversations/{uuid}/messages?cursor=bad` (the fake session has no `execute`, so exists-before-decode gives 503 and goes red); `GET /v1/conversations/not-a-uuid`;
   - `decode_cursor(encode_cursor(at, id)) == (at, id)` with microseconds; `decode_cursor` raises `ApiError` for a naive time, an int id and year 1 with a positive offset.
2. `B/tests/chat_pipeline/test_turn_stream.py`: add `test_packed_steps`: `pack(events).steps` leaves out `state == "start"`, keeps `done`, `failed`, `skipped` in order, has no `facts.sources`, and ignores non-status events.
3. `TC` (new). `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`; `from tests.integration.test_chat import seed  # noqa: F401` and `running`, `Model`, `frames`, `of`, `one`, `error_of`, `principal_of`, `capture_logs`; switch caller with `run.who[0]`. Never import a `test_*` name. No parametrize (8 items exactly). Ids of messages whose order matters come from `to_uuid(new_id())`. New conversations and users get fresh uuids: tenants A and B share the seeded row ids.
   - `test_me`: real token path (`running(..., env=cognito.ENV)`, `run.app.dependency_overrides.clear()`, `FakeJwks`/`make_key`/`sign`/`claims` of `tests.helpers.cognito`, as `test_principal.py`); set the row's `idp_sub`. Token claims `custom:role=admin`, row says `advisor`; all six values equal the row; `display_name` null, then set; with the row `role='admin'` and a named colleague, still the own name; no token 401 `UNAUTHENTICATED`. Set rows before the first call or pass `PRINCIPAL_CACHE_TTL_S=0`.
   - `test_list_pages`: new user with 25 conversations, distinct `updated_at`, one with a stored `title`: page of 20 newest first, cursor gives 5, last `next_cursor` null, the stored title is returned, a conversation with no message has `title` null. Second new user with 25 conversations, all one `updated_at`: the walk returns each id once (20 + 5, `id` descending).
   - `test_message_pages`: one own conversation; 53 messages inserted by the admin `conn`, in shuffled order, all with one explicit `created_at`: first a lone `user`, then 26 question/answer pairs, so one pair is split between page 1 and page 2. Walk the cursor: pages of 50 and 3, ids equal the creation order, each once, each question right before its answer, last `next_cursor` null; the user rows have `citations == []`, `steps` null.
   - `test_messages_after_turn`: `run.post("k", message=<over 80 characters>)`. Items are `user` then `assistant`, both with the same `created_at`; assistant `id == meta.message_id`; `citations == of(events, "citation")`; `steps` equal the `status` events with `state != "start"`, `facts.sources` popped from a copy; `feedback_score` null. `GET /v1/conversations/{id}` equals the list item and `title == message[:80]`.
   - `test_other_user_404`: owner's conversation with a `user` and an `assistant` message. As a colleague and as tenant B: get, messages, delete, feedback are 404 `NOT_FOUND`; the list omits it. `deleted_at` still null, message and feedback counts unchanged.
   - `test_soft_delete`: a chat turn, `DELETE` 204; list omits it; get, messages, feedback, `POST /v1/chat` with the id and a second `DELETE` are 404; message count unchanged.
   - `test_feedback_upsert`: 1 then -1 with a made-up phone number in the comment: one row, score -1, comment holds `[PHONE_REDACTED]` and not the number; `feedback_score == -1`. Feedback on the `user` message is 404. On a second answer, `monkeypatch.setattr(run.app.state.redactor, "redact", <raises with a marker>)`: 503 `GUARD_ERROR`, `retryable` false, no row for that message, marker not in the logs.
   - `test_query_plans`: connection `session(world.database, "fa_app")` + `principal(...)` of `rls_support`; seed (admin) 4 conversations of the user with 2 messages each and one seq 0 `turn_events` row for one turn. In the transaction `SET LOCAL enable_seqscan = off` and `SET LOCAL plan_cache_mode = force_generic_plan`. For each statement: `c = stmt.compile(dialect=sqlalchemy.dialects.postgresql.asyncpg.dialect())` (gives `$n` and `c.positiontup`), `PREPARE q_x AS {c}`, `EXPLAIN (FORMAT JSON) EXECUTE q_x('...', ...)` with quoted literals; collect every `Index Name`. Assert: `store._HISTORY` (t, c) has `messages_conversation_idx`; `store._SAVED` (t, turn) has `messages_turn_idx`; `conversations._MESSAGES` (t, c, after=nil uuid, n=51) has `messages_conversation_idx`; `conversations._LIST` (t, at=`9999-12-31 00:00:00+00`, id=max uuid, n=21) has `conversations_list_idx`. Assert nothing about other indexes. Model: `R/probe/tiny.py`.
4. `B/tests/integration/test_chat.py`:
   - `check_saved` (:347-362): `json.loads(saved["steps"])` equals the non-`start` `status` events with `facts.sources` removed on a copy (callers reuse `events`); the user row's `steps` is None.
   - `test_foreign_conversation_404` (:720-740): add an own conversation with `deleted_at` set to the loop.
   - `test_meta_conversation_id` (:743-764): `updated_at > created_at` after turn one, larger after turn two, unchanged after replaying a key.
   - New `test_delete_during_turn` (`FakeGateway(pause_at=2)`, `start_post` :843; read the conversation id from the seq 0 row): while paused `DELETE` gives 204 and GET events 404; resume the gateway: stream ends `done`, `check_saved` passes, `deleted_at` still set; then GET events 404, same key and body 404, new key with the id 404, one model call.
5. `B/tests/test_migrations.py`: `:36` `HEAD = "0009"`. New `test_conversation_routes_roundtrip_with_rows(new_database)`: `_alembic(db, "upgrade", "0008")`; `dump = _dump(db)`; with `_run_async(_execute(db, ...))`, one statement each and literal uuids, insert a `tenants` (id, slug, kind), `users` (tenant_id, id, idp_sub, role, tier, jurisdictions), `conversations` (tenant_id, id, user_id), `messages` (tenant_id, id, conversation_id, turn_id, role, content, status) and `feedback` (tenant_id, id, message_id, user_id, score) row; upgrade `head`; one row in each of messages, conversations, feedback; `created_at` not null, `steps` and `deleted_at` null; downgrade `0008`; `_dump(db) == dump`; rows still there. Do not import from `test_v3_schema` (cycle).
6. `B/tests/integration/test_v3_schema.py`: `:50` users add `"display_name": "text"`; `:111` conversations add `"deleted_at": TS`; `:127` messages add `"created_at": TS`, `"steps": "jsonb"`; `:269` feedback unique add `"(tenant_id, user_id, message_id)"`; `:307` NULLABLE add `conversations.deleted_at`, `messages.steps`, `users.display_name`; `:334` DEFAULTS add `"messages.created_at": "now()"`.
7. `B/tests/integration/test_leak_matrix.py:138-139`:
   ```python
   rows = {table: row_for(table, a) for table in (*SUBJECT_TABLES, "outbox")}
   # One feedback row per user and message (0009): the new row points at the new message.
   rows["feedback"]["message_id"] = rows["messages"]["id"]
   for table, row in rows.items():
       await db.execute(*insert_sql(table, row))
   ```
8. `B/tests/test_service_gate.py`: `:33` `test_migrations.py: 8` (comment names the 0009 roundtrip); `:60` `test_chat.py: 20`; add `"integration/test_conversations.py": 8` with a `# Conversation and feedback routes (E2-T17).` line.
9. `W/tests/compose/check_compose.sh`: `:42-46` Postgres 13432, Kafka 13092, API 13000, Valkey 13379, Kong 13100; `:153-154` curl 13000; `:158-162` 14432, 14092, 14000, 14379, 14100; `:166` curl 14000; `:152,155` `0009`.
10. `B/tests/docker/check_image.sh:139,140`: `0009`.

### Editor

11. `B/migrations/versions/0009_conversation_routes.py` (new): copy `R/probe/0009_conversation_routes.py` unchanged. No grant, no policy; `deleted_at` stays out of RLS; no unique index on `updated_at` or `deleted_at`. (c5, c8, c10)
12. `B/src/api/envelope.py`: `class ErrorBody(BaseModel)` (`code: str`, `message: str`, `request_id: str | None`, `retryable: bool`), `class ErrorEnvelope(BaseModel)` (`error: ErrorBody`), `def error_responses(*statuses: int) -> dict[int | str, dict[str, Any]]` returning `{s: {"model": ErrorEnvelope}}`. (routes)
13. `B/src/auth/principal.py`: `async def display_name(session: AsyncSession, principal: Principal) -> str | None` running `SELECT display_name FROM users WHERE tenant_id = :t AND id = :u` (the `id` test is needed: `users_select_app` shows an admin the whole tenant). (c1)
14. `B/src/conversations.py` (new; SQL text from `R/migration-and-queries.md` "SQL", codec from `R/routes-and-tests.md` "Names"):
    - Constants `PAGE_CONVERSATIONS = 20`, `PAGE_MESSAGES = 50`, `COMMENT_MAX = 2000`, `CURSOR_MAX = 200`; SQL `_LIST`, `_ONE`, `_EXISTS` (`... AND deleted_at IS NULL`), `_MESSAGES`, `_DELETE`, `_FEEDBACK_TARGET`, `_UPSERT`.
    - Response models, no field has a default: `ConversationOut(id, title: str | None, created_at, updated_at)`, `ConversationPage(items, next_cursor: str | None)`, `MessageOut(id, turn_id, role: str, content: str, status: str, citations: list[Citation], refusal_code: str | None, retrieval_degraded: bool, steps: list[Status] | None, created_at: datetime, feedback_score: int | None)`, `MessagePage(items, next_cursor)`; `Citation`, `Status` from `src.chat_pipeline.sse_schema`.
    - `FeedbackIn`: `ConfigDict(extra="forbid", hide_input_in_errors=True)`; `score: Annotated[Literal[-1, 1], BeforeValidator(_whole)]` (`_whole` raises `ValueError` when `type(v) is not int`); `comment: str | None = Field(default=None, max_length=COMMENT_MAX)` with the lone-surrogate/NUL validator of `pipeline.py:102-108`.
    - `encode_cursor`, `decode_cursor` (catch `ValueError, TypeError, AttributeError, OverflowError, RecursionError`; naive time refused; `ApiError(422, "INVALID_REQUEST", "The request is not valid.")`).
    - `list_conversations(session, principal, cursor: str | None) -> ConversationPage`: decode (`cursor is not None`), first page `at = datetime(9999, 12, 31, tzinfo=UTC)`, `id = UUID(int=2**128 - 1)`; fetch 21; `next_cursor` from row 20 `(updated_at, id)` only if a 21st exists.
    - `get_conversation(session, principal, conversation_id) -> ConversationOut` (no row: 404).
    - `list_messages(session, principal, conversation_id, cursor) -> MessagePage`: **decode the cursor first**, then `_EXISTS` (404), then `_MESSAGES` with `after` (nil uuid on page 1) and 51; `citations = row.citations or []`; cursor `(created_at, id)`, the query uses the id.
    - `delete_conversation(session, principal, conversation_id) -> None`: `_DELETE`; no row: 404; `await session.commit()`.
    - `send_feedback(session, principal, redactor: RegexRedactor, cell_id: str, message_id, body: FeedbackIn) -> None`: empty or null comment -> null, else `(await asyncio.to_thread(redactor.redact, c)).redacted_text` before any query; on exception `log.warning("redaction_failed", error_type=...)` and `ApiError(503, "GUARD_ERROR", "The text could not be checked.")`; `_FEEDBACK_TARGET` (none: 404); `_UPSERT` with `id = to_uuid(new_id(cell_id))`; commit.
    - Every 404 is `ApiError(404, "NOT_FOUND", "Not found.")`, never `HTTPException`. Commit in these functions, never in dependency exit. (c2-c7)
15. `B/src/api/me.py` (new): `router = APIRouter(prefix="/v1", route_class=ChatRoute, responses=error_responses(401, 421, 429, 503))` (`ChatRoute` from `src.api.chat`); model `Me(user_id, tenant_id, display_name: str | None, role: str, tier: int, jurisdictions: list[str])`; `get_me` (`operation_id="get_me"`) depends on `get_principal` and `get_principal_session`. (c1)
16. `B/src/api/conversations.py` (new): same router form; `operation_id` `list_conversations`, `get_conversation`, `list_messages`, `delete_conversation`, `send_feedback`; each depends on `get_principal` and `get_principal_session` and only calls `src.conversations`. `cursor: str | None = Query(default=None, max_length=CURSOR_MAX)`; path ids `uuid.UUID`. `list_messages`: `response_model_exclude_unset=True`. 204 routes: `status_code=204, response_class=Response`, `-> None`. Extra `responses`: 422 on list; 404, 422 on the id routes; 404, 413, 422 on feedback. Feedback passes `request.app.state.redactor` and `request.app.state.settings.home_cell`. (c2-c7)
17. `B/src/main.py:167-171`: import and `include_router` both new routers, in `create_app` as the others.
18. `B/src/chat_pipeline/store.py` (text in `R/pipeline.md` "Answer"):
    - `_HAS_CONVERSATION` (:49) adds `AND deleted_at IS NULL`.
    - `_STATUS` (:81-84) joins `conversations c ON c.tenant_id = e.tenant_id AND c.id = CAST(e.data ->> 'conversation_id' AS uuid)` and needs `c.deleted_at IS NULL` (covers same-key replay and GET events; `resume` is its only caller).
    - New `_TOUCH` (`UPDATE conversations SET updated_at = now() WHERE tenant_id = :t AND id = :c`), run in `save` after the two inserts, inside `if turn.question is not None:`.
    - `_MESSAGE` adds column `steps`, `CAST(:steps AS jsonb)`; user dict `"steps": None`, assistant `json.dumps(packed.steps)`.
    - `Packed.steps` **property** (status entries with `state != "start"`); not a fourth tuple field.
    - Delete the two stale comments at :56-57; `seq0_status` docstring adds "or its conversation is deleted".
    - `pipeline.py` unchanged. Callers checked: `seq0_status` <- `pipeline.resume`; `pack` <- `save`, `test_turn_stream.py`. (c3, c5)
19. `W/docs/repo-layout.md`: rows for `backend/src/api/me.py`, `api/conversations.py` and `backend/src/conversations.py` (E2-T17).

## Also touched
Edits 5-10 (pins) and 19. No change: `config.py`, `.env.example`, `.env.integration`, compose files, `conftest.py`, workflows, `tests/ci`, `db/rls.py`, `errors.py`, `api/chat.py`, `poetry.lock`, `test_entrypoint.py:190`, `test_rls_roles.py`, the positional `INSERT INTO users VALUES` in `test_principal.py:208,222` (new column is last and nullable).
Same-file risk: E2-T12 and E2-T13 do not run beside this ticket. After a merge of master check the head again; a second `0009` makes two heads.

## Commands to prove it
Each runs as `python3 /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T17 -- <cmd>`; on exit 3 run the same command again.

1. `sh -c 'cd backend && poetry install --with dev'`
2. `sh -c 'cd backend && poetry run pytest tests/unit/test_conversation_schemas.py tests/chat_pipeline tests/unit/test_chat_route.py tests/unit/test_import_rules.py -q'`
3. `make test-unit`
4. `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`
5. `python3 -m unittest discover -s tests/ci -p "test_*.py"`
6. `sh -c '! grep -nE "35432|39092|38000|36379|38100|45432|49092|48000|46379|48100" tests/compose/check_compose.sh'`
7. `sh -c 'cd backend && set -a && . ../.env.integration && set +a && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py && cd .. && bash scripts/check_no_litellm.sh'`
8. After the commit: `sh -c 'cd backend && poetry run pytest -m "not integration" --cov --cov-fail-under=0 --cov-report=xml -q && poetry run diff-cover coverage.xml --compare-branch=origin/master --fail-under=90'`
9. `... run E2-T17 --slot integration -- make test-integration` (runs `test_conversations.py`, `test_chat.py`, `test_migrations.py`, `test_v3_schema.py`, `test_leak_matrix.py`)
10. `... run E2-T17 --slot compose -- bash tests/compose/check_compose.sh`

If local Docker does not answer, take 9 and 10 from the PR checks (`backend-gate`, `compose-gate`). Do not restart, quit or reset Docker, and stop no process this ticket did not start. After the PR, wait for every gate (D14). `check_image.sh` runs in no workflow and is red on master; only its head pin changes.

## Out of scope
OpenAPI file and typed client (E3-T2), UI (E3-T10), erasure and retention delete (E4-T11), admin routes, message row deletion, purge of the Valkey stream or answer cache on delete, feedback dedupe, `CREATE INDEX CONCURRENTLY`, backfill of `created_at`, error bodies on the chat routes, arch text edits.

## Decisions
- Research decisions 1-18 are planned as written. Messages sort by `id` alone (both rows of a turn share `created_at`); index `(tenant_id, conversation_id, id)` (D19 first form); list index accepted.
- All chat changes are in `store.py`; the ticket names `pipeline.py`, which needs none.
- A deleted conversation is also 404 for a same-key replay and for GET events (else the answer text returns after a delete). A delete during a turn: rows are written and stay hidden.
- `GUARD_ERROR` on feedback is 503, not retryable (ASSUMPTION: 06 6.1 names no status). The ticket's fail-closed rule wins over `CLAUDE.md` "redaction failures never fail a request".
- Page sizes, comment and cursor lengths are contract constants, not settings. `citations` is `[]` on a user row (ASSUMPTION). Ports 13xxx/14xxx: 15432 is used by `.env.integration`, 20000-29999 by ticket slots.
- Beyond the ticket's seven named tests: `test_message_pages`, `test_query_plans`, `test_packed_steps`, `test_delete_during_turn`, the migration roundtrip (D19 and the planning done-when).
- Executor follow-up for sage, not this PR: 05 5.3 (columns, indexes), 06 6.1 (`steps`, `INVALID_REQUEST`, status of `GUARD_ERROR`).

### PR text
`ship.py` writes a fixed PR body, so the executor puts this in the commit message and posts it with `gh pr comment <url> --repo Keshav0375/FinAdvisor --body "..."` once the PR exists:

> Migration 0009 (expand only). Run migrate before the new api: the new image fails on 0008.
> - An image rollback needs no `alembic downgrade` for 0009: the previous image runs on this schema. But the old image ignores `deleted_at` in chat, so after a rollback a deleted conversation accepts new turns again and its turns replay.
> - A downgrade of 0009 loses `deleted_at` (deleted conversations show again), `messages.steps`, `messages.created_at` and `users.display_name`. Conversation, message and feedback rows stay.
> - A rollback past E2-T8 still needs `alembic downgrade 0007`, which also undoes 0009, with the losses above.
> - Compose check host ports moved under 32768 (13xxx and 14xxx).
