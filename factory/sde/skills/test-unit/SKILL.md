---
name: test-unit
description: How to write and run FinAdvisor unit tests, lint, format and type checks in a ticket worktree.
---

# Unit tests and static checks

Real services: `sde:test-integration`. Model behaviour: `sde:test-ai`. Frontend: `sde:test-ui`.

## Run

Every command runs in the ticket worktree, through the factory wrapper from the sage root:

```
python3 -I factory/sde/scripts/worktree.py run <KEY> -- <command>
```

| Command | What |
|---|---|
| `sh -c 'cd backend && poetry install --with dev'` | install from `backend/poetry.lock` (first) |
| `make test-unit` | `pytest -m "not integration"` in `backend/` |
| `sh -c 'cd backend && poetry run ruff check .'` | lint |
| `sh -c 'cd backend && poetry run ruff format --check .'` | format |
| `sh -c 'cd backend && poetry run mypy src/'` | types, strict |
| `python3 -m unittest discover -s tests/ci -p "test_*.py"` | CI scripts and workflow rules |
| `bash scripts/check_no_litellm.sh` | gateway policy |

One test: `sh -c 'cd backend && poetry run pytest tests/unit/test_gate.py -q'`.

Job `backend-static` also runs `python -m src.model_lifecycle`, `scripts/fit_gate.py --check` and
`scripts/check_gate_committed.py` in `backend/`; they need that job's throwaway env (source:
`.github/workflows/ci.yml`, `docs/ci.md`; E2-T3 moves the jobs to `ci-backend.yml`).

Coverage gate, built by E2-T4: 80% of backend lines and 90% of changed lines (ASSUMPTION); a
limit never goes down (`context/finadvisor/epic/plan.md`, section 1).

## Write (source: `backend/tests/conftest.py`, `backend/pyproject.toml`, `CLAUDE.md`)

- Put unit tests where the ticket's Tests section says; else `backend/tests/unit/` as
  `test_<module>.py`. Use the exact test names of the acceptance criteria.
- `asyncio_mode = "auto"`: plain `async def test_...`.
- A test without the `integration` marker is a unit test and must open no connection and no
  socket to the internet. The `settings_env` fixture already gives a clean Settings env; add new
  required keys to `TEST_ENV`, never read the developer's `.env`.
- External HTTP: the `replay` fixture from `tests.helpers.http_replay`; an unrecorded request
  fails the test (source: `docs/testing.md`).
- Test behaviour through the public function, including the failure path the arch names (timeout,
  429, bad data). Control time and randomness; no `sleep` to wait.
- A bug fix starts with a test that fails without it.
- A static rule test must also prove it can fail on a planted bad example, as
  `backend/tests/unit/test_retrieval_static.py` does.

## Report (tester)

The tester runs and never edits. For each command: exit code, the pytest summary line, and for a
failure the test id and the last 20 lines. A command that could not run is a FAIL with the
reason, not a pass. A skipped or deselected new test is a FAIL.
