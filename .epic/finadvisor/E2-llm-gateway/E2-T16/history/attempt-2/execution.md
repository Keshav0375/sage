# E2-T16 execution

## Tests written

sha: `d891ff0908a8f9288dcc10046dcb9c120498cf46` (plan edits 1 to 6; nothing under `backend/src`)

Red run on the unchanged source: 10 failed, 166 passed (the seven test files of edits 1 to 6). `T` = `backend/tests/unit/test_edge.py`.

| Test | Criterion | Failure seen |
|---|---|---|
| `T::test_forged_headers` | 1 | `AssertionError`: all seven forged names reach `GET /echo` |
| `T::test_body_limit[False]`, `[True]` (declared, chunked) | 2 | `assert 200 == 413` |
| `T::test_fuse` | 3 | `ImportError: import error in src.api.edge: No module named 'src.api.edge'` |
| `T::test_request_id` | 4 | `AssertionError`: the long `MARKER` id comes back as sent |
| `T::test_ping_arrives` | 5 | **passes today** (E2-T11 behaviour, a regression guard). Planted buffering `send` in the scratch edge: `assert b': ping\n\n' in b''` |
| `backend/tests/test_entrypoint.py::test_api_keep_alive_and_workers` | 6 | `KeyError: 'timeout_keep_alive'` |
| `backend/tests/test_entrypoint.py::test_api_serves_on_all_interfaces_with_one_process` (edited) | 6 | `AssertionError`: kwargs lack `timeout_keep_alive: 305` |
| `backend/tests/test_settings.py::test_edge_settings` | 9 | `AttributeError: 'Settings' object has no attribute 'rate_limit_fuse_chat_per_min'` |
| `T::test_disconnect_while_body_is_read` | changed-line gate | `ModuleNotFoundError: No module named 'src.api.edge'` |
| `T::test_failure_after_response_start` | changed-line gate | `ModuleNotFoundError: No module named 'src.api.edge'` |

Other edits: two `RequestContextMiddleware` tests deleted from `test_logging.py` (criterion 8, plan edit 4); `req-9` is now a UUID constant in `test_cell_directory.py` and `test_cognito_jwt.py`; `test_chat_route.py::test_http_errors` raises the edge limit to 32768. These stay green today.

Differences from the plan text: `test_body_limit` is parametrized (declared, chunked); `test_request_id` fixes `src.api.edge.monotonic` just before its two `/v1/nothing` calls so they cannot straddle a minute. httpx accepted the `\x01` header, so no raw ASGI was needed there.

Green proof: scratch copy (`/private/tmp/claude-501/s/498598513722/scratchpad/e2t16.QxXI`), probe as `src/api/edge.py` plus the source edits (logging, config, main, pipeline, entrypoint, `.env.example`): 178 passed (the targeted files and `test_import_rules.py`). Full `-m "not integration"`: 988 passed, 1 failed (`test_check_no_litellm.py::test_real_repo_is_clean`, only because the copy has no `.git`).

`ruff check` and `ruff format --check` pass on the seven touched test files. `git status` clean after the commit. No integration tests (none planned); Docker not used.

## Attempt 1

sha: `1e6ce2ca0e9bde40ebec6d722c431f68bef2ae44` (on tests commit `d891ff0`)

Edits (plan 7 to 17, all made):

- 7 `backend/src/observability/logging.py`: `WriteLoggerFactory` with `cache_logger_on_first_use=False`; `RequestContextMiddleware` and its imports deleted.
- 8 `backend/src/config.py`: the five settings, `gt=0`, with comments.
- 9 `backend/src/api/edge.py` (new): the probe `research/probe/whole_edge.py.txt` plus the one "why" comment at the body read.
- 10 `backend/src/main.py`: `add_middleware(EdgeMiddleware)`; `request_logging_middleware` and unused imports deleted.
- 11 `auth/principal.py` comment; 12 `chat_pipeline/pipeline.py` reads `deps.settings.request_max_bytes`; 13 `entrypoint.py` `workers=api_workers`, `timeout_keep_alive=305`, help text.
- 14 `.env.example`, 15 `docker-compose.yml`, 16 `README.md`, 17 `docs/repo-layout.md` (row after the `api/rate_limit.py` row, line 13).

Commands (each through `worktree.py run E2-T16`), results:

| # | Command | Result line |
|---|---|---|
| 1 | `poetry install --with dev` | `No dependencies to install or update` |
| 2 | targeted pytest | `178 passed, 1 warning in 2.02s` |
| 3 | `make test-unit` | `989 passed, 155 deselected, 5 warnings in 28.31s` |
| 4 | ruff check, format check, mypy | `All checks passed!` / `176 files already formatted` / `Success: no issues found in 53 source files` |
| 5 | `unittest discover -s tests/ci` | `Ran 72 tests in 3.306s` / `OK` |
| 6 | grep, old names and `MAX_MESSAGE_BYTES` | no output, exit 0 |
| 7 | model lifecycle, fit gate, gate committed, no litellm | `gate-committed: thresholds match RERANK_MODEL=gpt-6-luna`, exit 0 |
| 8 | coverage and diff-cover (after the commit) | `989 passed, 155 deselected`; `Total: 113 lines, Missing: 4 lines, Coverage: 96%`, exit 0 |

Command 8 missed lines: `edge.py` 74-75 (non-http pass-through) and 120-121 (non-numeric `Content-Length`).

Findings fixed: none (first build). No test changed by the editor. `git status` clean.

Decisions: none beyond the plan. Body limit: own byte count, not Starlette `max_body_size`; the reason (plan, PR text) is in the commit message.

Not run (test stage): `make test-integration`, `tests/compose/check_compose.sh`; Docker not used.

For the executor: post the plan's PR text with `gh pr comment` once the PR exists; follow-ups in plan "Decisions" (arch `08#83` row 4; E7 deploy and `API_WORKERS > 1`).
