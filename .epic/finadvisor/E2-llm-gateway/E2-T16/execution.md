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
