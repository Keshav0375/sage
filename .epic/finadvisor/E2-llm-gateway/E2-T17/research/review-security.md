verdict: PASS
sha: ec04a01b138c597d6c45a56a48b73b9213804267

`no-store-missing` is closed. All 6 personal-data routes, and every other `/v1/` answer produced, carry exactly one `Cache-Control: no-store`. The fix opens no leak in the configuration the repo ships.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/api/chat.py:61 (not in this diff) | The stream sends `no-cache`, not `no-store`. This is E2-T11's decision (tickets/E2-T11-answer-workflow-sse-mapper.md:28: "Headers: `Cache-Control: no-cache`, `X-Accel-Buffering: no`", pinned by tests/unit/test_chat_route.py). It differs from arch 17.10 (17-frontend.md:194, "`/v1/*` \| `no-store` from the api"). 06 names no cache header. | `no-cache` lets a browser store the body and only forces revalidation. `GET /v1/chat/{turn_id}/events` returns answer text, so it can stay on a shared machine's disk. `POST /v1/chat` is normally not cached. Not introduced by E2-T17; no SPA or deployment yet. | Follow-up (E2-T11 text or an E3 ticket): `no-cache, no-store` on the stream, or an exception written into 17.10. |
| note | backend/src/api/edge.py:88 (same test as the older fuse and body-limit line at :111) | `scope["path"].startswith("/v1/")` includes `root_path`. | With `uvicorn --root-path /api`, `GET /v1/conversations` answered 200 with titles and no `Cache-Control` (the fuse and the body limit would be skipped too). Nothing sets a root path: entrypoint.py `run_api`, the Dockerfile CMD and docker-compose.yml have none, and 17.10 and E7-T12 forward `/v1/*` unprefixed. | None for this ticket. If a prefix is ever deployed, test the route path, not the full path. |

## New evidence (ec04a01)

Probe: the real app without lifespan, fake database, fake redactor, `get_principal` overridden where needed, run from the session scratchpad (`sec-probe-t17/probe.py`, `stream.py`). "n x" is the number of `Cache-Control` headers.

| status | route / case | Cache-Control |
|---|---|---|
| 200 | GET /v1/me, /v1/conversations, /v1/conversations/{id}, .../{id}/messages | 1x `no-store` |
| 204 | DELETE /v1/conversations/{id}; POST /v1/messages/{id}/feedback | 1x `no-store` |
| 307 | GET /v1/conversations/ (redirect to the path without slash) | 1x `no-store` |
| 401 | GET /v1/me, list, one, messages; POST /v1/chat; real `get_principal` with no token | 1x `no-store` |
| 404 | hidden row: GET one, GET messages, DELETE, POST feedback; unknown path /v1/nope | 1x `no-store` |
| 405 | PUT, PATCH, HEAD, OPTIONS /v1/conversations | 1x `no-store` |
| 413 | POST feedback with a 24 kB body | 1x `no-store` |
| 421 | GET /v1/me, list, one, messages; POST /v1/chat | 1x `no-store` |
| 422 | bad cursor; non-uuid id; POST /v1/chat `{}` | 1x `no-store` |
| 429 | edge fuse on GET /v1/me; chat limiter on POST /v1/chat | 1x `no-store` |
| 500 | GET /v1/boom, a route ADDED BY THE PROBE that raises. No 500 was produced on a real route: `ChatRoute` turns their errors into 503 | 1x `no-store` |
| 503 | auth not configured, auth unavailable, database broken | 1x `no-store` |
| 200 | /healthz, /openapi.json (not /v1, no personal data) | none |

Not produced: 403 and 409 (no new route returns them).

### Stream (raw ASGI, POST /v1/chat)
`http.response.start` 200 came first, with one `cache-control: no-cache`. Then 18 `http.response.body` messages with `more_body=True` (status, meta, delta, citation, done), then one empty final message. The `send` wrapper passes each message on as it comes and does not buffer. The source of `no-cache` is in the first note above.

### Ways past `startswith("/v1/")` (real uvicorn on 127.0.0.1, raw request lines; "personal" = the body held the marker row)

