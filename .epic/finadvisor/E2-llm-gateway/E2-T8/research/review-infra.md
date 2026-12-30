verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

Scope: compose, Kong, environment and CI checks of f7d5395..eab32b2. No blocker, no fix, three notes.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/migrations/versions/0008_openai_embed_generation.py:4-6 | The rollback text does not say that `alembic downgrade 0007` must run from the new image. | The old image has no 0008 script, so it cannot downgrade. See "Rollback". | Add: "run it with the current image, before switching to the old one". |
| note | tests/ci/test_ci_workflow.py:232 | The anchored check reads only the `- run:` line. | `if: false` on the next line of `kong-integration`: all of tests/ci stays green (71 tests, OK). The job succeeds with the command skipped, so the gate passes. Commented out, `true #` and `\|\| true` are caught. | End the pattern with `\n(?!        )`, so no step key follows. |
| note | .env.example:115, docker-compose.yml:151 | A local `.env` that still has `EMBED_MODEL=voyage-4` (the old example value) now reaches Kong too; before, Kong had a literal. | Kong sends `voyage-4` to OpenAI. The api compares it with the active model (retriever.py:124) and searches full text only, with a warning. No repo doc says to update `.env`; the ticket does. The main checkout's `.env` sets no `EMBED_MODEL`. | Say it in the PR body or README. |

## Commands (all through worktree.py run E2-T8)
| command | summary |
|---|---|
| `python3 -m unittest discover -s tests/kong -p 'test_*.py'` | `Ran 10 tests in 0.451s` / `OK` |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | `Ran 71 tests in 3.410s` / `OK` |
| `--slot compose -- bash tests/compose/check_compose.sh` | rc=0; `ok: OpenAI key only in kong`, `ok: api and kong share EMBED_MODEL`, `ok: alembic 0008, /healthz and /readyz 200`, `ok: down -v left no containers or volumes` |
| `--slot compose -- bash tests/kong/check_kong.sh` | rc=0; `ok: case_gzip`, `ok: case_batch`, `ok: kong log has no query string and no key`, `ok: the upstream certificate is verified on all routes`, `ok: check_kong.sh all` |
| `bash -c 'cd backend && poetry run pytest -q tests/test_settings.py'` (extra) | `83 passed` |

## Mutations (on a `git archive` copy in the scratchpad, compose project sde-mut-e2t8)
(a) `RUNTIME=0 bash tests/compose/check_compose.sh`
- kong back to the literal: `EMBED_MODEL: {'api': 'probe-embed-model', 'kong': 'text-embedding-3-small'}` then `FAIL: api and kong do not share EMBED_MODEL`.
- also red: a literal on the api side, and `EMBED_MODEL:` removed from x-backend-env (`'api': None`).
- unmutated: `ok`. A different kong default (`:-other-model`) passes this probe by design; test_render.py pins that default line.

(b) `python3 -m unittest tests/kong/test_render.py`, each rc=1
- no EMBED_MODEL `__` check: `FAIL: test_placeholder_in_value_refused (name='EMBED_MODEL', marker='__OPENAI_API_KEY__')`, `failures=2`.
- no OPENAI_UPSTREAM_URL `__` check: same test, `name='OPENAI_UPSTREAM_URL'`, `failures=2`.
- no log-level check: `FAIL: test_debug_log_level_refused (refused='debug')` and the other refused values.
- old `!= debug` check restored: red for `'debug '`, `' debug'`, `'DEBUG'`, `'verbose'`, `failures=4`.

(c) `python3 -m unittest tests/ci/test_ci_workflow.py`
- Each of the three Kong commands, commented out and as `- run: true # <cmd>`: six of six red, `FAIL: test_kong_jobs_run_the_checks`, `AssertionError: Regex didn't match: '(?m)^      - run: bash\\ tests/kong/check_kong\\.sh\\ http$'` (same form for the other two).
- `|| true` appended: red for all three.
- `continue-on-error: true` on a step: green in this file but red in the full tests/ci run (`test_gate_needs_all_jobs`: `continue-on-error can pass off a failed job as a success`).
- step `if: false`: green everywhere (note 2).

## Config keys
`compose` = x-backend-env (api and migrate). `-` = absent.

