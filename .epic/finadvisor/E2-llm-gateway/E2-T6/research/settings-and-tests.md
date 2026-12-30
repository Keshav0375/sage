# E2-T6 settings change: every place it reaches in Python code and tests

All paths are under `context/.runtime/sde/worktrees/E2-T6/` (read only, nothing was run). `B/` = `backend/`.

## Answer

- Source: only `B/src/config.py` and `B/src/model_lifecycle.py` need edits. `main.py`, `api/probes.py`, `entrypoint.py`, `migrations/env.py` and `retrieval/gate.py` only consume `Settings` and need none. `main.py` no longer has an Anthropic client.
- Tests that change: `conftest.py`, `test_settings.py`, `test_model_lifecycle.py`, `test_probes.py`, `test_entrypoint.py`, `test_lifespan.py`, `test_service_gate.py` (count), `test_no_hardcoded_models.py` (pattern), new `test_import_boundary.py`.
- Required `KONG_LLM_API_KEY` is covered in pytest by one `TEST_ENV` line. Outside pytest it breaks CI `backend-static` / `backend-unit` / `backend-integration` envs and `check_image.sh` (other part).
- The ticket's "E2-T5 already did" list is partly wrong (see Evidence).

## Evidence

### 1. Every removed setting, env name and `claude-` / `anthropic` id

"In scope" = the ticket's `git grep -niE 'anthropic|claude-'` paths include `B/src` but not `B/tests`.

