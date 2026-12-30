# E2-T5 Places outside kong/, tests/kong/ and CI that change with the compose kong service and the dropped Anthropic boot requirement

All paths are relative to `context/.runtime/sde/worktrees/E2-T5`. `.github/`, `tests/ci/`, `docs/ci.md` belong to part repo-ci.

## Answer

Change: `docker-compose.yml`, `.env.example`, `.env.integration`, `backend/src/config.py`, `backend/src/main.py`, `backend/tests/{test_lifespan,test_settings,test_model_lifecycle,test_service_gate}.py`, `tests/compose/check_compose.sh`, `README.md`, `docs/repo-layout.md`.
Tests that break if only source and env change: the two lifespan client tests, `test_missing_key_names_it[ANTHROPIC_API_KEY]`, `test_empty_value_rejected`/`test_placeholder_secret_rejected` stay green but `test_env_example_placeholder_rejected_for_every_secret` (KeyError), `test_missing_anthropic_key_fails_boot`, `test_missing_env_prints_one_line_with_names_and_exits_1`, `test_demo_env_file_boots_settings_without_real_secrets`, `test_voyage_key_loaded`, `test_cognito_keys_loaded` (the ports test).
`make test-integration` will NOT start or build kong (it names its services, Makefile:26), but it DOES need the two new keys in its env file, because compose interpolates the whole file.

## Evidence

### Grep sweep (ANTHROPIC, anthropic, llm_client, REQUIRED_KEYS, SECRET_KEYS, OPENAI_API_KEY, KONG, 8100, ports; excluded kong/, tests/kong/, .github/; hidden files included)

| Hit | Verdict |
|---|---|
| `backend/src/config.py:101` `anthropic_api_key: SecretStr = _env("ANTHROPIC_API_KEY")` | change to `SecretStr \| None`, `default=None` |
| `config.py:102, 236` base URL and its validator; `:201` blank/placeholder validator (`_secret_not_blank` already returns None for None, :208-211) | keep until E2-T6 |
| `backend/src/main.py:9` import, `:74-78` client, `app.state.llm_client`, log `llm_client_initialized` | delete (no other reader of `llm_client` in `src/`) |
| `docker-compose.yml:15-16` `ANTHROPIC_API_KEY: ${...:?}`, `ANTHROPIC_BASE_URL` | delete |
| `.env.example:58-59` | delete; `:57` "# LLM" block gets the kong keys |
| `.env.integration:30-31` | delete |
| `.env.example:40`, `.env.integration:5-7`, `Makefile:13`, `docker-compose.yml:2`, `:77,94,125,153` (`ports`) | comments/existing ports: add KONG_LLM_HOST_PORT to the lists; blocks not affected |
| `README.md:34` "fill ANTHROPIC_API_KEY" | change (not named by the ticket) |
| `README.md:25` "Anthropic SDK client built at startup"; `:13-16` service list; `:41-43` host port list | change |
| `backend/tests/conftest.py:28` `TEST_ENV["ANTHROPIC_API_KEY"]` | keep until E2-T6 (the key is now optional; conftest `:58-63` is DB only) |
| `backend/tests/test_entrypoint.py:84-89` | not affected: sets `replace_me`, validator stays |
| `backend/tests/docker/check_image.sh:27-28` (anthropic package version), `:128` `-e ANTHROPIC_API_KEY=check-anthropic-key` | keep until E2-T6 (an extra valid key is harmless) |
| `backend/tests/test_settings.py:127-187` (`TestModels.test_defaults`:132, `TestAnthropicBaseUrl`) | keep until E2-T6 |
| `backend/tests/test_lifespan.py`, `test_settings.py:15-25,222-249`, `test_model_lifecycle.py:165-177`, `test_service_gate.py:403` | change (below) |
| `backend/tests/helpers/test_http_replay.py:192` header name | not affected |
| `backend/pyproject.toml:15`, `backend/poetry.lock`, root `poetry.lock` | keep until E2-T6 (lock hash hits are noise) |
| `CLAUDE.md` Anthropic text (`:105` compose service list) | not required |
| `backend/scripts/spikes/*` (s_k1 run.sh/up.sh, s_l1.py, s_e1.py), `tests/spikes/*`, `docs/spikes/*` | not affected, but see port clash |

### Pinned tests

