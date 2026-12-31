# E2-T17 How are the six routes built in the HTTP layer, how are they tested, and which guards and pins break?

Paths without a prefix are in the worktree `context/.runtime/sde/worktrees/E2-T17/`.
`probe.out` and `probe2.out` are in `E2-T17/research/probe/routes/`. Both ran with the locked
packages: fastapi 0.168.1, starlette 1.11.2, pydantic 2.13.4, sqlalchemy 2.0.49 (probe.out:3-9).

## Answer

1. **Errors.** Reuse `ChatRoute` as it is, by import from `src.api.chat`. It gives every case in the
   envelope. Its only user today is `router` in `api/chat.py:55` (`api/edge.py:115` names it in a
   comment). No move is needed.

| Case | Result |
|---|---|
| no token (GET, DELETE, or a POST with decodable JSON, valid or not) | 401 `UNAUTHENTICATED`, before any 422 |
| broken JSON, also with no token | 422 `INVALID_REQUEST` (before 401) |
| bad path UUID, unknown field, score 0, 2,001 characters, cursor over `max_length` | 422 `INVALID_REQUEST` |
| lone surrogate | 422 (pydantic refuses it by itself) |
| NUL in the comment | 422 only with our own validator; pydantic accepts NUL |
| no content type, `text/plain`, array, empty or non-UTF-8 body | 422 |
| body over 16 KB | 413 `INPUT_TOO_LONG` (edge) |
| database error | 503 `UNAVAILABLE`, retryable true |
| redactor error | `GUARD_ERROR`. 6.1 gives it **no HTTP status**; use 503, retryable false (decision 1) |

   Order: edge (429 fuse, 413) -> JSON parse (422) -> `get_principal` (401, 421, 503) -> field,
   path and query validation (422) -> handler (cursor 422, 404).

2. **Session.** `get_principal_session` never commits; the handler (or the service it calls) must.
   Its exit code runs **after** the response is sent (default dependency scope). So commit before
   return: a failed commit then gives 503, never 204. A commit in dependency exit code would send
   204 first. `after_begin` fires again on a second transaction and sets the principal again.

3. **OpenAPI.** Bearer scheme: nothing to write, `HTTPBearer` inside `get_principal` adds it.
   Errors: add `ErrorBody`/`ErrorEnvelope` to `api/envelope.py` and pass `responses=` on the
   router; a 422 entry replaces FastAPI's `HTTPValidationError`. `operation_id=` on each decorator.
   204: `status_code=204` with `-> None` (add `response_class=Response` to drop the empty
   `content-type: application/json`).

4. **Strict score.** `Literal[-1, 1]` alone accepts `1.0`, `-1.0` and `true` (refuses `"1"`), and
   `Field(strict=True)` cannot be put on a `Literal`. Use
   `Annotated[Literal[-1, 1], BeforeValidator(_whole)]`, `_whole` raising when
   `type(v) is not int`: it refuses all three and keeps `enum: [-1, 1]` in the schema for E3.

5. **Cursor.** base64url of `json [timestamp ISO, uuid]`, one codec for both lists (`updated_at, id`
   and `created_at, id`). The code under "For the plan" gave 422 for 23 bad forms and no escape in
   20,000 random inputs; one extra form (NUL after the date) is accepted as a normal date, which is
   harmless.

6. **Redactor.** `(await asyncio.to_thread(request.app.state.redactor.redact, c)).redacted_text`.
   2,000 characters can become 4,861; `feedback.comment` is `text` with no length check, so store it
   whole. Null or empty comment: do not call, store null. The redactor logs only a count.

7. **SQL place.** One new module `backend/src/conversations.py` (request and response models, cursor,
   SQL, commit). The `display_name` query goes into `auth/principal.py`, which owns the `users` query.
   Routers only call them.

8. **/v1/me.** `user_id, tenant_id, role, tier, jurisdictions` from `Principal` (they come from the
   `users` row, cached up to 60 s; `tenant_id` equals the claim the row was looked up with).
   `display_name` is read on each request, **with `WHERE tenant_id AND id`**: for an admin the
   policy shows every user of the tenant.

9. **Pins.** Only `ADDED_INTEGRATION` (add `"integration/test_conversations.py": 6`) and
   `check_compose.sh`. No test pins a route list, an OpenAPI document or a doc list. No new setting.
   The compose ports are used in that one file; new sets `13xxx` and `14xxx`.

## Evidence

### Errors
- `backend/src/api/chat.py:40-50`: auth errors re-raised; `ApiError` -> envelope;
  `(RequestValidationError, HTTPException)` -> 422; `Exception` -> 503, logs `error_type` only.
