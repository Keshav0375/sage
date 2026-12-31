## Attempt 1 (CI fix: `ci-backend-gate`, PR run 52881646933)

sha: ef72351 (worktree clean, not pushed; base of this round 88d58d9). `origin/master` c6484e5 is an ancestor (fetched after the commit, no merge needed).

| Commit | Message |
|---|---|
| ef72351 | `fix: E2-T11 raise the Valkey time limits of the integration tests for a slow runner` |

### Root cause
`src/cache/valkey.py` `_CONNECT_TIMEOUT_S = 0.05` rules the connect whatever `socket_timeout_s` says (valkey-py wraps `asyncio.open_connection` in `socket_connect_timeout`). The `valkey` fixture and the app's two clients in `test_chat.py` all had it. Only the fixture failed in CI; the app's clients could miss the same way.

### Edits (tests only, nothing under `backend/src`)
- `backend/tests/conftest.py`: `VALKEY_TEST_TIMEOUT_S = 1.0`.
- `backend/tests/integration/conftest.py`: the `valkey` fixture patches `_CONNECT_TIMEOUT_S` to it and uses it as the socket limit.
- `backend/tests/integration/test_chat.py` `set_env`: the same connect patch, and `src.main.build_valkey` wrapped in `partial(build_valkey, socket_timeout_s=1.0)`. The XREAD client keeps its explicit 15 s.
- The unit tests of the 50 ms default (`tests/unit/test_answer_cache_valkey.py`) are unchanged. No retry, skip or rerun marker.

### Proof with a slow connect
A pytest plugin outside the repo (scratchpad) sleeps inside `asyncio.open_connection` for the test Valkey port; `test_chat.py` through `make test-integration` (slot).

| State | Delay | Result |
|---|---|---|
| 88d58d9 | connect 200 ms | 18 of 19 fail in setup, `Valkey not reachable: TimeoutError` (the 19th does not use the fixture) |
| fixture fixed only, app at 50 ms | connect 200 ms | 7 fail, among them `test_cache_hit_replay`, `test_failure_replay_resume`, `test_foreign_resume_404` |
| fix | connect 200 ms | 19 passed |
| fix | connect 200 ms, each reply 100 ms | 19 passed |
| fix | connect 200 ms, each reply 200 ms | 3 fail (`test_failure_replay_resume`, `test_new_conversation`, `test_concurrent_same_key`): not a client limit, see below |

### Commands (all through `worktree.py run E2-T11`, on ef72351)
| Command | Result |
|---|---|
| `test_chat.py`, three times in a row, no delay | 19 passed, 19 passed, 19 passed |
| `poetry check --lock && poetry install --with dev` | exit 0, no dependency change |
| `ruff check .`, `ruff format --check .`, `mypy src/` | "All checks passed!", "171 files already formatted", "no issues found in 51 source files" |
| `make test-unit` | 978 passed, 151 deselected |
| `make test-integration` (slot integration) | 151 passed, 978 deselected |
| unit and integration with `--cov`, then `coverage_gate.sh origin/master` | 978 and 151 passed; gate exit 0, 99% (10 of 1077 lines missing) |
| `src.model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | exit 0, "thresholds match RERANK_MODEL=gpt-6-luna" |
| `check_no_litellm.sh` | exit 0 |
| `unittest discover -s tests/ci`, `-s tests/kong` | 72 OK, 16 OK |
| `tests/compose/check_compose.sh` (slot compose) | exit 0 |

### Not fixed
- With every Valkey reply 200 ms late, the 16 stream writes of a turn take longer than the 2 s writer drain in `src/chat_pipeline/pipeline.py`, so the stored stream is cut short and a resume returns fewer events. No test limit changes that; it is `src` behaviour on a Valkey four times over its 50 ms limit (where the app's own client would fail first). The 50 ms stays (arch 04 4.13).
- CI itself was not run again: nothing is pushed.