| request | result |
|---|---|
| GET /v1/conversations | 200, personal, 1x `no-store` |
| GET /%76%31/conversations; GET /v1%2Fconversations | 200, personal, 1x `no-store` (middleware and router see the same decoded path) |
| GET http://evil/v1/conversations (absolute form) | 200, personal, 1x `no-store` |
| GET /v1//conversations; /v1/CONVERSATIONS; /v1/; /v1/conversations;x; /v1/conversations%3Fa | 404, not personal, 1x `no-store` |
| GET //v1/conversations; /V1/conversations; /x/../v1/conversations; /./v1/conversations; /v1; /api/v1/conversations; OPTIONS * | 404, not personal, no header |
| GET %2Fv1%2Fconversations; \v1\conversations; a bad request line | 400 from uvicorn, not personal, no header |
| the same with `--root-path /api` | the 200s are personal with NO header (second note) |

- Mounts: none (`grep "\.mount("` in src: no match). The only routers are probes, chat, me, conversations.
- Outside the edge: the only middleware added is `EdgeMiddleware` (main.py `create_app`). The exception handlers run inside it, and it catches `Exception` itself, so Starlette's outer `ServerErrorMiddleware` does not answer an app error. The edge's own 429, 413 and 500 pass through the wrapper (table above).
- `setdefault` is case-insensitive and adds no second header. The only route that sets its own `Cache-Control` is chat.py:61.
- Websocket and lifespan scopes return before the wrapper; there is no websocket route.