- `backend/src/main.py:47-51,176-180`: 401 envelope with `WWW-Authenticate: Bearer`, 421, 503.
- `.venv/.../fastapi/routing.py:496-511` JSON error raised while the body is read;
  `:535-548` dependencies solved before `if not errors`.
- probe.out:168-188 (no token), :190-245 (signed in; NUL, surrogate, 2000/2001, DB error, 503).
- probe.out:54-56: without a validator `'a\x00b'` is accepted and `\ud800` refused.
- `context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md:23`: "`GUARD_ERROR` (Presidio
  failed, fail closed), `UNAVAILABLE` 503": no number for `GUARD_ERROR`. Same in
  `12-ai-system.md:35,212`, `08-security-and-privacy.md:211`.

### Session
- `backend/src/auth/principal.py:155-161`: "The caller commits; closing rolls back the rest."
- `.venv/.../fastapi/routing.py:161-166`: `await response(...)` is inside `request_stack`;
  `fastapi/dependencies/utils.py:788-790`: only `scope="function"` uses the inner stack.
- probe.out:107 `commit ok -> 204 ['open','commit','handler returns','response.start 204',
  'body','close']`; :110 commit fails in handler -> 503; :166 commit in exit code fails -> **204**.
- probe.out:105 `['SELECT set_config','SELECT 1','SELECT set_config','SELECT 2']`;
  `backend/tests/integration/test_principal.py:92-95,154` proves the same on Postgres.

### OpenAPI, score, response shape
- `principal.py:26,111` `_bearer = HTTPBearer(auto_error=False)`; probe.out:259-277.
- `api/envelope.py:9-22` has only `error_response`, no model.
- probe.out:11-52 score table; probe2.out:1-10 the `BeforeValidator` form and its schema.
- probe.out:247-253: a `list[Status]` response adds `facts: null` and every `StatusFacts` field;
  with `response_model_exclude_unset=True` it equals the stored payload.
- `backend/src/chat_pipeline/sse_schema.py:38-70` `StatusFacts`, `Status`, `Citation`
  (`extra="forbid"`); `pipeline.py:238` events are dumped with `exclude_unset=True`.

### Cursor, redactor
- probe.out:60-86 cursor cases (`OverflowError` for year 1 / 9999 with an offset,
  `AttributeError` for an int id, `RecursionError` for deep nesting); :88-102 redactor sizes, at
  most 6.5 ms.
- `pipeline.py:431-432` `redaction = await asyncio.to_thread(deps.redactor.redact, ...)`;
  `pii/__init__.py:7-9` `RegexRedactor`; `pii/fallback.py:44-48` logs `findings_count` only;
  `backend/migrations/versions/0002_v3_schema.py:281` `comment     text,`.
- `pipeline.py:293-295` question id before answer id; `ids.py:32-41` ids rise inside one process;
  `store.py:316-351` both rows in one transaction, so `DEFAULT now()` is equal and `id` breaks
  the tie. Rows older than the migration all get one `created_at` and sort by `id`.

### /v1/me
- `principal.py:41-49,120-125` `Principal` and the cache; `config.py:165`
  `PRINCIPAL_CACHE_TTL_S` default 60.0.
- `0003_roles_rls.py:181-185`: `users_select_app` = own tenant AND (`app.role = 'admin'` OR
  `id = app.user_id`).

### Ports
- Grep of `35432|36379|38000|38100|39092|45432|46379|48000|48100|49092` over the worktree (lock
  excluded): only `tests/compose/check_compose.sh:42-46,153-154,158-162,166`.
- Ports in use elsewhere: `.env.example:43-47` 5432, 9092, 8000, 6379, 8100; `.env.integration:25-29`
  **15432**, 29092, 18000, 16379, 18100; `tests/kong/check_kong.sh:25` 28100;
  `check_langfuse_tracer.sh:16` 28110; `.github/workflows/ci-backend.yml:145,167,177` 5432, 9092,
  6379; `tests/docker` (`backend/tests/docker/check_image.sh:118`) a random port;
  `docker-compose.yml:111-113` 19092, 29093 inside the network.
- `factory/sde/scripts/worktree.py:62-72,114`: ticket ports are 20000-29999 (E2-T17: 22170+).
- `tests/ci/*` has no grep hit for these ports or for `check_compose`.
- So the follow-up's example "15432 and 25432" collides: 15432 is the integration Postgres port and
  25432 lies in the factory range.

## For the plan

