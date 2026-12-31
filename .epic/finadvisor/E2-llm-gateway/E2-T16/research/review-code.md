verdict: PASS
sha: a18dc194074ee58fa1ec8621b236003e5fd01fe9

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| - | - | No blocker or fix. The one fix of the first review is closed | - | - |

## Identity of the change
`git rev-parse HEAD`
```
a18dc194074ee58fa1ec8621b236003e5fd01fe9
```
`git status --short`
```
```
(empty)

`git diff 1e6ce2c a18dc19 --stat`
```
 backend/tests/unit/test_edge.py | 30 ++++++++++++++++++++++++++++++
 1 file changed, 30 insertions(+)
```
`git diff 1e6ce2c a18dc19 -- backend/src`
```
```
(empty)

## Mutations of backend/src/api/edge.py
One `git archive a18dc19` copy per mutation (`t16-code-2/m-<name>`), one edit on the named line, restored and compared with the clean copy after the run. Script: /private/tmp/claude-501/s/498598513722/scratchpad/t16-code-2/mut.py. Command, from the copy's backend/, with the worktree's venv python:
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=t16-code-2/plug python -m pytest -q -p no:cacheprovider -p where -s --tb=short --show-capture=no tests/unit/test_edge.py`

| mutation | result | failing test id | assert or error line |
|---|---|---|---|
| (a) :129 `and len(body) <= limit` removed | red (1 failed, 9 passed) | test_edge.py::test_endless_body[headers0-5] | `assert (9, 500, []) == (5, 413, [])` (:300) |
| (b) :123 `more = True` | red (1 failed, 9 passed) | test_edge.py::test_endless_body[headers1-0] | `assert (5, 413, []) == (0, 413, [])` (:300) |
| (c) :58 `method == "POST" and` removed | red (1 failed, 9 passed) | test_edge.py::test_fuse | `assert 405 == 429` at :151, `(await client.post(events))` |
| (d) :60 `method == "GET" and` removed | red (1 failed, 9 passed) | test_edge.py::test_fuse | `assert 405 == 429` at :151 |
| extra: :129 `<=` to `<` | red (2 failed, 8 passed) | test_body_limit[True]; test_endless_body[headers0-5] | `assert 422 == 413`; `IndexError: list index out of range` |

## Unchanged copy
- `tests/unit/test_edge.py`: 10 passed.
- `src` comes from the copy: a plugin outside the copy printed `sys.modules["src"].__path__` and `src.api.edge.__file__` at session end; both were under `t16-code-2/clean/backend/src` (and under `m-<name>/backend/src` in each mutation run). This matters because the venv has `finadvisor_backend.pth`, which points at the worktree. The red mutations show the same.

## New test lines (test_edge.py:149-151 and :276-300)
- Wrong reason: no. `test_endless_body` asserts read count, status and that the app was not called, and each stop has its own red case. The 5 reads follow from 4 x 4096 = 16384, which still passes, so the 5th read crosses the limit. In `test_fuse` the GET at :150 takes the only "other" slot and the POST at :151 must be refused; :150 alone (`!= 429`) is weak, :151 is what goes red for (c) and (d).
- Hang: no. `receive` raises after 8 calls. The middleware catches that and sends 500, so it fails on the assert, as (a) shows.
- Real clock: no. `test_fuse` patches `monotonic`. `test_endless_body` builds a new middleware and makes one request against a limit of 600.
- Order: file reversed by the plugin, 10 passed; `test_endless_body` plus `test_fuse` alone, 20 of 20 runs `3 passed`. An exported `REQUEST_MAX_BYTES=999999` did not change `test_endless_body` (2 passed).
- In the copy's backend/ (ruff 0.15.13):
  - `ruff check --no-cache tests/unit/test_edge.py`: `All checks passed!`
  - `ruff format --no-cache --check tests/unit/test_edge.py`: `1 file already formatted`
  - `mypy --cache-dir=<scratch> src/`: `Success: no issues found in 53 source files` (plus the note `unused section(s): module = ['jose.*', 'pgvector.*']`)

## Code findings of the first review
| finding | state |
|---|---|
| fix, edge.py:123-129: no test held the two read stops | fixed (mutations a, b) |
| note, edge.py:58-61: method half of the fuse groups untested | fixed (mutations c, d) |
| note, edge.py:148-150: a cut stream gets the final chunk | still open, note |
| note, edge.py:148: two `unhandled_error` lines with a declared Content-Length | still open, note |
| note, edge.py:118-121: non-numeric Content-Length branch not covered | still open, note |
| note, edge.py:88, :67: `log_ids` redundant | still open, note |
| note, observability/logging.py:27: WriteLoggerFactory not held by a test | still open, note |
| note, edge.py:126-127: no `http_request` line on disconnect during the body read | still open, note |
| note, docker-compose.override.yml:11, backend/Dockerfile:57: one process, fuse still divides by API_WORKERS | still open, note |

The source is unchanged, so these were not probed again.

## Checked and fine
- Scope: only test_edge.py changed since 1e6ce2c, +30 lines, no existing assert removed, no skip, noqa or type-ignore added by these lines.

## Not checked
- Full unit suite, integration, compose, Docker: the change is test-only in one file and no container was needed.
- The wide probes and the criteria table of the first review: same source; see below.
- backend-gate, diff-cover: only the PR run has them.

## First review (1e6ce2c)

FAIL body-read-bound-untested: the code behaves correctly in every run; one test is missing for the only memory bound of the body read (one fix, the rest are notes)

verdict: FAIL body-read-bound-untested
sha: 1e6ce2ca0e9bde40ebec6d722c431f68bef2ae44 (git rev-parse HEAD in the worktree, before and after; base dff6d7f4f5f6f6e670ab56f90ec29618cffa719f)

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/api/edge.py:123-129 (test gap in backend/tests/unit/test_edge.py:84) | No test fails when the read stop at the limit, or the refusal of a declared length before reading, is removed | Mutation `and len(body) <= limit` removed at :129: test_body_limit stays green (2 passed), and a chunked body that never ends is then buffered with no bound, on /v1 routes before the token check. Mutation `more = declared <= limit` -> `more = True` at :123 also green: a declared over-length body is waited for and read. The code at 1e6ce2c is correct | One bare-middleware test: `receive` always returns 4096 bytes with more_body=True and asserts at most 6 reads; no headers gives (5 reads, 413); `content-length: 16385` gives (0 reads, 413). I ran it in the copy: green at HEAD, red on both mutations |
| note | backend/src/api/edge.py:148-150 | A stream cut by an exception gets the final chunk, so HTTP framing says it is complete | Same response bytes at dff6d7f (below), so no regression. Only the chat SSE stream exists and its end mark is the `done` event (arch 06 6.2); `sse_frames` (chat_pipeline/sse.py) also catches its own exceptions. A later non-SSE chunked route would be cut silently | none now |
| note | backend/src/api/edge.py:148 | With a declared Content-Length, a mid-body exception gives 2 `unhandled_error` lines plus uvicorn's traceback (base: 1 plus traceback) | Real socket run; client detects the cut (httpx RemoteProtocolError, 13 of 100 bytes). No route in src does this. Comment at :149 says one line | none now |
| note | backend/src/api/edge.py:58-61 | The method half of the fuse groups has no test | Mutations "drop method == POST" and "drop method == GET" both green in test_fuse | two asserts, can go in with the fix |
| note | backend/src/api/edge.py:118-121 | Non-numeric Content-Length branch is not covered (lines 120-121 missed; 96% of edge.py) | uvicorn refuses such a header first | none needed |
| note | backend/src/api/edge.py:88, :67 (comment) | `log_ids` is now redundant: the ids bound to contextvars reach the edge | Removing the `log_ids` spread: all unit tests green, including test_cognito_jwt.py:462 which asserts tenant_id and user_hash on the request and error lines. The `monkeypatch.setattr(main, "log", ...)` at test_cognito_jwt.py:~480 no longer affects these lines | could delete later |
| note | backend/src/observability/logging.py:27 | No test holds the WriteLoggerFactory half of the change | `PrintLoggerFactory` put back: 988 unit tests green. The broken-lines case needs two processes under load | none needed |
| note | backend/src/api/edge.py:126-127 | A client that disconnects while the body is read leaves no `http_request` line | by reading; test_disconnect_while_body_is_read expects no send | none |
| note | docker-compose.override.yml:11, backend/Dockerfile:57 | These start uvicorn directly (one process); if API_WORKERS > 1 is set there, the fuse still divides by it | dev only, by reading | none |

## Criteria
| # | criterion | code path:line | test id | state |
|---|---|---|---|---|
| 1 | forged headers | edge.py:24-26, :80; llm_gateway/transport.py builds /llm headers from ids | tests/unit/test_edge.py::test_forged_headers (:51) | met |
| 2 | 16385 -> 413 both ways, 16384 passes | edge.py:117-136 | tests/unit/test_edge.py::test_body_limit[False], [True] (:84) | met |
| 3 | fuse | edge.py:56-70, :104-114 | tests/unit/test_edge.py::test_fuse (:109) | met |
| 4 | request id | edge.py:29-36, :81-82, :95 | tests/unit/test_edge.py::test_request_id (:152) | met |
| 5 | ping | edge.py:92-99, :39-46 | tests/unit/test_edge.py::test_ping_arrives (:203) | met |
| 6 | keep-alive 305, workers | entrypoint.py:69-76 | tests/test_entrypoint.py::test_api_keep_alive_and_workers (:53) | met |
| 7 | old names gone; backend-gate | main.py:160; `git grep -nE ...` exit 1 | no pytest; grep run | grep met; backend-gate not checked (no PR run seen) |
| 8 | old tests gone, binding works | observability/logging.py:32-34 | tests/test_logging.py::test_contextvars_binding (:40) | met. It binds through structlog directly, so bind_request_context is held by test_cognito_jwt (mutation R10 red) |
| 9 | defaults, 0 fails | config.py:208-215 | tests/test_settings.py::test_edge_settings (:211) | met |

## Mutation table
Copy: /private/tmp/claude-501/s/498598513722/scratchpad/t16-code/head (import of `src` checked to come from the copy). Unmutated: 176 passed on the seven touched files; full unit run 988 passed, 1 failed (test_check_no_litellm::test_real_repo_is_clean, the copy has no .git). Command per row: `python -m pytest -q -x -p no:cacheprovider <tests>` from the copy's backend/ (script: ../../mut.py from there, i.e. t16-code/mut.py). Each mutation restored after its run.

| mutation of src | tests | result |
|---|---|---|
| no header strip | test_forged_headers | red |
| only the exact name x-fa-tenant-hash | test_forged_headers | red |
| no `_` fold | test_forged_headers | red |
| no `.lower()` | test_forged_headers | green (equivalent: ASGI names are lower case) |
| traceparent / x-forwarded-user / x-tenant-id not stripped (3 runs) | test_forged_headers | red, red, red |
| strip on a copy of the scope | forged_headers, cognito_jwt, cell_directory | green (ids reach the lines through contextvars) |
| declared check off (declared = 0) | test_body_limit | green (the count gives the same reply; see fix) |
| counted check off (`declared > limit` only) | test_body_limit | red ([True]) |
| declared refusal off (`len(body) > limit` only) | test_body_limit | red ([False]) |
| `>` -> `>=`; limit per chunk; replay last part only; limit off; retryable True | test_body_limit | red x5 |
| read loop unbounded | test_body_limit | **green** (fix) |
| no early skip on declared (`more = True`) | test_body_limit | **green** (fix) |
| group split off (all "other"); resume counted as other | test_fuse | red, red |
| no worker division; no floor of 1 | test_fuse | red, red |
| window never resets; Retry-After 60; `<`; fuse off; retryable False; /healthz counted | test_fuse | red x6 |
| fuse only for an authenticated request (stands in for fuse after token) | test_fuse | red (503 != 429) |
| chat group ignores method; resume group ignores method | test_fuse | green, green (note) |
| accept any id | test_request_id | red |
| parse only, no canonical compare | test_request_id | red |
| accept braces; accept urn:uuid: | test_request_id | red, red |
| accept trailing \x01 | test_request_id | green (equivalent: uuid.UUID already raises on it) |
| case-sensitive compare; return lower-cased; no header on response; no header on 500 | test_request_id | red x4 |
| id always replaced | cognito_jwt, cell_directory (changed tests) | red |
| no bind_request_context | cognito_jwt (changed tests) | red |
| buffering send | test_ping_arrives | red |
| replay answers http.disconnect after the body | test_ping_arrives | red |
| no return on disconnect | test_disconnect_while_body_is_read | red |
| re-raise; no end chunk; 500 after start; no error line | test_failure_after_response_start | red x4 |
| no keep-alive; 300 | test_entrypoint.py (changed test_api_serves_on_all_interfaces) | red, red |
| workers=1 | test_api_keep_alive_and_workers | red |
| each of 5 defaults changed; each gt=0 removed; .env.example value | test_edge_settings | red x11 |
| bind_request_context binds nothing | test_contextvars_binding | green (it does not call it) |
| cache_logger_on_first_use=True | full unit run | red |
| PrintLoggerFactory | full unit run | green (note) |
| pipeline message cap off | test_chat_route.py (changed test_http_errors) | red |
| pipeline cap literal 16384 in place of the setting | full unit run | green (same value; over HTTP the edge refuses first) |
| non-http pass-through off | full unit run | red (test_settings boot test) |
| duration_ms dropped from the lines | full unit run | green (not asserted before this ticket either) |

## Cut stream (real uvicorn on 127.0.0.1, raw socket; route raises after the first chunk)
1e6ce2c, HTTP/1.1: `...transfer-encoding: chunked\r\n\r\nd\r\ndata: first\n\n\r\n0\r\n\r\n`, server keeps the connection open, 1 `unhandled_error`.
dff6d7f, same request: identical body bytes `d\r\ndata: first\n\n\r\n0\r\n\r\n`, then the server closes, plus uvicorn's "Exception in ASGI application".
httpx reports "complete 200" on both. So a client can take the cut stream for complete at HTTP level, before and after.
With `Content-Length: 100`: both send `data: first\n\n` and close; httpx raises RemoteProtocolError on both (detectable).
End mark: there is no frontend/ directory; arch 06 6.2 names `done` as the last event (`error` also ends the stream).

## Logging change, per entrypoint (stdout piped, no PYTHONUNBUFFERED)
entrypoint.py has `api` and `jobs migrate` only (no ingest yet).
- `jobs migrate` (unreachable DB): exit 1, the `migrate_failed` JSON line arrives.
- bad config (`API_WORKERS=0`): exit 1, the `config_invalid` line names API_WORKERS.
- `api`, 1 worker: 9 lines readable before SIGTERM, `app_shutdown` after it, 10 total, 0 broken (exit -15, signal re-raised by uvicorn).
- `api`, 2 workers: both boot, 18 lines, 0 broken, exit 0.
- WriteLogger flushes on every line, and with no cache takes the current sys.stdout. Code that logs without configure_logging keeps structlog defaults (unchanged); model_lifecycle and scripts use print.

## Error inside the middleware (full create_app, direct ASGI)
| case | client gets | log |
|---|---|---|
| settings missing on app.state | 500 `{"error":"InternalServerError","detail":"An unexpected error occurred."}` | 1 unhandled_error |
| receive raises | same 500 | 1 unhandled_error |
| send raises from the first call | nothing; OSError escapes | 2 unhandled_error |
| send raises on the body | start only (503 auth reply in this run), no error escapes | 1 unhandled_error |
| path None | 500 | 1 unhandled_error |
| method missing / header name not bytes | 500, then the exception escapes (fields() or the route fails again) | 1 unhandled_error |
| headers missing from scope | nothing; KeyError before the try | none |
| 10000-digit Content-Length; non-ASCII X-Request-Id | normal reply, fresh id | normal |
The last four scope shapes cannot come from uvicorn.

## Checked and fine
- Chunked over limit with the client still sending, and declared 20000 with no body: 413 in our shape on a real socket at once. 8 MB body: 413 read by httpx 3 of 3 (one kept connection pool).
- Client disconnect mid-stream: no server task left, no error line.
- Callers: MAX_MESSAGE_BYTES, RequestContextMiddleware and request_logging_middleware have no other reader (git grep); changed tests keep their asserts (only the id value and one app setting).
- Arch: keys and defaults match 08 8.3 row 5 and 8.11; own byte count is D10's fallback; plain ASGI per ADR-070.
- ruff check, ruff format --check, mypy src/ clean; tests/ci 72 passed; no skip, noqa or type-ignore added; docs, README, .env.example, compose updated.

## Not checked
- Integration tests, check_compose.sh, Docker: no container needed for this review.
- backend-gate and the other PR checks: only GitHub runs them.
- diff-cover: not run (copy has no .git); coverage of edge.py 96%, pipeline line 290 and entrypoint covered.
- Bypass by path form, client values in logs, request id mixing: the security part.
- Heavy load with 2 workers, shutdown with open streams.
