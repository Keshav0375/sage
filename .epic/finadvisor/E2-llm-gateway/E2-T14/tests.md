verdict: PASS
sha: 3748489010e19673b920bdffc6eb1d37e23bdb18

| command | exit | passed/failed/skipped (deselected) |
|---|---|---|
| `sh -c 'cd backend && poetry install --with dev'` | 0 | n/a (install) |
| `poetry run pytest tests/unit/test_rate_limit.py tests/unit/test_chat_route.py tests/test_settings.py tests/test_service_gate.py -q` | 0 | 110 passed / 0 failed / 0 skipped (0 deselected) |
| `make test-integration PYTEST='poetry run pytest tests/integration/test_rate_limit.py tests/integration/test_chat.py'` (slot integration) | 0 | 23 passed / 0 failed / 0 skipped (0 deselected) |
| `make test-unit` | 0 | 981 passed / 0 failed / 0 skipped (155 deselected, integration marker) |
| `make test-integration` (slot integration) | 0 | 155 passed / 0 failed / 0 skipped (981 deselected, not integration marker) |
| `sh -c 'cd backend && poetry run ruff check .'` | 0 | All checks passed |
| `sh -c 'cd backend && poetry run ruff format --check .'` | 0 | 174 files already formatted |
| `sh -c 'cd backend && poetry run mypy src/'` | 0 | Success: no issues found in 52 source files |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | 0 | 72 passed / 0 failed / 0 skipped |
| `sh -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` | 0 | gate-committed: thresholds match RERANK_MODEL=gpt-6-luna |
| `bash scripts/check_no_litellm.sh` | 0 | no output |
| `bash tests/compose/check_compose.sh` (slot compose) | 0 | all ok lines (stack healthy, down -v clean, second project side by side) |
| `git diff --name-only origin/master...HEAD -- frontend` | 0 | empty, so no frontend commands |

## Failures
None.

## Not run
- `bash backend/tests/docker/check_image.sh`: not in plan.md "Commands to prove it" and the Dockerfile is not changed.
- `bash tests/kong/check_kong.sh`: not in plan.md and the Kong image or config is not changed.
- Frontend commands (`npm ci`, lint, typecheck, coverage, build): the diff touches no frontend file.