## Checked and fine
- New diff: `git diff 03373ea ec04a01` = edge.py (13 lines added) and three test files. The rest of origin/master...HEAD is unchanged, so the evidence below on routes, RLS, redaction and injection carries over.
- The test changes only add asserts or cases; none is removed or weakened (the 201-character cursor case is replaced by a stronger padded one).
- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` at ec04a01: "3 commits scanned ... no leaks found", exit 0.
- Worktree: `git status --porcelain` empty before and after; HEAD ec04a01.

## Not checked
- Integration tests and live RLS -> no Docker by instruction; the database reviewer covers it.
- The unit tests of this diff, and whether they go red without the fix -> not run; the general reviewer's lens.
- CloudFront and browser cache behaviour -> nothing is deployed.
- pip-audit, npm audit, trivy -> not run: no lock file or Dockerfile in the diff.

## Earlier report (03373ea)

verdict: FAIL no-store-missing
sha: 03373eaa5dc77f638a5fecece755f71d7858b096

No request was found that shows or changes another user's data. No path was found that writes the unredacted comment, as received, to the database, a log, a trace or an error. The one `fix` is an arch control missing on the new personal-data routes.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/api/conversations.py:19, backend/src/api/me.py:14 (one place to fix: backend/src/api/edge.py:95) | The new routes send no `Cache-Control`. Arch 17.10 (17-frontend.md:194): "`/v1/*` \| `no-store` from the api; CloudFront caching off \| personal data". No ticket text found that builds it; E7-T12 point 2 only assumes "the api sends `no-store`". | An advisor on a shared machine reads their conversations; the api does not tell the browser to keep the titles and messages out of its cache, so a later person with that browser profile may find them there. Measured: all 6 routes answer with no `cache-control` (probe, 421 and 204 answers). No SPA or deployment exists yet, so there is no live path today. | In `tracked`, for `/v1/` paths: `MutableHeaders(scope=message).setdefault("Cache-Control", "no-store")` (keeps the stream's `no-cache`), plus one unit assert on a new route. |
| note | backend/src/pii/fallback.py:26-27 (not in this diff) | The regex redactor redacts only part of some values. Probe: comment `4111111111111111 john+tag@x.com` is stored as `411111[PHONE_REDACTED] john+[EMAIL_REDACTED]`. Names and addresses are not matched at all. | A user types a card number without spaces or a plus-address in a feedback comment; 6 card digits and the local part reach `feedback.comment` (readable by that user's RLS scope and `fa_eval` for the eval tenant). Chat messages share this redactor. | Follow-up for the PII ticket (Presidio). Not a change for E2-T17. |
| note | backend/tests/integration/test_conversations.py:129-320 | No HTTP test for no-token on the 5 non-`me` routes, for an admin of the same tenant, or for wrong cell on any new route. The guards exist (table below). | A later route change that drops `get_principal` or adds an admin branch to a policy would not be caught by this file. | Optional: add an admin principal to the `stranger` loop at test_conversations.py:290. |

## Routes

Guards, quoted once:
- G1 no token: `get_principal` raises `AuthenticationError("no bearer token")`, src/auth/principal.py:120, giving 401.
- G2 wrong cell: `raise WrongCellError(...)`, src/auth/principal.py:137, giving 421 before any request session (`get_principal_session` depends on it, :157).
- P-conv (0003_roles_rls.py:39,208; USING): `tenant_id = current_setting('app.tenant_id')::uuid AND user_id = current_setting('app.user_id')::uuid`; WITH CHECK adds `AND tenant_id <> public`.
- P-msg (0003:40-43,209): `tenant_id = current_setting('app.tenant_id')::uuid AND EXISTS (SELECT 1 FROM conversations c WHERE c.tenant_id = messages.tenant_id AND c.id = messages.conversation_id AND c.user_id = current_setting('app.user_id')::uuid)`.
- P-fb (0003:45-48,212-214): USING = P-conv form; WITH CHECK adds not public and `EXISTS (SELECT 1 FROM messages m WHERE m.tenant_id = feedback.tenant_id AND m.id = feedback.message_id)`.
- P-users (0003:182): `tenant_id = ... AND (current_setting('app.role') = 'admin' OR id = current_setting('app.user_id')::uuid)`; `users_lookup` (0004) adds the own-tenant row whose `idp_sub` is the caller's.
- No subject policy has an admin branch. DB-level proof for an admin and another user: tests/integration/test_leak_matrix.py:88 `test_cross_user_read` (role="admin" at :101). Cross tenant: test_leak_matrix.py:56.

"probe" = run by me on the app with a fake database. Named integration tests were read, NOT run (no Docker).

| Route | no token | other user, same tenant | admin, same tenant | other tenant | wrong cell |
|---|---|---|---|---|---|
| GET /v1/me | G1; test_conversations.py::test_me; probe 401 | own row only: `WHERE tenant_id = :t AND id = :u` (principal.py:40) under P-users; no test of another user (the route takes no id) | the same `id = :u`; test_me (colleague name not returned) | P-users tenant match; no test | G2; no test on this route; probe 421 |
| GET /v1/conversations | G1; no test; probe 401 | P-conv on `_LIST` (conversations.py:41); ::test_other_user_404 | P-conv; HTTP no test; leak matrix :88 | P-conv; ::test_other_user_404 (tenant B) | G2; no test; probe 421 |
| GET /v1/conversations/{id} | G1; no test; probe 401 | P-conv on `_ONE` (:46), 404; ::test_other_user_404 | P-conv; HTTP no test; leak matrix :88 | P-conv; ::test_other_user_404 | G2; no test; probe 421 |
| GET .../{id}/messages | G1; no test; probe 401 | P-conv on `_EXISTS` (:47), P-msg and P-fb on `_MESSAGES` (:51), 404; ::test_other_user_404 | same; HTTP no test; leak matrix :88 | same; ::test_other_user_404 | G2; no test; probe 421 |
| DELETE /v1/conversations/{id} | G1; no test; probe 401 | P-conv on `_DELETE` (:59), no row, 404; ::test_other_user_404 (`deleted_at` stays null) | P-conv; HTTP no test; leak matrix :107 covers writes | P-conv; ::test_other_user_404 | G2; no test; probe 421 |
| POST /v1/messages/{id}/feedback | G1; no test; probe 401 | P-msg and P-conv on `_FEEDBACK_TARGET` (:63), 404; P-fb on `_UPSERT`; `user_id` = principal; ::test_other_user_404 (row count unchanged) | same; HTTP no test | same; ::test_other_user_404 | G2; no test; probe 421 |

## Feedback comment, request to row

| Step | What happens to the comment | Evidence |
|---|---|---|
| edge | body over 16,384 bytes is 413 before parsing; the access line has method, path, status, ids, no body | edge.py; probe 413, sql none |
| parse and 422 | ChatRoute replaces FastAPI's 422 with a fixed message; `hide_input_in_errors=True`; the validation error is not logged | api/chat.py `ChatRoute`; probe: NUL, list comment, bad UTF-8, truncated JSON, unknown key with a surrogate: all 422, marker not in response or logs, no SQL |
| redact | `asyncio.to_thread(redactor.redact)` before the first query; `Finding.original` stays in memory; the log line has only `findings_count` | conversations.py:207 onward; fallback.py |
| redactor error | `log.warning("redaction_failed", error_type=...)`, 503 `GUARD_ERROR`, nothing stored, no SQL | read; ::test_feedback_upsert (not run) |
| SQL | only the redacted value is a bound parameter | probe: `'ring [PHONE_REDACTED] [EMAIL_REDACTED] [SSN_REDACTED]'` |
| database error | ChatRoute logs `request_failed` with `error_type` only; fixed 503; engine has `hide_parameters=True`, `echo=False` (db/session.py) | probe2: `DBAPIError` carrying a marker in its text on upsert, `RuntimeError` on target query and on commit: no marker in response or log |
| traced request | these routes start no span; no OpenTelemetry instrumentor in src or pyproject; FastAPI telemetry off (main.py `create_app`) | grep |

Answer: never stored or logged as received. It is stored partly unredacted only for patterns the redactor misses (note above).

## Hostile inputs (probe, app with fake database)

| Input | Result |
|---|---|
| forged cursor with a chosen id and future time, list and messages | 200; the query stays scoped to `t` and RLS, the cursor only sets a position |
| 140-deep cursor, non-ASCII cursor, year-9999 offset overflow cursor | 422, no SQL |
| 24 kB body | 413 |
| deep JSON array (16 kB), deep JSON inside `comment`, 5,000-digit `score` | 422 |
| NUL, lone surrogate key, bad UTF-8, list as comment, truncated JSON, form bytes, `user_id` in body | 422 |
| lone surrogate comment, `score` 1.0/true/"1", 2,001 chars, non-uuid id | 422 (tests/unit/test_conversation_schemas.py, read; not re-run) |
| redactor regex on 2,000 hostile characters | 0.008 s at most |

## Checked and fine
- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` (8.30.1) in the worktree: "2 commits scanned ... no leaks found", exit 0.
- Identity spoofing: tenant and user come only from `Principal`; a `user_id` body field is 422 (probe); the cursor carries no scope.
- Injection: all SQL is constant `text()` with bound parameters (conversations.py:34-72, store.py).
- Wrong cell and no token on all 6 routes: 421 and 401, 0 database sessions opened (probe2).
- Soft delete: `_HAS_CONVERSATION` (store.py:49) and `_STATUS` (store.py:85) exclude deleted; `_STATUS` joins under RLS; `_ONE`, `_EXISTS`, `_LIST`, `_DELETE`, `_FEEDBACK_TARGET` all filter `deleted_at IS NULL`. Stream and cache purge are out of scope by the plan.
- `steps`: built from the stored entries, which already drop `facts.sources`; the other facts are counts and booleans (sse_schema.py:38-45).
- Migration 0009: no grant or policy change; new columns are under the existing table policies.
- Unbounded use: 2,000-char comment, 16 kB body, page sizes 20 and 50, the api fuse covers `/v1/` routes; one feedback row per user and message; no model call.
- Exposure and outbound: no new port, host or HTTP client; compose check ports only moved.
- Worktree: `git status --porcelain` empty before and after; sha as above. Probe folder moved to ~/.Trash.

## Not checked
- Integration tests and live RLS -> no Docker by instruction; the database reviewer covers it.
- pip-audit, npm audit, trivy -> not run: no lock file or Dockerfile in the diff.
- Full unit suite and test_conversation_schemas.py -> not run; general reviewer's lens.