### Files
| File | Change |
|---|---|
| `backend/src/api/me.py` (new) | `router = APIRouter(prefix="/v1", route_class=ChatRoute, responses=...)`, `Me` model |
| `backend/src/api/conversations.py` (new) | same router form, five routes |
| `backend/src/conversations.py` (new) | models, cursor, SQL and feedback flow (SQL text: the other part) |
| `backend/src/auth/principal.py` | `display_name(session, principal) -> str \| None` |
| `backend/src/api/envelope.py` | `ErrorBody`, `ErrorEnvelope` |
| `backend/src/main.py:167-171` | import and include both routers |
| `backend/tests/unit/test_conversation_schemas.py`, `tests/integration/test_conversations.py` | new |
| `backend/tests/test_service_gate.py:62` | add the entry, value 6 (parametrized items count one each) |
| `docs/repo-layout.md:8-13` | rows for the three new modules (not test-pinned) |
| `tests/compose/check_compose.sh` | ports; head pin at :152,:155 |

Not changed: `config.py`, `.env.example`, `errors.py`, `api/chat.py`.

Head pins owned by the migration part: `tests/test_migrations.py:36` `HEAD = "0008"`,
`tests/compose/check_compose.sh:152,155`, `tests/docker/check_image.sh:139-140`. A new test in
`test_migrations.py` (or a query-plan test for D19) also moves a count
(`test_service_gate.py:33,39-63`; the total at :66 is computed, not a literal).

### Names
`operation_id`: `get_me`, `list_conversations`, `get_conversation`, `list_messages`,
`delete_conversation`, `send_feedback`.
Error entries: router level 401, 421, 429, 503; add 404 and 422 where there is an id or cursor, and
413 on feedback. `list_messages` needs `response_model_exclude_unset=True`; declare every response
field without a default, else it is dropped from the output.

```python
def encode_cursor(at: datetime, row_id: uuid.UUID) -> str:
    raw = json.dumps([at.isoformat(), str(row_id)])
    return base64.urlsafe_b64encode(raw.encode()).decode()

def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        at_text, id_text = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        at = datetime.fromisoformat(at_text)
        if at.tzinfo is None:
            raise ValueError("naive")
        return at.astimezone(UTC), uuid.UUID(id_text)
    except (ValueError, TypeError, AttributeError, OverflowError, RecursionError) as exc:
        raise ApiError(422, "INVALID_REQUEST", "The request is not valid.") from exc
```
Query: `cursor: str | None = Query(default=None, max_length=200)` (a real cursor is 104).

`FeedbackIn`: `ConfigDict(extra="forbid", hide_input_in_errors=True)`; `score` as in answer 4;
`comment: str | None = Field(default=None, max_length=2000)` with the validator of
`pipeline.py:102-108` (`value.encode()`, refuse `"\0"`).

Feedback order: redact (no transaction open yet) -> select the message (assistant, visible,
conversation not deleted; else 404) -> upsert -> commit. On a redactor exception:
`log.warning("redaction_failed", error_type=...)`, then
`raise ApiError(503, "GUARD_ERROR", "The text could not be checked.") from exc`.

### Traps
- Raise `ApiError(404, "NOT_FOUND", "Not found.")` (`pipeline.py:326`), never `HTTPException(404)`:
  `ChatRoute` turns every `HTTPException` into 422 (`chat.py:44-45`).
- Test `cursor is not None`, not truthiness: `?cursor=` must be 422, not page one.
- A unit app without `app.state.db` answers **503 instead of 422**, because
  `get_principal_session` runs before validation errors are raised (probe2.out:11-18). Set
  `app.state.db = FakeDb()`.
- Feedback for a hidden message fails the RLS `WITH CHECK` (`0003_roles_rls.py:44-48,212-215`) and
  would be a 503: select first.
- The seeded world already has, per tenant, one conversation, one **user** message (content `q`)
  and one feedback row on it (`rls_support.py:152-161,175-183`; `test_v3_schema.py:482-509`).
- A conversation can have no message at all (`store.py:277-279` creates it before the guard;
  `store.py:317` writes rows only when there is a question): `title` stays nullable.
- For the pipeline part: a repeated Idempotency-Key skips the conversation check and resumes
  (`store.py:267-281`, `pipeline.py:303-304`), and `GET /v1/chat/{turn_id}/events` does not look at
  the conversation (`pipeline.py:320-335`).

### Test plan
Unit, `test_validation_and_cursor`: `build_app()` and `client_of`
(`tests/unit/test_chat_route.py:35-45`), `check_error` (:48-54), plus `app.state.db = FakeDb()`
(`tests/chat_pipeline/support.py:116`). Cases: score 0, `"1"`, `1.0`, `true`, unknown field, 2,001
characters, NUL, surrogate, bad and empty cursor; cursor round trip.