| path:line | what | becomes |
|---|---|---|
| B/src/config.py:22 | `MODEL_LIFECYCLE_SOURCE_URL` = platform.claude.com | `https://platform.openai.com/docs/deprecations` (ticket ASSUMPTION). Must |
| B/src/config.py:33-37 | comment: LLM_MODEL_*, claude-haiku-4-5 | rewrite for `*_MODEL`. Must |
| B/src/config.py:41-46 | 6 claude rows | `gpt-6.1-terra`, `gpt-6-luna`, `gpt-6.2-sol`, no dates. Must |
| B/src/config.py:100 | "# LLM" comment | keep or reword |
| B/src/config.py:101 `anthropic_api_key` / `ANTHROPIC_API_KEY` | field | delete. Must |
| B/src/config.py:102 `anthropic_base_url` / `ANTHROPIC_BASE_URL` | field | delete (`kong_llm_base_url` replaces it). Must |
| B/src/config.py:103-106 `llm_model_answer\|aux\|judge\|fallback` / `LLM_MODEL_*` | fields | `answer_model`, `aux_model`, `degrade_model`, `offline_model`; no judge. Must |
| B/src/config.py:107 `llm_fallback_enabled` / `LLM_FALLBACK_ENABLED` | field | delete. Must |
| B/src/config.py:201 | `"anthropic_api_key"` in `_secret_not_blank` list | `"kong_llm_api_key"` |
| B/src/config.py:236 | `"anthropic_base_url"` in `_url_safe` list | remove. Do not add the Kong field here |
| B/src/config.py:272-273 | judge-differs rule | delete (`_check_cross_field_rules` keeps Langfuse, Cognito, JWKS) |
| B/src/model_lifecycle.py:24 | comment names LLM_MODEL_JUDGE | e.g. LANGFUSE_SECRET_KEY (stale text, not matched by the grep) |
| B/src/model_lifecycle.py:67 | docstring "fallback counts even while disabled" | reword |
| B/src/model_lifecycle.py:68-73 | 4 `LLM_MODEL_*` pairs | `("ANSWER_MODEL", answer_model)`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`. Must |
| B/tests/conftest.py:28 | `ANTHROPIC_API_KEY` in TEST_ENV | `"KONG_LLM_API_KEY": "unit-kong-llm-key"`. Must (every test) |
| B/tests/conftest.py:55 | comment "(Anthropic)" | "(OpenAI)". Must per ticket, not for the build |
| B/tests/test_lifespan.py:23-30 | test uses the key and attribute | delete the test. Must (breaks) |
| B/tests/test_settings.py:140-198 | TestModels, TestAnthropicBaseUrl | see section 2. Must |
| B/tests/test_settings.py:238, :261 | `ANTHROPIC_API_KEY` in boot test | still passes; `absent = {"DB_PASSWORD"}`, drop :261. Optional (tidy) |
| B/tests/test_model_lifecycle.py:18-20, :47-225 | claude ids, LLM_* keys | section 2. Must |
| B/tests/test_model_lifecycle.py:165 | `ANTHROPIC_API_KEY` in `absent` | still passes; drop. Optional |
| B/tests/test_probes.py:22-24, :112, :127, :172, :270, :286 | claude ids, LLM_* | section 2. Must |
| B/tests/test_entrypoint.py:84, :89, :98-105 | key and judge rule | section 2. Must |
| B/tests/test_service_gate.py:403 | `assert "ANTHROPIC_API_KEY" not in values` | passes. Optional: delete |
| B/tests/integration/test_answer_cache.py:90 | `model="claude-sonnet-5-5"` | optional: opaque cache-key string, outside grep scope |
| B/tests/unit/test_answer_cache_key.py:26, :39 | claude ids | optional: the two values only need to differ |
| B/tests/test_tracing.py:291 | claude id as a span attribute | optional: test data, never reaches Settings |
| B/tests/helpers/test_http_replay.py:192 | `anthropic-api-key` header name | optional: header-scrub data; keep |
| B/tests/test_no_hardcoded_models.py:8 | pattern literal `claude-` | keep the alternative, add the new ones (section 5) |

Not in this change: `judge_model` column (B/migrations/versions/0002_v3_schema.py:268, B/tests/integration/test_v3_schema.py:198,461) is an eval-table column, not the setting. No other `claude`/`anthropic` hit in `B/src`. `B/scripts` has none.

Ticket vs tree (matters to the other part):
- `.github/workflows/ci-backend.yml:37-38, 96-97, 197-198` still set `ANTHROPIC_*`.
- `docker-compose.yml:19-28` and `.env.example:72-76` still hold `LLM_MODEL_*` / `LLM_FALLBACK_ENABLED`.
- `KONG_LLM_BASE_URL` and the effort keys are not in `.env.example`.
- The `test_service_gate.py` assert the ticket calls dropped is still there (:403).
- `.epic/.../research/epico-E2-T6.md` is pre-E2-T5 and no longer matches.

### 2. Test files: exact breaks and smallest fix

**conftest.py**. No test of its own. Change :28 and :55. `settings_env` (:163-174) deletes every Settings alias, then sets TEST_ENV, so new fields are isolated automatically.

**test_settings.py**
| test | why it breaks | fix |
|---|---|---|
| `TestModels::test_defaults` | attributes gone | replace with module-level `test_model_id_defaults` (four defaults, and the same values in `.env.example`) |
| `TestModels::test_judge_equal_to_answer_raises` | rule gone, no error | delete |
| `TestModels::test_validation_error_does_not_echo_secrets` | no error raised | trigger with `monkeypatch.setenv("LANGFUSE_ENABLED", "true")` |
| `TestAnthropicBaseUrl::test_accepted[*]` | attribute gone | retarget the class to `VOYAGE_BASE_URL` / `voyage_base_url` (keeps `_url_safe` covered, incl. 127.0.0.1 and ::1) |
| `TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[*]` | env ignored (`extra="ignore"`) | same retarget |
| `test_voyage_key_loaded`, `test_cognito_keys_loaded` | break only if `.env.example` keeps `LLM_MODEL_*`/`LLM_FALLBACK_ENABLED` after the fields go | other part deletes those lines |

Additions: `"KONG_LLM_API_KEY"` to `REQUIRED_KEYS` (:15) and `SECRET_KEYS` (:24); `test_env_example_kong_url`; `test_kong_url_http_hosts`. Also assert the effort and token defaults.
`SECRET_KEYS` then drives: empty, placeholder, `.env.example` placeholder (`.env.example:63` is `REPLACE_ME`, passes), repr, boot-stderr checks.

**test_model_lifecycle.py**. How to get ids after the change: `LIFECYCLE_TABLE` is the same dict object in `config` and `model_lifecycle` (model_lifecycle.py:20), so in-process:

```python
monkeypatch.setitem(LIFECYCLE_TABLE, RETIRED_ID, ModelLifecycle(RETIRED_ID, retires=date(2026, 6, 15)))
monkeypatch.setitem(LIFECYCLE_TABLE, RETIRING_ID, ModelLifecycle(RETIRING_ID, retires=date(2026, 11, 30)))
monkeypatch.setitem(LIFECYCLE_TABLE, DEPRECATED_ID, ModelLifecycle(DEPRECATED_ID, deprecated_since=date(2026, 10, 15)))
```
with `RETIRED_ID = "test-retired"` and so on (one autouse fixture). Same dates keep every `today=` assertion. A subprocess does not see the patch: use an unknown id there (`ANSWER_MODEL="test-unknown"`, reason `unknown`, fatal).

Fail after the change:
- `TestCheckModels::` `test_retired_answer_model_is_a_fatal_problem`, `test_retired_on_the_retirement_day`, `test_retiring_soon_is_fatal`, `test_warn_window_is_the_settings_knob`, `test_warn_window_boundary_is_inclusive`, `test_disabled_fallback_is_still_checked` (delete), `test_judge_model_is_checked` (delete), `test_unknown_model_id_is_fatal`, `test_deprecated_without_retirement_date_warns`, `test_each_bad_key_is_reported_once` (use ANSWER_MODEL and OFFLINE_MODEL).
- `TestCli::` `test_retired_model_exits_1_and_names_the_key` (unknown id; rename, fix comment :128), `test_retiring_soon_exits_1`, `test_deprecated_without_date_exits_0_but_prints_the_key`.
- `TestCliConfigErrors::test_cross_field_error_names_the_variables`: set `LANGFUSE_ENABLED=true`; expected stderr is exactly `"model-lifecycle: config invalid: LANGFUSE_ENABLED, LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY\n"` (order from the message at config.py:285 and `ENV_NAME`, model_lifecycle.py:25).
- `TestModuleEntryPoint::test_running_as_main_exits_with_the_check_result`: unknown id (or the setitem; `src.config` stays imported under runpy).
- `TestLifecycleTableInConfig::test_table_lives_in_config_and_covers_the_default_models`: loop over the four new fields.

Pass but become empty if only renamed by half: `test_retiring_model_outside_the_window_is_clean`, `TestCli::test_retiring_model_outside_window_exits_0` (both need the new key plus the setitem).

Subprocess env: `_run_cli` (:33-42) passes `{**os.environ, **env}`; `os.environ` already carries TEST_ENV from the autouse fixture, so TEST_ENV covers the new required key. `test_missing_env_prints_one_line...` (:162-178) keeps the key, so stderr still names only `DB_PASSWORD`.

**test_probes.py**. Same setitem fixture. Fail: `test_readyz_fails_on_retired_model_and_healthz_stays_up`, `test_readyz_reports_both_failures`, `test_readyz_model_check_uses_utc_today[2026-11-15-503]`, `test_app_starts_with_retired_model_and_readyz_reports_it`. Vacuous pass: `test_readyz_ok_when_model_only_deprecated`, `...uses_utc_today[2026-01-01-200]`. Env name `LLM_MODEL_ANSWER` -> `ANSWER_MODEL`, `LLM_MODEL_AUX` -> `AUX_MODEL`. `DEGRADE_MODEL` and `AUX_MODEL` share `gpt-6-luna`: one table row.
`test_probes_integration.py` expects `models: ok` (:48): passes only if all defaults are in the table.

**test_entrypoint.py**
- `test_invalid_config_logs_field_names_and_types_but_never_values` (:80): use `KONG_LLM_API_KEY` = `replace_me` (type `value_error`) at :84 and :89.
- `test_config_errors_names_model_level_errors_settings` (:95): replace :98-99 with `LANGFUSE_ENABLED=true`, change the `pytest.fail` text. Result stays `[{"field": "settings", "type": "value_error"}]`.
- `test_migrate_against_closed_port...` (:216, subprocess, inherits os.environ): unaffected.

**test_lifespan.py**. `test_starts_without_anthropic_key` fails: `delenv` of an unset name raises, and the attribute is gone. Delete it (`test_lifespan_puts_one_valkey_client...` stays).

**test_no_hardcoded_models.py**: passes unchanged; extend (section 5).

**Spike tests** (`tests/spikes/test_s_l1_script.py:31-32`, `test_s_e1_script.py:25-26`): TEST_ENV will now set `KONG_LLM_API_KEY`, but both already `delenv(..., raising=False)`. No change expected (not run).

**test_gate.py:156-186** runs `check_gate_committed.py` as a subprocess; it inherits TEST_ENV. No change.

### 3. New keys (config.py)

| env | field | type | default | validators |
|---|---|---|---|---|
| `KONG_LLM_BASE_URL` | `kong_llm_base_url` | `str` | `http://localhost:8000/llm` | new Kong URL validator (not `_url_safe`) |
| `KONG_LLM_API_KEY` | `kong_llm_api_key` | `SecretStr`, required | none | `_secret_not_blank` (:199) and `_header_safe` (:227, today voyage only) |
| `ANSWER_MODEL` | `answer_model` | `str` | `gpt-6.1-terra` | `_not_blank` |
| `DEGRADE_MODEL` | `degrade_model` | `str` | `gpt-6-luna` | `_not_blank` |
| `AUX_MODEL` | `aux_model` | `str` | `gpt-6-luna` | `_not_blank` |
| `OFFLINE_MODEL` | `offline_model` | `str` | `gpt-6.2-sol` | `_not_blank` |
| `LLM_REASONING_EFFORT` | `llm_reasoning_effort` | `str` | `none` | `_not_blank` |
| `OFFLINE_REASONING_EFFORT` | `offline_reasoning_effort` | `str` | `low` | `_not_blank` |
| `ANSWER_MAX_COMPLETION_TOKENS` | `answer_max_completion_tokens` | `int`, `gt=0` | `1200` | field constraint |

