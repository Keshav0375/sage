verdict: FAIL readme-env-setup-missing-kong-key
sha: 22ef7edae6b25eacda476b88410e7bdd590b06e7

The merge itself is clean: only README.md and docs/architecture.svg changed since 621d918. One README instruction, taken from master, is false on the merged code.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | README.md:135 | "Copy `.env.example` to `backend/.env` and fill `DB_*` and `FA_*_PASSWORD` first." This branch makes `KONG_LLM_API_KEY` a required Settings key (backend/src/config.py `kong_llm_api_key: SecretStr = _env("KONG_LLM_API_KEY")`, no default), and `_secret_not_blank` rejects `REPLACE_ME` (.env.example ships it). | Following the README, `jobs migrate` (README.md:141) exits 1 with `{"field": "KONG_LLM_API_KEY", "type": "value_error"}`, `config_invalid` (reproduced). `api` (:143) takes the same Settings() path in entrypoint.py, and `alembic stamp 0001` (:165) builds Settings() in migrations/env.py (both by reading). On origin/master the same .env loads, so the merge created this. | "fill `DB_*`, `FA_*_PASSWORD` and `KONG_LLM_API_KEY` first." With that key filled, Settings() loads (reproduced). |

## Required outputs
`git rev-parse HEAD`
```
22ef7edae6b25eacda476b88410e7bdd590b06e7
```
`git status --short`: empty, before and after the runs.

`git log --oneline --graph 621d918^..22ef7ed`
```
*   22ef7ed fix: E2-T6 merge origin/master into the gateway branch
|\  
| * 105f27f docs: describe the current v3.4 design in the README (#540)
* 621d918 fix: E2-T6 hide input in gateway validation errors, keep the status decision on a failed close, test retry guards
```
`git merge-base --is-ancestor origin/master 22ef7ed`: exit 0 (origin/master = 105f27f).

`git diff --stat 621d918 22ef7ed`
```
 README.md             | 137 +++++++++++++++++++++++------
 docs/architecture.svg | 237 ++++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 349 insertions(+), 25 deletions(-)
```
`git diff --stat origin/master 22ef7ed -- docs/architecture.svg`: empty.

- 621d918..22ef7ed holds only README.md and docs/architecture.svg.
- The svg equals origin/master's: blob 809d322ea8ada3df894eb172cb7bb0c3ed47038b on both.

## README: lines lost from each parent
From master (`git diff origin/master 22ef7ed -- README.md`, one hunk, 2 lines):
- "The api does not call Kong yet, and its settings still have Anthropic model ids. E2-T6 adds the / gateway code." Both halves are false after this ticket. Replaced by README.md:92-93. `--cc` shows this as the only hand-written text.

From 621d918 (`git diff 621d918 22ef7ed -- README.md`). Merge base is 0ffb640. The branch changed one README line since then (the "LLM access" row); every other lost line is old text that master rewrote.
| lost from 621d918 | reason |
|---|---|
| "LLM access, OpenAI through Kong, `backend/src/llm_gateway/`" row (the branch's own line) | kept in substance: README.md:101 (Kong egress) and :92-93 (package path) |
| E0-only intro, "E1 and later epics build" and its repo-layout link | stale; replaced by :5-74; link kept at :186 |
| "readiness: database reachable"; "200 once the database answers" | stale, /readyz also checks model ids (:82, :113) |
| "Events, Kafka" row | replaced by :79 and :94 |
| "Cache, Valkey 8 (answer cache)" | shortened (:100); purpose at :47, :87 |
| CI row without "coverage" | :103 adds it |
| ports paragraph and "`up --wait` waits `COMPOSE_WAIT_TIMEOUT_S`" | rewrapped and corrected (:120-124) |
| `python -m src.entrypoint ...` block, `python -m alembic`, `python -m unittest` | now `poetry run` / `python3` (:138-143, :165, :180) |
| "set `DB_USER=fa_app`. Any other command exits 2 ... `backend/migrations/`" | rewrapped and extended (:154-156) |
| "# Quality gate (run after every change)" | extended with "in backend/" (:174) |
| "Private." | now GPL v3 (:193), matching LICENSE |

## Checked and fine
- Conflict markers: `git grep -nE '^(<<<<<<<|=======|>>>>>>>)'` over the tree, exit 1 (no match).
- /readyz "database and model ids, cached, bounded" (:82, :113) -> backend/src/api/probes.py `readyz`, `_check_db`, `_check_models`, `ReadinessCache`; model_lifecycle.py `check_models`.
- "no api route calls them" (:85-87, :92) -> backend/src/main.py `create_app` includes only the probes router; `llm_gateway` has no importer in backend/src outside itself.
- "E2-T11 builds it at runtime" (:93) -> E2-T6 ticket line 20, E2-T11 ticket line 24.
- "Embeddings and rerank still call Voyage" (:91) -> config.py `voyage_base_url`, `rerank_model` default `rerank-3-lite`; retrieval/embeddings.py:61; retrieval/rerank.py `rerank_passages` uses `VoyageClient`.
- Kong is the only OpenAI key holder, needs `apikey` (:80) -> docker-compose.yml `kong` environment, x-backend-env has no OpenAI key; kong/kong.yml.tmpl `key-auth` on each route.
- kong exits on `REPLACE_ME`, key character set (:117-118) -> kong/entrypoint.sh `require_key`, `check_chars`.
- Services and ports 5432, 9092, 6379, 8000, 8100 (:79, :120-122) -> docker-compose.yml, .env.example.
- `make` targets and check_compose.sh use `COMPOSE_WAIT_TIMEOUT_S`, default 300 (:123-124) -> Makefile `DEPS_UP`, `kafka-start`; tests/compose/check_compose.sh:17.
- Kong 3.9.5, no database (:101) -> kong/Dockerfile FROM, kong.yml.tmpl. CI list (:103) -> ci-backend, ci-compose, ci-kong, ci-security workflows.
- Quick start step (:110) names `KONG_LLM_API_KEY`, so compose is correct.
- Contradictions inside README: none found. The design section (:14-57, "every call goes through Kong") is labelled as the target, and :91 lists the Voyage difference. :135 conflicts with :110 only by omission (the finding above).

## Tests that read README.md or docs/
No test reads README.md. tests/ci/test_workflow_rules.py:289-293 uses the name only as a path string. These read docs/ or were in the grep:
- `python3 -m unittest discover -s tests/ci -p 'test_*.py'`: 71 tests OK.
- `pytest tests/kong/test_render.py` (reads docs/spikes/S-L1.md): 9 passed, 43 subtests.
- `pytest tests/spikes/test_spike_result_files.py` (in backend/, reads docs/spikes/): 4 passed.

## Not checked
- Unchanged code since 621d918: not re-reviewed, as asked.
- Unit suite as a whole, integration tests, ruff, mypy, compose stack, Kong container: not run.
- README design claims about future behaviour (:14-74) and the external sage links: not checked; identical to master.
- README commands other than the settings load and `jobs migrate`: checked by reading only.
