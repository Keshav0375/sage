# E2-T6 execution

## Attempt 1

sha: 940ce3cc90b5716af4840d1a8cd2d2a1313e2861 (on 22ef7ed; worktree clean; not pushed). Fixes the review finding readme-env-setup-missing-kong-key.

### Edits
- `README.md`, "Entrypoints and migrations": the host-run step now says to fill `DB_*`, `FA_*_PASSWORD` and `KONG_LLM_API_KEY`; paragraph rewrapped. Nothing else.

### Rest of "Entrypoints and migrations"
Read in full. No other step is broken by this ticket's settings. `jobs migrate`, `api` (with the `DB_USER`/`DB_PASSWORD` override) and `alembic stamp 0001` read the same `Settings`; the only new required key is `KONG_LLM_API_KEY`. The other `REPLACE_ME` lines in `.env.example` are optional, off (Langfuse) or ignored by `Settings` (`OPENAI_API_KEY`).

### Proof
How `Settings` was pointed at the file: the copy of `.env.example` was saved as `.env` in a temporary scratchpad folder and Python ran with that folder as the working directory (`env_file=".env"` is relative to it), under `env -i` so no exported variable could override the file, with `PYTHONPATH=<worktree>/backend`. Script: scratchpad `envproof.sh`, run through `worktree.py run E2-T6`. Demo values only, nothing committed; the worktree has no `backend/.env`.

Filled: `DB_USER=demo_admin`, `DB_PASSWORD=demo-db-password`, `FA_*_PASSWORD=demo-role-password`.

| `KONG_LLM_API_KEY` | result |
|---|---|
| `demo-kong-llm-key` | `Settings loaded`, exit 0 |
| `REPLACE_ME` | `ValidationError: 1 validation error for Settings`, `KONG_LLM_API_KEY`, `is still a placeholder; set a real value`, exit 1 |

### Commands (all through `worktree.py run E2-T6`)
| command | summary |
|---|---|
| `poetry run ruff check .` | `All checks passed!` |
| `poetry run ruff format --check .` | `132 files already formatted` |
| `poetry run mypy src/` | `Success: no issues found in 39 source files` |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | `Ran 71 tests`, `OK` |
| `make test-unit` | `815 passed, 127 deselected, 4 warnings` (run on the edited tree, before the commit) |
| `git diff 22ef7ed HEAD --stat` | `README.md | 5 +++--`, 1 file changed |

Not run: integration suite, compose checks, `jobs migrate` against a database (the diff is README text only).
