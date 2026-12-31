# E2-T14 execution

## Tests written

sha: `6f62385a1e280f0f50969f763875e50b767ec694`

| Test (`backend/tests/`) | Criterion | Failure seen |
|---|---|---|
| `integration/test_rate_limit.py::test_user_limit` | 1 | setup ERROR: `No module named 'src.api.rate_limit'` (clock fixture) |
| `integration/test_rate_limit.py::test_tenant_limit_isolated` | 2 | same |
| `integration/test_rate_limit.py::test_keys` | 3 | same |
| `integration/test_rate_limit.py::test_limit_after_auth` | 5 | same |
| `unit/test_rate_limit.py::test_fails_open` | 4 | collection: `cannot import name 'rate_limit' from 'src.api'` |
| `unit/test_rate_limit.py::test_one_transaction` | rule: one `MULTI` | same |
| `test_settings.py::test_rate_limit_settings` | 6 | `AttributeError: 'Settings' object has no attribute 'rate_limit_user_per_min'` |
| `unit/test_chat_route.py` (override of `limit_chat`, 3 old tests) | - | collection: `No module named 'src.api.rate_limit'` |
| `test_service_gate.py` (`ADDED_INTEGRATION` +4) | - | 3 collect tests fail, only through the 2 collection errors above |

## Runs

Unit (`pytest tests/unit/test_rate_limit.py tests/unit/test_chat_route.py tests/test_settings.py tests/test_service_gate.py -q`):

```
tests/unit/test_rate_limit.py:13: E ImportError: cannot import name 'rate_limit' from 'src.api'
tests/unit/test_chat_route.py:15: E ModuleNotFoundError: No module named 'src.api.rate_limit'
2 errors in 0.30s   (collection stops the run)
```

Settings and guard (`pytest tests/test_settings.py tests/test_service_gate.py -q`):

```
FAILED tests/test_settings.py::test_rate_limit_settings - AttributeError: 'Se...
FAILED tests/test_service_gate.py::test_unit_selection_has_no_integration_tests
FAILED tests/test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test
FAILED tests/test_service_gate.py::test_compose_only_tests_are_selected_only_with_kafka_compose
4 failed, 101 passed in 8.24s
```

Integration (`make test-integration PYTEST='poetry run pytest tests/integration/test_rate_limit.py tests/integration/test_chat.py'`):

```
ERROR tests/integration/test_rate_limit.py::test_user_limit - ImportError: import error in src.api.rate_limit: No module named 'src.api.rate_limit'
(same for test_tenant_limit_isolated, test_keys, test_limit_after_auth)
19 passed, 4 errors
```

`ruff check tests`: passed. `ruff format --check tests`: 106 files already formatted. Worktree clean after the commit.

Not proven: the assertions after the missing import have not run against an implementation.

## Attempt 1

sha: `3748489010e19673b920bdffc6eb1d37e23bdb18`

### Edits (plan 6 to 12, 7 files)

- `backend/src/config.py`: `rate_limit_user_per_min` (6) and `rate_limit_tenant_per_min` (120), both `gt=0`.
- `backend/src/errors.py`: `ApiError` takes `headers`.
- `backend/src/api/rate_limit.py` (new): `check_rate_limit`, `limit_chat`.
- `backend/src/api/chat.py`: `dependencies=[Depends(limit_chat)]` on `POST /chat`; `ChatRoute` passes `exc.headers`.
- `.env.example`, `docker-compose.yml` (`x-backend-env`), `docs/repo-layout.md`.

No test was changed.

### Commands and results

All through `worktree.py run E2-T14`.

| Command | Result |
|---|---|
| `ruff check .` / `ruff format --check .` / `mypy src/` | All checks passed / 174 files already formatted / no issues in 52 source files |
| pytest `test_rate_limit.py`, `test_chat_route.py`, `test_settings.py`, `test_service_gate.py` | 110 passed |
| integration `test_rate_limit.py` + `test_chat.py` | 23 passed |
| `make test-unit` | 981 passed, 155 deselected |
| `make test-integration` (full) | 155 passed |
| `unittest discover -s tests/ci` | 72 tests OK |
| `model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | pass, thresholds match |
| `scripts/check_no_litellm.sh` | exit 0 |
| `tests/compose/check_compose.sh` (compose slot) | exit 0 (the `Terminated: 15` lines are its own http.server cleanup) |

`origin/master` is still `a58ae02`, so nothing was merged. Worktree clean.