1. `backend/tests/test_lifespan.py:26` `test_lifespan_client_uses_configured_base_url_and_key` (`assert client.api_key == "lifespan-test-key"`, :36) and `:40` `test_lifespan_client_defaults_to_direct_anthropic` (:46). Replace both with `test_starts_without_anthropic_key`: `monkeypatch.delenv("ANTHROPIC_API_KEY")`, `await _enter_lifespan()`. `CUSTOM_BASE_URL` (:10) then unused. The valkey test (:50) stays.
2. `test_settings.py:15-23` `REQUIRED_KEYS` contains `"ANTHROPIC_API_KEY"` (drives `test_missing_key_names_it`:41); `:25` `SECRET_KEYS = ["ANTHROPIC_API_KEY", "DB_PASSWORD"]`. Drop it from both.
3. `test_env_example_placeholder_rejected_for_every_secret` (`test_settings.py:69-75`): parses `.env.example` into a dict and does `for key in SECRET_KEYS: assert values[key].strip().lower() in PLACEHOLDER_SECRETS`. Once the line leaves `.env.example`, `values["ANTHROPIC_API_KEY"]` is a KeyError. Dropping it from `SECRET_KEYS` fixes it; only `DB_PASSWORD=REPLACE_ME` (.env.example:13) is left to check. The new OPENAI/KONG keys are not Settings secrets and are not added.
4. `test_settings.py:222` `TestBootFailure.test_missing_anthropic_key_fails_boot` (`assert "ANTHROPIC_API_KEY" in result.stderr`, :246). Rename `test_missing_db_password_fails_boot`; strip `DB_PASSWORD` at :225-226 and assert it at :246.
5. `test_voyage_key_loaded` (`test_settings.py:252-267`). :258 `read` = every Settings alias; :259 `assert [key for key in keys if key not in read and not key.endswith("_HOST_PORT")] == []`; :260 requires Voyage keys; :262-267 check the optional key. Only :259 breaks: every new kong key in `.env.example` is unread by Settings. Add module-level `KONG_ONLY_KEYS` and `and key not in KONG_ONLY_KEYS`. `KONG_LLM_HOST_PORT` already passes here by suffix.
6. The "ports" test is `test_cognito_keys_loaded` (`test_settings.py:324-340`). :329 `ports = {"POSTGRES_HOST_PORT", "KAFKA_HOST_PORT", "API_HOST_PORT", "VALKEY_HOST_PORT"}`, :330 `assert set(example) - read - ports == set()`. Add `"KONG_LLM_HOST_PORT"` to `ports` and subtract `KONG_ONLY_KEYS`. :333-335 then export every example value and build Settings; unknown env vars are ignored (`extra="ignore"`, config.py:63, also covers a developer's `backend/.env` copy).
   - `KONG_ONLY_KEYS = {OPENAI_API_KEY, KONG_LLM_API_KEY, KONG_LLM_API_KEY_NEXT, KONG_OFFLINE_ROUTE_ENABLED, OPENAI_UPSTREAM_URL, KONG_LLM_RATE_LIMIT_PER_MINUTE, ANSWER_MODEL, DEGRADE_MODEL, AUX_MODEL, OFFLINE_MODEL}`. `EMBED_MODEL` is already a Settings key (.env.example:103): do not add a second line.
7. `test_model_lifecycle.py:162` `test_missing_env_prints_one_line_with_names_and_exits_1`: `:165` removes `ANTHROPIC_API_KEY`, `:177` `assert result.stderr == "model-lifecycle: config invalid: ANTHROPIC_API_KEY\n"`. Use `DB_PASSWORD` in both.
8. `test_service_gate.py:396` `test_demo_env_file_boots_settings_without_real_secrets`: `:403` `assert settings.anthropic_api_key.get_secret_value()` (AttributeError on None): delete. `:407-408` forbid `replace_me` and values starting `sk-`/`pa-`: the demo values in the ticket pass.
9. Unaffected: `test_service_gate.py:341-346` (make plan still `up -d --wait --wait-timeout 300 postgres kafka migrate`), integration test counts (no integration test added).

### tests/compose/check_compose.sh (149 lines, read in full)

- :39-46 env file 1 from `.env.example`; :41 `s/=REPLACE_ME/=check-unused-value/` already fills `OPENAI_API_KEY` and `KONG_LLM_API_KEY` (characters fit `[A-Za-z0-9._-]`). Ports 35432/39092/38000/36379; add `-e 's/^KONG_LLM_HOST_PORT=.*/KONG_LLM_HOST_PORT=38100/'`.
- :131-135 env file 2 from file 1: ports 45432/49092/48000/46379; add 48100. Without both, the second project collides on 8100.
- :50 `nopass.env` is derived from file 1, so it has the new keys; nothing else to do for `:?`. :30-31 `down -v`, :36, :116, :136, :139, :143 all use file 1/2.
- The kong image rejection is at :61 (ticket says 58): `if echo "$images" | grep -Eqi 'redis|langfuse|litellm|kong'; then fail ...`; message :62. Remove `kong` from both and add `grep -q '^FROM kong:3.9.5@sha256:' kong/Dockerfile || fail "kong pin missing"`. (:57 greps only `image:` lines, so a `build:`-only service would likely not trip it anyway.)
- `check_states` :82-99; :89 `for svc in ("postgres", "kafka", "valkey", "api")`: add `"kong"`; text :119 too.
- :65-75 127.0.0.1 binding check covers kong's port automatically.
- :103 stray listeners 5432 6379 8000 9092; adding 8100 is optional (not in ticket).
- :125 alembic pin 0006: not touched by this ticket.
- New OPENAI check: put it in the static part, before the `RUNTIME` exit at :78, so it runs without a daemon:

```bash
openai_only_kong() { python3 -c '
import json, sys
services = json.load(sys.stdin)["services"]
bad = [n for n, s in services.items() if n != "kong" and "OPENAI_API_KEY" in (s.get("environment") or {})]
sys.exit("OPENAI_API_KEY in: %s" % ", ".join(bad) if bad else 0)'; }
compose config --format json | openai_only_kong || fail "OpenAI key outside kong"
```

- Proof that it fails (self-test in the script, or by hand with `RUNTIME=0` after adding the line to api): write `$WORK/leak.yml` with `services: {api: {environment: {OPENAI_API_KEY: leak}}}`, run `docker compose -p "$PROJECT" --env-file "$ENV_FILE" -f docker-compose.yml -f "$WORK/leak.yml" config --format json | openai_only_kong` and `fail` if it succeeds. Explicit `-f` overrides CI's `COMPOSE_FILE`. The check matches the key NAME (ticket wording), not a renamed variable carrying the value.
- Shell variables beat `--env-file` (compose e2e `TestEnvPriority`, docker/compose main): an exported real `OPENAI_API_KEY` reaches the kong container in this check. The script makes no `/llm` call.

### Other `docker compose` callers

| Caller | Needs the two keys | Starts kong |
|---|---|---|
| `Makefile:25-27` `deps-up`/`deps-down`; `:69-73` `kafka-stop`/`kafka-start` (ENV_FILE=.env) | yes: an old `.env` without them now fails every command | no (services named) |
| `Makefile:59-62` `test-integration` (.env.integration) | yes, via `.env.integration` | no |
| `backend/tests/helpers/kafka_control.py:70` (`compose_only` tests; env from `Makefile:75` `COMPOSE_ENV_FILES`) | yes, same file | no (kafka only) |
| `tests/compose/check_compose.sh` | yes (from the example) | yes (`up --wait` with no names, :116, :136) |
| `README.md:35` quick start, `:50` `-p finadvisor17 up` | yes | yes, and kong exits if a key is left `REPLACE_ME` (compose `:?` accepts it; entrypoint refuses). README must say to fill both (any `[A-Za-z0-9._-]` demo value) |
| `scripts/check_pg_major.sh:19` | only reads the file; runs no compose | n/a |
| `.claude/settings.json`, `test_kafka_control.py` (faked) | not affected | n/a |
| `.github/workflows/ci-compose.yml` teardown | part repo-ci | |

### Compose facts and style

- Images: only valkey is digest-pinned in compose (`docker-compose.yml:123`); postgres :72 and kafka :92 use tags. Kong uses `build: ./kong` (like `:135`, `:152`), digest in `kong/Dockerfile`.
- `restart:` only `migrate` `"no"` (:137). No `networks:`, `secrets:`, limits or `deploy:` anywhere: secrets are `${KEY:?set KEY in .env}` env. Add none for kong.
- Healthcheck style (:165-174): `test: ["CMD", "kong", "health"]`, `interval: 5s`, `timeout: 5s`, `retries: 10`, `start_period: 10s`.
- "Passed only when set": repo idiom is a bare key in mapping form, `KONG_LLM_API_KEY_NEXT:` (:17-68). docker/compose main (`pkg/compose/convert.go` ToMobyEnv, e2e `TestUnsetEnv`): an entry with no value and no caller value is unset in the container. With `KONG_LLM_API_KEY_NEXT=` empty in the env file it arrives empty; the ticket's entrypoint treats blank as unset.
- `docker-compose.override.yml` touches only `api`: no change.
- kong `environment` (not in `x-backend-env`): `OPENAI_API_KEY`/`KONG_LLM_API_KEY` with `:?`; `KONG_LLM_API_KEY_NEXT:`; `KONG_OFFLINE_ROUTE_ENABLED: ${...:-false}`; `OPENAI_UPSTREAM_URL: ${OPENAI_UPSTREAM_URL:-}`; `KONG_LLM_RATE_LIMIT_PER_MINUTE: ${...:-600}`; four `*_MODEL: ${...:-default}`; `EMBED_MODEL: text-embedding-3-small` literal. Port `"127.0.0.1:${KONG_LLM_HOST_PORT:-8100}:8000"`. api does not `depends_on` kong (ticket).
- Host ports: no other use of 18100/38100/48100 (only hash substrings in poetry.lock). 8100 clashes with `backend/scripts/spikes/s_k1/up.sh:103` (`-p 127.0.0.1:8100:8000`, refuses to start when 8100 is busy, :82-83); a left-over `fa-s-k1-live-kong` would block compose kong. `s_l1.py:33` default `http://127.0.0.1:8100/llm` will now reach compose kong (needs `KONG_LLM_API_KEY`). Container 8100 (status listener) is not published.

### Values

- `docs/spikes/S-L1.md:145` `KONG_LLM_RATE_LIMIT_PER_MINUTE: TBD`; `:147` "While it is TBD, E2-T5 uses 600." Same in decision.md D3 and D15. Use 600 in `.env.example`, compose, entrypoint. Arch 06 :139 says 6000 for the AWS `kong` service (E7, per D3). `test_spike_result_files.py:235` pins the S-L1 line format: do not edit it.
- Models (arch 12:173-174, ticket table): `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna`, `OFFLINE_MODEL=gpt-6.2-sol`, kong `EMBED_MODEL=text-embedding-3-small`.
- The api's `EMBED_MODEL` is still old: `config.py:148` `default="voyage-4"`, `.env.example:103`, passed bare at `docker-compose.yml:36`. Leave it (E2-T8).

## For the plan

- `.env.example`: `OPENAI_API_KEY=REPLACE_ME`, `KONG_LLM_API_KEY=REPLACE_ME`, `KONG_LLM_API_KEY_NEXT=`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `OPENAI_UPSTREAM_URL=`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=600`, four models, `KONG_LLM_HOST_PORT=8100` in the port block. Keys must be uncommented for the KONG_ONLY_KEYS set to mean anything.
- `.env.integration`: `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key`, `KONG_LLM_HOST_PORT=18100`.
- `docs/repo-layout.md`: line 19 (add kong to the stack) plus rows for `kong/` and `tests/kong/` (line 23 area).
- Traps: the ticket's `check_compose.sh` line 58 is now 61; a pre-existing dev `.env` breaks `make deps-up` until the two keys are added.

## Decisions

- decision.md D11/D12 change the Kong config (chat routes on plain services; `*_MODEL` env stays on kong for T15) but not the compose/env list above. D15's apikey stripping and TLS verify are Kong-side (other part); if TLS verify is set as `KONG_NGINX_PROXY_PROXY_SSL_*` env, it may land in `kong/Dockerfile` or compose.

## Unverified

- No command was run (read-only part).
- That a bare `KEY:` resolves from `--env-file` as well as from the shell: the repo relies on it, but the quoted compose sources do not state it for this form. Check: `KONG_LLM_API_KEY_NEXT=x` in a copy of the env file, then `docker compose --env-file <copy> config`.
- That `up <services>` neither builds nor starts unlisted kong (standard compose behaviour, not looked up).
- That `compose config` prints no `image:` for build-only services.
- That `kong health` works as `USER kong` with the env-only setup (Kong part).
