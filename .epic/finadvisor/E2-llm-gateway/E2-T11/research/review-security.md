verdict: PASS
sha: 1622d86b08928ace29048b39b1056befc4c14bb1

No blocker and no fix. Three notes. Base origin/master c6484e5. Paths are under backend/src/.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | main.py:204 (request_logging_middleware, unchanged; api/chat.py:74 adds the first path parameter) | the access log writes the raw path, also when the route answers 422 | a signed-in or anonymous user sends `GET /v1/chat/<any text>/events` and that text lands in the JSON log (seen: `"path": "/v1/chat/MKQUESTION/events", "status": 422`). Only the sender's own text | log the route template, or replace a non-uuid segment |
| note | chat_pipeline/pipeline.py:613 (source: observability/logging.py:44, unchanged) | the client's `X-Request-Id` is taken as is, and chat turns now store it in `llm_ledger.request_id` (text, no length limit) | a user sends `X-Request-Id: <up to the server header limit of text>` and it is written to every log line of the turn and to its ledger rows. Only the sender's own text; no route reads the ledger. Code reading, not requested | accept a uuid (or `[A-Za-z0-9._:-]{1,128}`), else make one |
| note | api/chat.py:63 | with broken JSON and no token the answer is 422, not 401 (FastAPI parses the body before the auth dependency) | anonymous caller sends `{MKQUESTION` with no token and gets the fixed 422 `INVALID_REQUEST`; no data, no row, no input echoed | none needed now; the body cap is E2-T16 |

## Probes (sde:review-security)
| Probe | Result |
|---|---|
| Secrets | `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` (8.30.1): 13 commits, no leaks. The compose and .env.example diff adds no key or password |
| Secret in output | pass: the diff adds no log, error or URL with a key; engine keeps hide_parameters=True (db/session.py); errors are logged by class name |
| Identity spoofing | pass: `tenant_id` in the body gives 422; `?tenant_id=&user_id=`, `X-FA-Tenant-Id`, `X-User-Id` on a stranger's resume give 404. `as_of` from the body is in the API contract |
| Authorization | pass: see "Checked and fine" |
| Text leak | pass: markers below; only the two notes (path, request id) |
| Injection | pass: all new SQL is bound; the Valkey key is principal tenant plus a typed UUID; `Last-Event-ID` is reduced to at most 9 digits; SSE data is one `json.dumps` line |
| Outbound requests | pass: no new host; Kong base URL from settings; `trust_env=False` unchanged |
| Unbounded use | pass for this ticket: turn deadline, 2 s limits on save, cache put and settle, top_up before the retry. Request limits E2-T14, body cap E2-T16, budget E2-T13 |
| Exposure | pass: two routes under /v1, both behind get_principal; no new port; openapi_url off outside local is owned by E3-T2 |
| CI trust | not applicable: no workflow change |
| Dependencies | pass: CI commands (poetry 2.1.2, export plugin 1.10.2, pip-audit 2.10.1, `--strict`, the two existing ignores): "No known vulnerabilities found". fastapi 0.168.1, starlette 1.11.2, sse-starlette gone. npm: not applicable |
| Images | not applicable: no Dockerfile change; trivy not run |

## Checked and fine
Probe tests ran on a `git archive` copy, own stack (ports 47210-47214, uvicorn on 47215), fake retriever/reranker/budget, scripted model.

- No token, real auth dependency: POST (with and without key, garbage bearer) and GET give 401; no new row. Wrong cell: POST and GET give 421 (dependency forced to raise WrongCellError).
- Same-tenant colleague, same colleague with role admin, other tenant, other tenant with the owner's user id: resume of the owner's turn and of an unknown turn_id both 404 with equal bodies (apart from request_id); POST with the owner's conversation_id and with an unknown one both 404 with equal bodies; no new row, 0 model calls.
- Owner's Idempotency-Key reused by a colleague and by another tenant: a new turn and a new conversation each, nothing of the owner's turn. The colleague was served by the tenant answer cache (arch 12.6, same tier and jurisdictions); the other tenant got its own policy refusal.
- Owner check before Valkey: the only resume path is pipeline.py:321-323 (seq0_status under RLS, then 404) before read_turn at :324; a repeated-key POST goes through the same function (:301). RLS on turn_events and conversations is tenant AND user_id (migrations/0003).
- Valkey keys: `fa:turn:` and `fa:ac:` only; every key of the flushed run held a tenant id of a principal. Code: turn_stream.py:86, pipeline.py:348, :493, :787 use principal.tenant_id.
- Markers in question, passage, dropped sentence, model answer and exception message, forced into: redactor, budget reserve/settle, guard, retriever, reranker, embedder, verifier, transport, non-JSON model bytes, schema-breaking answer, lone surrogate in the answer, Kong 500 body, store context/source_meta/save/open_turn/replay/seq0_status, cache get/put, corrupt cache entry, corrupt stream entry. No marker in the JSON logs, asyncio or uvicorn output (no "never retrieved", no traceback), including a real uvicorn server with client disconnects on POST and resume and a turn ended by its deadline. The one marker hit was my own path probe (note 1).
- No marker in `status` facts, outbox payload or seq 0 data of a partial turn.
- 413 (ASCII and multibyte), 422 (extra field, NUL, surrogate, raw bytes, broken JSON, wrong types, deep nesting, huge int, text/plain, empty), 409, 404, 503: fixed bodies, no marker, and no new row for the 413/422/409/404 set.
- Idempotency-Key 0, 256, with space, non-ASCII, missing: 422. 255: accepted. A raw header holding NUL: uvicorn 400.
- Last-Event-ID `$`, `-1`, `*`, `0-0`, 100,000 digits, 10 digits, spaces, tab, `+`, non-ASCII: 200, treated as 0 (or stripped to a number), never passed to Valkey raw.
- Redactor on user input (new exposure): worst of 14 adversarial 16 KB inputs took 0.5 s, off the event loop. No finding.
- request_hash is an unsalted SHA-256 of the unredacted body (pipeline.py:298): the ticket asks for the body hash; no route returns it. No finding.
- Worktree `git status --porcelain` empty; my containers, volumes and image removed.

## Not checked
- Live Kong, OpenAI, Cognito token verification with a real or signed token: no accounts; other principals were injected by dependency override. UNVERIFIED beyond the no-token and garbage-token cases.
- A real PostgreSQL error raised during save with content bound to it: the save failure was forced in the store method (code logs the class only).
- Valkey stopped mid-turn: not probed by me (the diff has test_valkey_stopped; I did not run it).
- The diff's own test suite: only the foreign-owner tests of test_chat.py ran; the rest belongs to the code part.
- Langfuse export from the Kong plugin: not changed by the diff.
- trivy: not run (no lockfile rule in the probe table beyond pip-audit; no Dockerfile change). CI runs `trivy fs`.
- Many concurrent resume streams as load: not measured (request limits are E2-T14).
