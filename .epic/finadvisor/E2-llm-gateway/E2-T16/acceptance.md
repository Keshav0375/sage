verdict: PASS
sha: a18dc194074ee58fa1ec8621b236003e5fd01fe9 (a18dc19)

Commands ran through `worktree.py run E2-T16 --` on 2026-12-31. Named tests in one run:
`pytest -v tests/unit/test_edge.py tests/test_entrypoint.py::test_api_keep_alive_and_workers tests/test_logging.py tests/test_settings.py::test_edge_settings` -> 20 passed.
Asserts read against each criterion. Paths are under `backend/`.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1 forged headers never reach route or `/llm` | met | `test_forged_headers` PASSED: `/echo` sees none of the 7 forged names (the five named, any case) and keeps `X-Control`; no captured gateway request has "forged" in a header or body, `captured` is non-empty, `x-fa-request-id` is the edge's id. `transport.py:53-74,286` builds `/llm` headers from scratch |
| 2 body limit 16,385 / 16,384, with and without Content-Length | met | `test_body_limit[False]` and `[True]` PASSED: asserts the header presence matches the case, 413, `INPUT_TOO_LONG`, not retryable, `request_id` set, `calls == []` (FakeGateway appends "gateway" to it); 16,384 gets 200 |
| 3 fuse 6/min, 2 workers, fixed clock | met | `test_fuse` PASSED: 3 pass, 4th is 429 `RATE_LIMITED` retryable with `Retry-After: 45`; resume and other each pass first; 5 `/healthz` calls before an "other" share of 1 that still passes; clock +60 passes |
| 4 X-Request-Id | met | `test_request_id` PASSED: lower and upper UUID unchanged; long, non-UUID, braced, urn and `\x01` values are replaced by a UUID and absent from captured log output that does contain `http_request` |
| 5 `: ping` on a silent stream through the full app | met | `test_ping_arrives` PASSED: `create_app()` over raw ASGI; no ping before 16 s, ping after, task not done, no `event: done` yet |
| 6 `timeout_keep_alive=305`, `workers=API_WORKERS` | met | `test_api_keep_alive_and_workers` PASSED: with `API_WORKERS=3`, asserts `(3, 305)` |
| 7a `git grep` prints nothing | met | `git grep -nE "BaseHTTPMiddleware\|RequestContextMiddleware\|request_logging_middleware" -- backend/src` -> no output, exit 1 |
| 7b `backend-gate` passes | after merge (PR checks) | ship waits for them; no local run can prove it. The job is at `.github/workflows/ci-backend.yml:301` |
| 8 two middleware tests gone, binding works | met | diff of `tests/test_logging.py` removes both `test_request_context_middleware_*`; `test_contextvars_binding` PASSED (bound `request_id` and `user_id` appear in the JSON line) |
| 9 defaults and 0 fails at boot | met | `test_edge_settings` PASSED: 600, 600, 1200, 16384, 1, same in `.env.example`, each set to 0 raises `ValidationError` naming the key |

## Description parts no criterion names

- Fuse before token check: `test_fuse` removes the principal override and still gets 429; `src/api/edge.py:102-114` runs before `self.app`.
- Request id on 413, 429, 500: `test_request_id` asserts all three echo the sent id.
- Five settings: `src/config.py` (all `gt=0`), `.env.example`, `docker-compose.yml` `x-backend-env`, all five in each (diff read).
- `http_request` line and the fixed 500 reply kept: `src/api/edge.py:96,138-147`, same body as the removed `request_logging_middleware`.
- Body limit result for the PR: written in the body of commit 1e6ce2c (own byte count, Starlette `max_body_size` rejected with the reason).

## Other checks

- `make test-unit` -> 991 passed, 155 deselected. `python3 -m unittest discover -s tests/ci` -> 72 tests OK.
- Integration and compose suites not run again (as instructed; the ticket names no integration test).
- `git status --porcelain` empty at the end; HEAD a18dc19, same as tests.md and review.md.
- Diff (18 files) holds only ticket work. `MAX_MESSAGE_BYTES` moved to `request_max_bytes` (decision.md:104). `test_chat_route.py` raises the limit for one test so the pipeline's own cap stays tested; `req-9` became a UUID in two tests because the edge keeps only UUIDs.
- No added `skip`, `xfail`, `noqa`, `type: ignore`, TODO, FIXME or key pattern in the diff; no `.env` committed; no Claude attribution in commits.

## Follow-ups (after merge, needs a human, or unverified with demo values)

- `backend-gate` on the PR (criterion 7).
- Fuse values 600/600/1200 are ESTIMATE; the one-minute window and `API_WORKERS=1` are ASSUMPTION. The deploy sets `API_WORKERS`.
- E7-T18: log field whitelist and exception text in `unhandled_error` (review.md).
- review.md notes stand: the fuse and limit test `scope["path"]`, so a future `root_path` would skip them; the body read has no time limit; `docker-compose.override.yml` and the Dockerfile ignore `API_WORKERS`.
- arch 08 8.3 row 4 still names Starlette `max_body_size`.