`_not_blank` is the list at config.py:192. `str` rather than `Literal` for effort, and no upper bound on tokens: ASSUMPTION. Field names are the lower-case env names (matches the ticket's `kong_llm_base_url`).
`_header_safe` checks the stripped value while the raw value is stored (:229-234): a key with a trailing newline passes boot. The transport should strip before putting it in `apikey` (ASSUMPTION).

**Every place that builds Settings, and whether the new required key breaks it**

| place | gets env from | action |
|---|---|---|
| B/src/main.py:48, src/entrypoint.py:99, src/model_lifecycle.py:96 | process env / `backend/.env` | runtime needs the key (a local `.env` too) |
| B/migrations/env.py:28, versions/0003_roles_rls.py:250 (`jobs migrate`, `alembic`) | same | same |
| B/src/retrieval/gate.py:67 `default_config()` | same | same |
| B/scripts/check_gate_committed.py:22 | process env | CI `backend-static` env needs it |
| B/tests/conftest.py:177-188 `_migrate_env` | TEST_ENV | covered |
| B/tests/test_migrations.py:110-122 `_settings_env` (also `integration/test_rls_roles.py:244, :288, :326`) | TEST_ENV | covered |
| B/tests/integration/test_principal.py:59-70 | autouse env plus overrides | covered |
| test_service_gate.py:88 `_subprocess_env`, test_settings.py:239, test_model_lifecycle.py:38/:166, test_entrypoint.py:224, test_gate.py:158 | `os.environ` (holds TEST_ENV) | covered |
| test_service_gate.py:396 (`.env.integration`) | `.env.integration:32` has the demo key | covered |
| all other `Settings(...)` in tests | autouse `settings_env` | covered |
| `.github/workflows/ci-backend.yml:29-38, 96-97, 185-198` | workflow env | must add `KONG_LLM_API_KEY: ci-unused-kong-key` (other part). :71 runs `model_lifecycle`, :78 `check_gate_committed`, :242 `jobs migrate` |
| B/tests/docker/check_image.sh:126-130 `migrate_env` | `-e` list | add `-e KONG_LLM_API_KEY=check-kong-key` (other part); :28 imports `anthropic`, :128 passes its key |
| docker-compose `x-backend-env` (migrate, api) | compose | other part; `ci-compose.yml:50` already sets the key |

`backend/scripts/spikes/*` read `os.environ` directly and build no Settings. `Makefile:47-58` exports only DB, Kafka, Valkey keys to pytest, which TEST_ENV covers.

### 4. URL rule, `KONG_LLM_BASE_URL` only

Today `_url_safe` (config.py:236-255): http/https, host required, no userinfo, `http` only for `LOCAL_HTTP_HOSTS` = `localhost, 127.0.0.1, ::1` (:16). Arch 06 line 137: "accepts `http` only for `localhost`, the compose and `kind` service names of Kong, and `internal-*.elb.amazonaws.com`; every other host needs `https`."

Design: move the body of `_url_safe` into one helper that takes an `http_ok(host) -> bool`; `_url_safe` passes `LOCAL_HTTP_HOSTS.__contains__`, the Kong validator passes:

```python
KONG_HTTP_HOSTS = frozenset({"localhost", "kong"})
INTERNAL_ALB_HOST = re.compile(r"internal-[a-z0-9-]+\.[a-z0-9-]+\.elb\.amazonaws\.com")
# host in KONG_HTTP_HOSTS or INTERNAL_ALB_HOST.fullmatch(host)
```
Must be `fullmatch` on `parts.hostname`, never `startswith`/`endswith` alone. The one-region-label shape follows the ticket's example `internal-demo-123.us-east-1.elb.amazonaws.com` (ASSUMPTION).

| input | result (from `urlsplit().hostname`, not run) |
|---|---|
| `http://LOCALHOST/llm`, `http://KONG/llm`, upper-case ALB | accept: `hostname` is lower-cased |
| `http://localhost./llm`, ALB with trailing dot | reject (fails closed; ASSUMPTION that this is fine) |
| `http://internal-x.elb.amazonaws.com.evil.com` | reject (fullmatch) |
| `http://internal-a.evil.com` | reject |
| `http://demo-1.us-east-1.elb.amazonaws.com`, `http://kong.example.com`, `http://example.com` | reject (ticket AC) |
| `http://kong@evil.com`, `https://u:p@kong/llm` | reject (userinfo, any scheme); error never echoes the value |
| `http://127.0.0.1:8100`, `http://[::1]:8100` | reject under the ticket list |
| `https://` anything with a host | accept |
| `.../llm/` | accept; `f"{base}/{role}"` would give `//answer`, so transport does `rstrip("/")` (ASSUMPTION); do not rewrite the setting, the AC compares values |

Optional hardening (ASSUMPTION, not in ticket): reject query/fragment, and touch `parts.port` inside the `try` as `_valkey_url_safe` does (:262).

**Ticket list vs LOCAL_HTTP_HOSTS**
- Ticket/arch list (localhost, kong, ALB), recommended: breaks no existing test, since the field is new and `_url_safe` stays as it is for voyage, JWKS. Trap: a stub-Kong test must use `http://localhost:<port>/llm`, not `http://127.0.0.1:<port>`. If the stub binds only 127.0.0.1, that `localhost` reaches it is UNVERIFIED.
- Union with 127.0.0.1 and ::1: contradicts arch 06 ("every other host needs https"); no AC test would fail, because none lists a loopback IP. Reusing `LOCAL_HTTP_HOSTS | {"kong"}` is therefore an arch deviation that tests would not catch.

Existing `_url_safe` expectations (test_settings.py:163-200): accept https any host, `http://localhost[:port]`, `http://127.0.0.1:9000`, `http://[::1]:9000`; reject other http, `localhost.evil.com`, `ftp://`, no scheme, empty host, userinfo.

### 5. Guards

**KONG_ONLY_KEYS** (test_settings.py:27-38) now: `OPENAI_API_KEY, KONG_LLM_API_KEY, KONG_LLM_API_KEY_NEXT, KONG_OFFLINE_ROUTE_ENABLED, OPENAI_UPSTREAM_URL, KONG_LLM_RATE_LIMIT_PER_MINUTE, ANSWER_MODEL, DEGRADE_MODEL, AUX_MODEL, OFFLINE_MODEL`.
Leave (become fields): `KONG_LLM_API_KEY, ANSWER_MODEL, DEGRADE_MODEL, AUX_MODEL, OFFLINE_MODEL`.
Stay: `OPENAI_API_KEY, KONG_LLM_API_KEY_NEXT, KONG_OFFLINE_ROUTE_ENABLED, OPENAI_UPSTREAM_URL, KONG_LLM_RATE_LIMIT_PER_MINUTE`.
Guards at :274-276 and :348: every `.env.example` key is a field, a `*_HOST_PORT` or in this set; every member of the set is in `.env.example`. The reverse (field missing from `.env.example`) is not checked.

**test_service_gate.py**: `ADDED_INTEGRATION` (:39-53): kafka_reachable 1, embedding_cache_s3 3, helpers/test_race_harness 1, retrieval_sql 16, v3_schema 6, answer_cache 13, leak_matrix 29, generations 16, rls_roles 22, wrong_cell 2, principal 6 (all under `integration/` except race_harness). Add `"integration/test_llm_gateway_stub_kong.py": 1` (more if the file has more tests or params).
Count: `EXPECTED_INTEGRATION_COUNT` (:56) = sum of both dicts; `test_integration_selection_lists_every_former_requires_db_test` (:286) collects `-m integration` and checks total, then per file; `test_compose_only_tests...` (:297) checks total+2.
Other rules the new file touches: `test_unit_selection_has_no_integration_tests` (:275) requires every test under `tests/integration/` to carry the `integration` marker (conftest.py:120 marks unmarked ones `unit`); :220 forbids the string `local`+`dev` in any test file; `scripts/check_no_skips.sh` forbids skips. No rule about required keys.

**test_no_hardcoded_models.py** scans `B/src/**/*.py` except files named `config.py` (:15-17). Grep of `gpt-[0-9]|text-embedding-|DEFAULT_MODEL|JUDGE_MODEL = ` over `B/src`: **no hit**, so the extended pattern passes today. Suggested:
`r"claude-(sonnet|haiku|opus)-[\w.-]+|gpt-\d|text-embedding-|DEFAULT_MODEL = \"claude|JUDGE_MODEL = "`
Trap: no model id in any `llm_gateway/*.py` docstring, comment or default (`prompts/*.md` is not scanned). E2-T7's `prices.py` will need an exemption.

**Import borders** (`tests/unit/test_import_rules.py`, run in `backend-static`): only `src/main.py` and `src/api/` import `src.api`; `llm_gateway` is already known: `llm_gateway` may not import `chat_pipeline`, and `llm_gateway` <-> `retrieval` only through the other's `interfaces` or `types` (:41-48). E2-T6 code must keep to that; `src.config` is free.
Trap for later tickets: :74 lists `from src.llm_gateway.transport import KongTransport` inside `retrieval` as bad, while the E2-T6 ticket says E2-T8 and E2-T9 use `post_json`. They will need injection through a protocol, or a rule change. Not E2-T6's to solve.

New `B/tests/test_import_boundary.py::test_only_transport_calls_kong`: scan every `B/src/**/*.py` for the substring `kong_llm_base_url`; offenders are any file other than `src/config.py` and `src/llm_gateway/transport.py`. Also assert transport.py does contain it, so the scan cannot pass by seeing nothing. (This is a text check, not an import check.)

## For the plan

- Order: config.py and conftest.py together; then model_lifecycle.py; then tests. `.env.example` must lose `LLM_*` model lines in the same commit or two `test_settings.py` guards fail.
- Names: the table in section 3; `KONG_HTTP_HOSTS`, `INTERNAL_ALB_HOST` (suggested).
- `tests/ci/test_ci_workflow.py:126` asserts `LLM_MODEL` is absent from `backend-static`; `KONG_LLM_API_KEY` and `LLM_REASONING_EFFORT` do not contain it.

## Decisions

- Kong URL: separate validator, ticket/arch host list, no loopback IPs.
- `TestAnthropicBaseUrl` retargeted to `VOYAGE_BASE_URL`, not deleted.
- Lifecycle tests use invented ids plus `monkeypatch.setitem`; subprocess tests use an unknown id.
- Claude ids in test data outside the grep scope stay.

## Unverified

- Nothing was executed: break list and URL table come from reading the code.
- Whether `gpt-*` effort values are a closed set (not checked against OpenAI docs; hence `str`).
- How httpx parses hosts compared with `urlsplit` on malformed input.