| key | Settings default (config.py) | .env.example | x-backend-env | kong service | arch 12.10 | difference |
|---|---|---|---|---|---|---|
| EMBED_MODEL | text-embedding-3-small (168) | same (115) | pass-through | `${EMBED_MODEL:-text-embedding-3-small}` | same | none; entrypoint.sh:40 has the same default |
| EMBED_DIM | 1024 | 1024 | pass-through | - | 1024 | none; kong does not need it |
| EMBED_BATCH_SIZE | 64 | 64 | pass-through | - | 64 | none |
| EMBED_MAX_ATTEMPTS | 3 (1-10) | 3 | pass-through | - | 3 | none |
| EMBED_BACKOFF_MS | 100 | 100 | pass-through | - | 100 | none |
| EMBED_QUERY_TIMEOUT_MS | 350 | 350 | pass-through | - | 350 | none |
| EMBED_DOCUMENT_TIMEOUT_S | 30.0 | 30 | pass-through | - | 30 | none |
| VOYAGE_API_KEY | None | REPLACE_ME (read as unset) | pass-through | - | removed | explained: rerank until E2-T9 |
| VOYAGE_BASE_URL | https://api.voyageai.com/v1 | same | pass-through | - | removed | explained: E2-T9 |
| VOYAGE_MAX_ATTEMPTS | - | - | - | - | removed | none |
| VOYAGE_BACKOFF_MS | - | - | - | - | removed | none |

`.env.integration` sets no EMBED_* or VOYAGE_* key.

EMBED_MODEL cases, from `docker compose config` (`<null>` means the key is not set in the container):

| case | api, migrate | kong | result |
|---|---|---|---|
| unset | `<null>`, so the Settings default | default | same model |
| set only in .env | from-dotenv | from-dotenv | same model |
| empty in .env | `''` | default | api and migrate refuse to boot (`_not_blank`, config.py:219): loud |
| empty in shell, over a set .env too | `''` | default | same, loud |

The empty cases fail closed, so they are not findings.

## Rollback
- An api image from before this diff, on a 0008 database, with `compose up`: its `migrate` job runs `upgrade head`, does not know revision 0008 and fails, so `api` does not start (`service_completed_successfully`). Read from code and Alembic behaviour, not run.
- The same image started alone (no revision check in `src/entrypoint.py`): it reads `active_embed_gen` = 2 (old retriever.py:31, no model check) and, with a Voyage key, compares `voyage-4` query vectors with generation 2. No error.
- The docstring covers the second case and says to downgrade first. It also says the downgrade fails while generation 2 chunks exist, so after a real ingest the chunks must be deleted first. It does not say which image runs the downgrade (note 1).
- Arch 15.5 keeps the migration on rollback (expand-only). 0008 is not safe for that; nothing is deployed and nothing writes chunks yet.
- Config rollback: `EMBED_MODEL` back to `voyage-4` gives Kong and the api the same value; the api then searches full text only (retriever.py:124).

## Checked and fine
- Head pins: `git grep -nwE '0008'` shows test_migrations.py:36, check_compose.sh:151 and :154, check_image.sh:139-140. The `0007` hits left are the 0007 revision, 0008's `down_revision` and docstring, and test_generations.py:420 (upgrades to 0007 on purpose). test_entrypoint.py:177 is a fake `0009` over `0008`, which now matches the head.
- Stale names: no `VOYAGE_MAX_ATTEMPTS`, `VOYAGE_BACKOFF_MS`, `s_v1_voyage` or `InputType` in code, compose, env files or workflows. The hits are in docs/spikes/S-V1.md (dated spike record, kept by the ticket). `voyage-4` stays only in 0002, 0008 and tests of the retired row. README.md:91 is current.
- entrypoint.sh: both holes of the follow-up are closed. The allow-list matches Kong's levels without `debug`; unset or empty reads as `notice`. Refusal messages name the variable, not the value, and the tests check that no key is printed.
- CI path filter: compose and kong changes run the jobs (ci_gate.py `needs_run`: only frontend, docs and .md skip).
- Containers: none of mine remain. `rc-e2t2-12153-*` and `e2t1probe-kong2` are older leftovers, not touched.

## Not checked
- check_image.sh: known red on master, not a gate (not run).
- actionlint: not run; no workflow file changed.
- Old-image rollback on a real 0008 database: not run.
- Raising nginx to debug through `KONG_NGINX_*_ERROR_LOG` (another way past the log-level check, needs write access to kong's env): not tried, outside the follow-up.
- AWS: nothing touched.
