# E2-T8 What changes in Kong, compose and settings when EMBED_MODEL is one shared variable of api and kong (with D16)

Paths without a prefix are in the worktree `context/.runtime/sde/worktrees/E2-T8` (W). Nothing was executed: this part has no shell.

## Answer

- Kong entrypoint: replace the exact `debug` test with an allow-list, and add two `*__*` refusals (EMBED_MODEL, OPENAI_UPSTREAM_URL). No caller in the repo sets a value that the new checks refuse.
- Compose: change only the kong line to `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}`. The api already passes the shell or `.env` value through (`x-backend-env`, no `env_file`). Add `"embed_model"` to `_not_blank` in `config.py`, else an empty value boots the api with model `""` while kong uses the default.
- Kong does not forward the caller's `Accept-Encoding` on `/llm/embeddings`: it sets gzip itself. `case_gzip` in `tests/kong/http_cases.py` proves a whole reply end to end against the stub. No Kong change for gzip.

## Evidence

### Today's checks (`kong/entrypoint.sh`)

```
17 check_chars() {
18   case "$2" in *[!A-Za-z0-9._-]*) fail "$1 has a character outside [A-Za-z0-9._-]" ;; esac
40 embed=${EMBED_MODEL:-text-embedding-3-small}
41 check_chars EMBED_MODEL "$embed"
44 upstream=${OPENAI_UPSTREAM_URL:-}
46   host=${upstream#http://}
47   host=${host#https://}
48   case "$upstream" in http://* | https://*) ;; *) host= ;; esac
49   case "$host" in '' | *[!A-Za-z0-9._:-]*) fail "OPENAI_UPSTREAM_URL is not http(s)://host[:port]" ;; esac
53 [ "${KONG_LOG_LEVEL:-}" != debug ] || fail "KONG_LOG_LEVEL=debug would log the OpenAI key"
```

Order of the sed expressions: `__CHAT_BASE__` (56), `__EMBED_MODEL__` (57), `__RATE__` (58), `__EMBED_UPSTREAM_URL__` (60/62), delete of the NEXT line (64), then `__OPENAI_API_KEY__` (67), consumer keys (68-69).

