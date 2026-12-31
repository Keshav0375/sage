verdict: PASS

E2-T16 research check, attempt 1. Worktree at `dff6d7f` = `origin/master`, unchanged by this check.
Own copy: `/private/tmp/claude-501/s/498598513722/scratchpad/rc-e2t16-82951/` (locked venv, 127.0.0.1, time limits, no Docker, no real key).

| claim or check | result | evidence |
|---|---|---|
| 9 criteria covered, each with a test that can fail | ok | research.md "Criteria" and "New tests". Drafts of the tests for 1, 2, 3 and the fixed 500 passed on the probe edge (6 tests); with the header strip removed, the test for 1 failed. Ping test: 1 passed; `11_ping_buffered_must_fail` red |
| Jobs 1-7 have a code fact, a file and a test | ok | 1,2: `test_forged_headers`; 3: `test_body_limit`; 4: `test_fuse`; 5: `test_request_id`; 6: `test_logging.py::test_unhandled_error_returns_500_generic` and `test_cognito_jwt.py:493-499`; 7: `test_ping_arrives` |
| Cited code lines | ok | opened `main.py:161-162,167,217-249,252`, `logging.py:30-48`, `chat.py:37-50`, `envelope.py:9`, `principal.py:126-132`, `entrypoint.py:35,69-71`, `pipeline.py:75,291`, `config.py:204-205`, `.env.example:152`, `docker-compose.yml:62,189`, `README.md:142`, `repo-layout.md:13`, the test lines of the 8 red tests: all match |
| Arch quotes 08 8.3, 8.6, 8.11, ADR-070, `decision-logs.md:229`, 06 6.1 | ok | text found as quoted; none is in the Superseded block (08:185) |
| "16.2: only the local compose row applies" (research.md "Arch rules") | **wrong**, not blocking | `16-everything-as-code.md:28` also has the row "Backend code, api edge jobs": `backend/src/` (`main.py`), middleware new, CI `backend-static`, `backend-unit`, `backend-integration`, ticket E2-T16. It adds no file or check the research does not already plan |
| Versions fastapi 0.168.1, starlette 1.11.2, uvicorn 0.47.0, structlog 25.5.0 | ok | `backend/poetry.lock` |
| Body limit table | ok | `probe/raw-output.txt` rows opened: chunked (a)/(b) 422, declared (a)/(b) 413 text/plain, (c) 413 envelope, short length 400 under httptools |
| 8 red with source edits and no test edit | ok, own run | 8 failed, 973 passed, 155 deselected; same 8 names |
| 9 red with `WriteLoggerFactory`, cache on; 979 with cache off | ok, own run | 9 failed, 970 passed; then 979 passed. ruff (after `ruff format` of the edited tests), mypy `src/` clean; `tests/ci` 72 OK |
| Worker behaviour (restart loop, 73.53 s, app object exit 1) | ok | `probe/workers_output.txt` sections 4, 4b, 5, line 55 |
| "`API_WORKERS=2` with the final logger settings was not run" (Unverified) | now run | real `entrypoint.main(["api"])`: 2 startups, 413 declared and chunked, client id replaced, SIGTERM exit 0, 42 JSON lines, 0 broken. Small load only. All requests reached one process (429 after its 3), which is the noted uneven spread |
| Never re-raise | sound | `order_output.txt:340,408`: re-raise gives 3 error lines; `12_socket_today` / `13_socket_edge`: same last bytes, 2 lines today, 1 with the edge |
| Order: strip, id, bind, wrap, fuse, body, app | sound | refusals carry the id; fuse is before the token check (arch 08 8.6); a refused request reads no body |
| Logger change (outside the ticket's file list) | sound | caused by this ticket allowing 2 processes; glued lines measured in `workers_log_output.txt`; both settings are needed (own runs above). Per-call cost not measured, marked so |
| `MAX_MESSAGE_BYTES` bound to `request_max_bytes` | sound at the default, one input missed (note 1) | `E2-T11-e6-verifier-and-guard.md:9`, ticket E6-T2 item 1 |
| Own search: callers, pinned lists, docs, CI | no missed file | `git grep` for request id and identity headers, `workers/uvicorn`, log events and factories, `create_app`; `tests/ci`, `test_import_rules.py`, `test_coverage_gate.py` green |

## Not blocking, for the planner
1. `follow-ups/E2-T8-notes-for-later-tickets.md` says to E2-T16: "keep the 16 KB question cap. The OR-word search fails with `stack depth limit exceeded` from about 14,600 words." research.md does not mention it. After Decision 6 the cap holds at the default, but `REQUEST_MAX_BYTES` has no upper bound and raising it now raises the question cap too. Write this in the plan and the `config.py` comment (or keep the literal; do not add `le=` without checking the ticket's "All > 0").
2. Correct the 16.2 statement as in the table if the plan quotes it.
3. `backend-gate` also applies 90% coverage on changed lines (`backend/scripts/coverage_gate.sh`, `docs/ci.md:47`); research.md does not name it. `edge.py` is at 85% with today's tests plus the ping; the planned tests reach most of the rest.
4. No planned test reaches the two new branches "client disconnects during the body read" and "exception after the response started". No criterion asks for them; a short case each in `test_edge.py` is cheap.
5. The test edits, copied as one line, fail ruff E501 at `test_entrypoint.py:45` until `ruff format` runs.

Not checked: integration tests, `check_compose.sh`, Docker image, Linux (no container used).

## Missing
None.