Integration file: `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`;
fixtures `world`, `conn` (`tests/integration/conftest.py:79`), `valkey` (:84), and
`from tests.integration.test_chat import seed  # noqa: F401` (:203). From `test_chat.py` import
`running` (:297), `Model` (:92), `frames`/`of`/`one`/`error_of` (:116-149), `principal_of` (:210),
`capture_logs` (:369); switch caller with `run.who[0] = ...` (:835). Never import a `test_*` name.

| Criterion | Test | Set up and check |
|---|---|---|
| me | `test_me` | `running(..., env=cognito.ENV)`, `run.app.dependency_overrides.clear()`, `run.app.state.auth.verifier.jwks.client.fetch_data = FakeJwks([KEY]).fetch` (`test_principal.py:49-51,73`; `helpers/cognito.py:19,36,40,57,73`); set `idp_sub` as `test_principal.py:105-112`. Token says `custom:role=admin`, row says `advisor`. A second case: caller row `admin`, another user with a name, still the own name. `display_name` null then set. No token: 401. Set rows before the first call, or `PRINCIPAL_CACHE_TTL_S=0` |
| pages | `test_list_pages` | a new user (`_row("users", world.a)`, `_insert`, `test_v3_schema.py:373,391`) with 25 conversations with explicit `updated_at`, two equal at the page border; 20 then 5, `next_cursor` null |
| after a turn | `test_messages_after_turn` | `run.post("k")`; items are user then assistant; id = `meta.message_id`; `citations == of(events, "citation")`; `steps` = `status` events with `state != "start"`, `facts.sources` popped (as `test_chat.py:814-815`) |
| other user | `test_other_user_404` | colleague's conversation with an `assistant` message (pattern `test_chat.py:727-731`), and `principal_of(world.b)`; get, messages, delete, feedback are 404; rows and `deleted_at` unchanged; not listed |
| delete | `test_soft_delete` | a chat turn, then 204; list omits; get, messages, feedback, `POST /v1/chat` with the id, second delete are 404; message count unchanged |
| feedback | `test_feedback_upsert` | 1 then -1 with a phone number in the comment: one row, -1, `[PHONE_REDACTED]`, `feedback_score` -1. Then `monkeypatch.setattr(run.app.state.redactor, "redact", boom)` on a second answer: 503 `GUARD_ERROR`, no row, marker not in logs |

Limits: `RATE_LIMIT_USER_PER_MIN` (default 6, `config.py:204`) counts only `POST /v1/chat`; these
tests post at most twice and tenant ids are random, so no env is needed. A client `X-Request-Id` is
kept only if it is a canonical UUID (`api/edge.py:29-36`); the tests need none. The fuse for other
routes is 1,200 a minute (`config.py:210`).

### Ports
Replace in `check_compose.sh`:

| Key | first project | second project |
|---|---|---|
| POSTGRES_HOST_PORT | 13432 | 14432 |
| KAFKA_HOST_PORT | 13092 | 14092 |
| API_HOST_PORT (also the `curl` lines) | 13000 | 14000 |
| VALKEY_HOST_PORT | 13379 | 14379 |
| KONG_LLM_HOST_PORT | 13100 | 14100 |

No grep hit for any of the ten numbers in the worktree; all are under 32768 and outside 20000-29999.

## Decisions
1. `GUARD_ERROR` on the feedback route is HTTP 503 with `retryable: false` (ASSUMPTION: 6.1 names no
   status; 07 7 says "fix and redeploy", and E2-T11 sends it as not retryable).
2. Reuse `ChatRoute` by import; no move, no rename.
3. Page sizes 20 and 50, comment 2,000 and cursor 200 are constants of the contract, not `Settings`
   keys, like the header bounds at `chat.py:70`.
4. Messages sort by `(created_at, id)`, so one cursor codec serves both lists.
5. A null or empty comment is stored as null, and a later feedback overwrites the comment.
6. `citations` is `[]` for a user row (ASSUMPTION).
7. Compose ports: the `13xxx` and `14xxx` sets.

## Unverified
- No Postgres or Docker run: the SQL, RLS behaviour of the new queries and the upsert are from the
  code and policies only. The session order was measured with a stand-in session.
- No real Cognito token.
- `openapi-typescript` on this schema was not run (E3-T2). The chat routes still declare no error
  bodies (`chat.py:66,77`); that is not part of this ticket.
- Nothing was run on the new compose ports.
- Side effect of the probe: `poetry install --with dev --no-root` created `backend/.venv` in the
  worktree (ignored by `.gitignore:17`). The older shared Poetry environments on this machine still
  hold fastapi 0.136.1; D10 quotes that old version, the lock has 0.168.1.