**How `"debug "` passes.** Line 53 compares `"debug "` with `debug`; they differ, so no fail. Kong then trims the value: `value = strip(value)` in `parse_value`, and reads `KONG_<NAME>` with `getenv` in `overrides()` (https://raw.githubusercontent.com/Kong/kong/3.9.1/kong/conf_loader/parse.lua, read 2026-12-30). The `log_level` enum is debug, info, notice, warn, error, crit, alert, emerg (.../3.9.1/kong/conf_loader/constants.lua). Reproduced on the built image: `E2-T5/research/review-security.md:9`, the debug log holds `` `Bearer <key>` rendered to `Bearer <OpenAI marker>` ``.

**How `__OPENAI_API_KEY__` passes.** Its characters are letters and `_`, all allowed at line 18; as a host (`http://__OPENAI_API_KEY__`) it also passes lines 48-49. sed applies the expressions in order to the same line: line 57 writes the marker into `"name": "__EMBED_MODEL__"` (`kong.yml.tmpl:56`), line 67 expands it to the real key. Same for the upstream via lines 56/60. Reproduced (`review-security.md:8`): `400 cannot use own model - must be: <OpenAI marker>` and `500 failed the initial dns/balancer resolve for '<OpenAI marker>'`. `__KONG_LLM_API_KEY__` expands the same way (line 68).

### Compose today (`docker-compose.yml`)

| Variable | kong | api (and migrate) |
|---|---|---|
| `KONG_LOG_LEVEL` | not passed (absent from 140-151) | no |
| `OPENAI_UPSTREAM_URL` | `${OPENAI_UPSTREAM_URL:-}` (145) | no |
| `EMBED_MODEL` | literal `text-embedding-3-small` (151) | pass-through `EMBED_MODEL:` (38), merged at 165 (migrate) and 182 (api) |

No service has `env_file`. So a shell or `.env` `KONG_LOG_LEVEL` never reaches kong; only `docker run -e`, an override file or a task env can set it.

Compose rules:
- `${VAR:-default}`: "value of `VAR` if set and non-empty, otherwise `default`" (https://docs.docker.com/reference/compose-file/interpolation/).
- A bare key under `environment` takes the shell value, else the `.env` value; with neither it is not set (https://docs.docker.com/compose/how-tos/environment-variables/envvars-precedence/; the fetch tool's summary of the table).
- Shell beats `--env-file`, which replaces `.env` (https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/).

Settings side: `env_ignore_empty` defaults to False (pydantic-settings 2.16.4 as in `poetry.lock:2313`, `main.py:180`), and `embed_model` is not in the `_not_blank` list (`backend/src/config.py:214-226`).

| `EMBED_MODEL` | kong (after the change) | api today | api with `_not_blank` |
|---|---|---|---|
| unset | default | default (`config.py:170`) | default |
| empty | default | `""`, boots (silent mismatch) | fails boot |
| blank (spaces) | exits: character check (line 41) | boots with spaces | fails boot |

`migrate` shares `x-backend-env` and loads Settings, so "fails boot" stops the stack at migrate. `ANSWER_MODEL` behaves like this today.

### Callers against the new checks

| Caller | Sets | Refused? |
|---|---|---|
| `tests/kong/check_kong.sh:22-24` | unsets `OPENAI_UPSTREAM_URL`, `EMBED_MODEL`, `KONG_LOG_LEVEL` | no |
| `check_kong.sh:170-175` | upstream `https://openai-stub:8443`, `https://openai-wrong:8443` | no |
| `tests/kong/docker-compose.stub.yml:11` | upstream `http://openai-stub:8080` | no |
| `docker-compose.yml`, `docker-compose.override.yml` | no `KONG_LOG_LEVEL` (override's `LOG_LEVEL: debug` is on api, line 13) | no |
| `.github/workflows/*`, `kong/Dockerfile:11-23`, `docs/`, `README.md` | no `KONG_LOG_LEVEL` (grep of the whole worktree hits only entrypoint.sh, check_kong.sh, test_render.py) | no |
| `.env.example:66` | `OPENAI_UPSTREAM_URL=` (empty) | no |
| `tests/kong/test_render.py:156,192,201` | `debug` and bad URLs, which must be refused; the stub URL | no |

`.env.integration` has no `EMBED_MODEL`, and `check_kong.sh:40-41` uses it with `--env-file`, so a developer's `.env` does not change `http_cases.py:77` (hard-coded `text-embedding-3-small`).

### gzip on `/llm/embeddings`

- `kong.yml.tmpl:52` removes `Accept-Encoding` and adds `Accept-Encoding:gzip`.
- `ai-proxy` then sends `gzip, identity` upstream (`openai.lua:186`, 3.9.5 source copied to `E2-T5/research/probe/kong-config/src/llm/drivers/openai.lua`).
- Measured in `E2-T5/research/kong-config.md:33-43`: the plugin line decides the reply; with it every caller gets `Content-Encoding: gzip`, also one that did not ask; without it the reply is cut with status 200.
- End-to-end test: `case_gzip` (`http_cases.py:209-226`), run by `check_kong.sh:108-110`, CI job `kong-integration`. It sends none, identity and gzip, gunzips if needed and asserts 1024 numbers. It does not assert the reply's encoding; it fails on a cut body. Also `case_headers:159-160` (stub asked for gzip) and `test_render.py:112-114` (config).
- It uses the stdlib client and the stub. The client-side gzip test of D13 (`EmbedClient`) belongs to the client part.

## For the plan

### 1. `kong/entrypoint.sh` (smallest change)

After line 41:
```sh
case "$embed" in *__*) fail "EMBED_MODEL holds __, the mark of a template placeholder" ;; esac
```
After line 44:
```sh
case "$upstream" in *__*) fail "OPENAI_UPSTREAM_URL holds __, the mark of a template placeholder" ;; esac
```
Replace lines 52-53:
```sh
# request-transformer writes the header it adds, key included, to the debug log. An allow-list,
# because Kong trims the value: "debug " is debug.
case "${KONG_LOG_LEVEL:-notice}" in
  info | notice | warn | error | crit | alert | emerg) ;;
  *) fail "KONG_LOG_LEVEL must be info, notice, warn, error, crit, alert or emerg (debug logs the key)" ;;
esac
```
- Unset and empty pass, as today. `debug`, `debug `, ` debug`, `DEBUG`, `notice ` and any other word are refused.
- Do not put the `__` test into `check_chars`: line 23 uses it for the keys, and a real key may hold `__`.
- Messages name the variable and never the value (line 16). All checks stay before line 73, so no file is written.

### 2. `tests/kong/test_render.py`

Replace `test_debug_log_level_refused` (154-160):
```python
    def test_debug_log_level_refused(self) -> None:
        self.config()
        for value in ("debug", "debug ", " debug", "DEBUG", "verbose"):
            with self.subTest(level=value):
                result, out = self.render(KONG_LOG_LEVEL=value)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("KONG_LOG_LEVEL", result.stderr)
                for secret in (OPENAI, PRIMARY):
                    self.assertNotIn(secret, result.stdout + result.stderr)
                self.assertFalse(out.exists())
        for value in ("", "info", "notice", "warn", "error", "crit", "alert", "emerg"):
            with self.subTest(level=value):
                self.config(KONG_LOG_LEVEL=value)
```
Add:
```python
    def test_placeholder_in_value_refused(self) -> None:
        self.config()
        for marker in ("__OPENAI_API_KEY__", "__KONG_LLM_API_KEY__"):
            for name, value in (("EMBED_MODEL", marker), ("OPENAI_UPSTREAM_URL", f"http://{marker}")):
                with self.subTest(name=name, value=value):
                    result, out = self.render(**{name: value})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(name, result.stderr)
                    for secret in (OPENAI, PRIMARY):
                        self.assertNotIn(secret, result.stdout + result.stderr)
                    self.assertFalse(out.exists())
```
`render()` builds the env from `PATH` plus demo values (lines 50-52), so a real key in the shell cannot reach test output.

`test_compose_model_env` (223-237): delete line 237 `self.assertIn("EMBED_MODEL: text-embedding-3-small", lines)` and add `("EMBED_MODEL", "text-embedding-3-small"),` to the tuple of lines 230-235, so it expects `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}`.

### 3. `tests/ci/test_ci_workflow.py`

Today (227-229), three substring checks that a commented line satisfies:
```
227         self.assertIn('python -m unittest discover -s tests/kong -p "test_*.py"', block)
228         self.assertIn("bash tests/kong/check_kong.sh config", block)
229         self.assertIn("bash tests/kong/check_kong.sh http", job_block("kong-integration"))
```
Replace with exact-line anchors (they match `ci-kong.yml:46, 47, 56`):
```python
        for job, command in (
            ("kong-config", 'python -m unittest discover -s tests/kong -p "test_*.py"'),
            ("kong-config", "bash tests/kong/check_kong.sh config"),
            ("kong-integration", "bash tests/kong/check_kong.sh http"),
        ):
            self.assertRegex(job_block(job), rf"(?m)^      - run: {re.escape(command)}$", command)
```
Keep line 226 (already anchored). Do not copy the `not_comment` prefix of line 216: it still passes `- run: true # bash tests/kong/check_kong.sh http`. The three patterns above are all the kong command checks; other `assertIn` command checks in the file are outside D16.

### 4. Config, env, compose, checks

`backend/src/config.py`
- 170: default `text-embedding-3-small`.
- 167-169: replace `voyage_max_attempts`, `voyage_backoff_ms` with `embed_max_attempts` (`EMBED_MAX_ATTEMPTS`, 3, `ge=1, le=10`) and `embed_backoff_ms` (`EMBED_BACKOFF_MS`, 100, `ge=0`). Fix the Voyage and S-V1 comments at 163-164 and 173-174.
- 214-226: add `"embed_model"` to `_not_blank`.
- Do not add EMBED_MODEL to `LIFECYCLE_TABLE` or `model_lifecycle.py:69-72` (chat models only).

`.env.example` (109-120): `EMBED_MODEL=text-embedding-3-small` with a comment "api and kong both read it"; delete `VOYAGE_MAX_ATTEMPTS`, `VOYAGE_BACKOFF_MS` (113-114); add `EMBED_MAX_ATTEMPTS=3`, `EMBED_BACKOFF_MS=100`.

`docker-compose.yml`: delete 36-37; add `EMBED_MAX_ATTEMPTS:` and `EMBED_BACKOFF_MS:` beside 38-42; keep 38; line 151 becomes `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}`.

`backend/tests/test_settings.py`
- `KONG_ONLY_KEYS` (28-34) does not hold `EMBED_MODEL`: no change there.
- There are no cases for the two removed keys in this file (grep: only `unit/test_voyage_embed.py:98`, deleted by the ticket).
- Add `"EMBED_MODEL"` to the list at line 56 (`test_empty_value_rejected`), and one test: model `text-embedding-3-small`, attempts 3, backoff 100, `_env_example()["EMBED_MODEL"]` equal to the default.

`backend/tests/conftest.py` `TEST_ENV` (21-40) and `.env.integration`: no change (the fixture at 163-171 deletes every Settings alias, all new keys have defaults).

`backend/tests/test_no_hardcoded_models.py`: `text-embedding-` is allowed in the default, because line 17 skips `config.py` (and `llm_gateway/prices.py`). Any other `backend/src/**/*.py` line with it fails, comments too. `.env.example`, compose and `backend/migrations/` are not scanned.

`tests/compose/check_compose.sh`, after line 92, before the `RUNTIME` exit of line 94:
```bash
# One shared EMBED_MODEL: a shell value reaches both. Prints the two values only, never the config,
# which holds kong's OpenAI key.
EMBED_MODEL=probe-embed-model docker compose --env-file "$ENV_FILE" config --format json | python3 -c '
import json, sys
services = json.load(sys.stdin)["services"]
got = {n: (services[n].get("environment") or {}).get("EMBED_MODEL") for n in ("api", "kong")}
if set(got.values()) != {"probe-embed-model"}:
    sys.exit("EMBED_MODEL: %s" % got)
' || fail "api and kong do not share EMBED_MODEL"
echo "ok: api and kong share EMBED_MODEL"
```
Restoring the literal makes it fail: a literal is not interpolated, so kong stays `text-embedding-3-small` while api gets `probe-embed-model`. The shell value beats the `EMBED_MODEL` line that `check.env` copies from `.env.example`. It also fails if line 38 is removed (api gets `None`).

### Traps

- `test_compose_model_env` breaks as soon as line 151 changes (E2-T5 note).
- A local `.env` with `EMBED_MODEL=voyage-4` now reaches kong too (the literal hid it); update it, as the ticket says.
- `ci-kong` runs for this ticket (`ci_gate.py:18-22`: any path outside `frontend/`, `docs/` and `*.md`).

## Decisions

1. Keep the api pass-through and add `embed_model` to `_not_blank` (same behaviour as `ANSWER_MODEL`; loud, not silent). Alternative, not chosen: the `:-default` expression in `x-backend-env` too.
2. Unset and empty `KONG_LOG_LEVEL` stay accepted (`:-notice` in the test only).
3. Exact-line anchors in the CI test, not the `not_comment` pattern.
4. `__` refusals are two separate lines, so key checks do not change.

## Unverified

- No command was run: the shell snippets, tests and the compose probe are by reading.
- `parse.lua` was read at tag 3.9.1, not 3.9.5; the `"debug "` leak itself was reproduced on the image by the E2-T5 review.
- What Kong does with `KONG_LOG_LEVEL=""` (3.9.1 turns `""` into nil) is not checked; it is today's behaviour and compose never passes it.
- That `docker compose config --format json` shows the pass-through value: from the docs and the pattern of `check_compose.sh:81-88`, not run.
- Real OpenAI gzip: stub only (E9).
- Other env can still change nginx logging (`KONG_NGINX_*`, perhaps `KONG_*_ERROR_LOG`); not checked. `KONG_NGINX_*` is already owned by E7-T8 (`follow-ups/E2-T5-notes-for-later-tickets.md`).
