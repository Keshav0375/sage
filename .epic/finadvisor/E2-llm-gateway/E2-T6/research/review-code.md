verdict: PASS
sha: 940ce3cc90b5716af4840d1a8cd2d2a1313e2861

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| - | - | no finding | readme-env-setup-missing-kong-key is closed (README.md:135-136) | - |

## Checked and fine

### Nothing else changed
- `git rev-parse HEAD` -> `940ce3cc90b5716af4840d1a8cd2d2a1313e2861`
- `git status --short` -> empty, before and after the runs
- `git diff --stat 621d918 940ce3c` -> `README.md | 138 ++++--`, `docs/architecture.svg | 237 ++++`, `2 files changed, 350 insertions(+), 25 deletions(-)`
- `git merge-base --is-ancestor origin/master HEAD` -> exit 0: origin/master (105f27fce156444ccd17afeba064731fa9925254, local ref) is an ancestor of HEAD
- `git diff 22ef7ed 940ce3c`, in full:

```diff
diff --git a/README.md b/README.md
index 777e060..11378ab 100644
--- a/README.md
+++ b/README.md
@@ -132,8 +132,9 @@ or first dump the data with the old `pgvector/pgvector:0.8.5-pg16` image.
 ## Entrypoints and migrations
 
 Outside compose, the settings come from the environment or from `backend/.env`, not from the `.env` in
-the repo root. Copy `.env.example` to `backend/.env` and fill `DB_*` and `FA_*_PASSWORD` first. `migrate`
-uses the admin login of that file. The api refuses that login, so give it `fa_app`.
+the repo root. Copy `.env.example` to `backend/.env` and fill `DB_*`, `FA_*_PASSWORD` and
+`KONG_LLM_API_KEY` first. `migrate` uses the admin login of that file. The api refuses that login, so
+give it `fa_app`.
 
 ```bash
 cd backend && poetry install --with dev
```

### Setup run
New temp folder outside the worktree (`<scratchpad>/envrun.DqdJjL`), `.env` = `.env.example` with `sed` replacing only `DB_USER`, `DB_PASSWORD`, the four `FA_*_PASSWORD` (and, in run 1, `KONG_LLM_API_KEY`) with demo values. The other `DB_*` keys already have values. Process environment cleared with `env -i`; the loader asserts that no `DB_`, `FA_` or `KONG_` key is in it except the ones passed on purpose.

Command, from that folder: `env -i PATH=/usr/bin:/bin PYTHONPATH=<worktree>/backend PYTHONDONTWRITEBYTECODE=1 [DB_USER=fa_app DB_PASSWORD=demo-APP-pw] <worktree>/backend/.venv/bin/python load_settings.py` (builds `src.config.Settings()`, prints fields and error types only).

| run | result |
|---|---|
| KONG_LLM_API_KEY filled | rc=0, `LOADED db_user=demoadmin` |
| api step: DB_USER=fa_app, DB_PASSWORD = FA_APP_PASSWORD from the environment | rc=0, `LOADED db_user=fa_app`, password equals `fa_app_password` |
| control: KONG_LLM_API_KEY left REPLACE_ME | rc=1, `[{'field': 'KONG_LLM_API_KEY', 'type': 'value_error'}]` |
| control through the CLI: `python -m src.entrypoint jobs migrate` | rc=1, `config_invalid`, field `KONG_LLM_API_KEY`, `value_error` |

### Each statement of the paragraph (README.md:134-137)
| statement | evidence |
|---|---|
| settings come from the environment or `backend/.env`, not the root `.env` | backend/src/config.py:79-81 `env_file=".env"` is relative to the current folder, and the README runs from `backend/` (README.md:140); the environment wins over the file (run 2) |
| fill `DB_*`, `FA_*_PASSWORD`, `KONG_LLM_API_KEY` | enough to load (run 1); the key is required (backend/src/config.py:122) and placeholders are rejected (config.py, `_secret_not_blank`) |
| `migrate` uses the admin login of that file | backend/src/entrypoint.py `run_migrate` -> backend/migrations/env.py `Settings().database_dsn`, built from DB_USER and DB_PASSWORD (config.py `database_dsn_for`); README.md:142 sets no override |
| the api refuses that login | backend/src/db/rls.py:75-103 refuses superuser, CREATEROLE, table owner and more; backend/src/main.py:95-99 re-raises at startup. The migrating admin is a superuser or an owner with CREATEROLE, so it is refused |
| so give it `fa_app` | README.md:144 overrides DB_USER and DB_PASSWORD (run 2); compose does the same (docker-compose.yml:184-185) |

### README tests
The only test that names a README is `tests/ci/test_workflow_rules.py:289-293` (path classification, not content). `python3 -B -m unittest discover -s tests/ci -p 'test_workflow_rules.py'` -> 8 tests, OK.

## Not checked
- `jobs migrate` and `api` against a real Postgres: the goal is that the settings load; the refusal of the admin login was read in code, not run.
- origin/master was not fetched; the ancestor check is against the local ref.
- Unchanged code, full suites, lint, compose: covered by the 621d918 review (history/attempt-4/review.md), not rerun.
- The three notes of attempt 6 are on unchanged text and were not reviewed again.
