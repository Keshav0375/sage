# E2-T5 Kong service in compose (read of origin/master)

Base read with `git show origin/master:<path>` and `git grep -nI <pat> origin/master`. Nothing checked out, fetched or edited. Line numbers are origin/master.

## (1) Do kong/ or tests/kong/ exist?
answer: No. Neither path has any file on origin/master. `git ls-tree -d origin/master` lists only `tests` among the top-level dirs that match `kong|tests`.
evidence: `git ls-tree -r --name-only origin/master kong/` → (empty); `git ls-tree -r --name-only origin/master tests/kong/` → (empty)

## (2) docker-compose.yml
answer: Services are `postgres`, `kafka`, `migrate`, `api`. No `kong` service. x-backend-env has `ANTHROPIC_API_KEY` and `ANTHROPIC_BASE_URL` on lines 14-15. Host ports: postgres `127.0.0.1:${POSTGRES_HOST_PORT:-5432}:5432` (line 77), kafka `127.0.0.1:${KAFKA_HOST_PORT:-9092}` (line 94), api `127.0.0.1:${API_HOST_PORT:-8000}:8000` (line 141).
evidence: docker-compose.yml:14 `  ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:?set ANTHROPIC_API_KEY in .env}`
evidence: docker-compose.yml:15 `  ANTHROPIC_BASE_URL: ${ANTHROPIC_BASE_URL:-https://api.anthropic.com}`
evidence: docker-compose.yml:77 `      - "127.0.0.1:${POSTGRES_HOST_PORT:-5432}:5432"`; :94 `      - "127.0.0.1:${KAFKA_HOST_PORT:-9092}:${KAFKA_HOST_PORT:-9092}"`; :141 `      - "127.0.0.1:${API_HOST_PORT:-8000}:8000"`
x-backend-env keys (lines 7-67, in order): DB_HOST, DB_PORT, PORT, DB_NAME, DB_POOL_SIZE, DB_STATEMENT_TIMEOUT_MS, ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, ENV_PROFILE, DB_CONNECT_TIMEOUT_S, HOME_CELL, LLM_MODEL_ANSWER, LLM_MODEL_AUX, RERANK_MODEL, RERANK_TIMEOUT_MS, RERANK_TOP_N, GATE_SCORE_MIN, GATE_GAP_MIN, LLM_MODEL_JUDGE, LLM_MODEL_FALLBACK, LLM_FALLBACK_ENABLED, MODEL_RETIRE_WARN_DAYS, VOYAGE_API_KEY, VOYAGE_BASE_URL, VOYAGE_MAX_ATTEMPTS, VOYAGE_BACKOFF_MS, EMBED_MODEL, EMBED_DIM, EMBED_BATCH_SIZE, EMBED_QUERY_TIMEOUT_MS, EMBED_DOCUMENT_TIMEOUT_S, PERSIST_BUCKET, S3_TIMEOUT_S, S3_MAX_ATTEMPTS, LANGFUSE_ENABLED, LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, READINESS_TIMEOUT_S, READINESS_CACHE_TTL_S, RRF_K, HNSW_EF_SEARCH, RETRIEVAL_TIMEOUT_MS, RETRIEVAL_LEG_LIMIT, RETRIEVAL_CANDIDATE_LIMIT, PII_MODE, ANSWER_CACHE_TTL_S, COGNITO_USER_POOL_ID, COGNITO_APP_CLIENT_ID, COGNITO_REGION, COGNITO_JWKS_URL, JWKS_CACHE_TTL_S, JWKS_STALE_TTL_S, JWKS_REFRESH_COOLDOWN_S, JWKS_TIMEOUT_S, JWKS_FETCH_ATTEMPTS, JWKS_RETRY_BACKOFF_S, PRINCIPAL_CACHE_TTL_S, PRINCIPAL_CACHE_MAX_ENTRIES.

## (3) .env.example and .env.integration
answer: `.env.example` has the ANTHROPIC_ lines at 52-53 and VOYAGE_ lines at 93-98 (VOYAGE_API_KEY, VOYAGE_BASE_URL, VOYAGE_MAX_ATTEMPTS, VOYAGE_BACKOFF_MS, EMBED_MODEL, EMBED_DIM, EMBED_BATCH_SIZE, EMBED_QUERY_TIMEOUT_MS, EMBED_DOCUMENT_TIMEOUT_S), and no kong key at all. Its keys in order: ENV_PROFILE, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, FA_OWNER_PASSWORD, FA_APP_PASSWORD, FA_WORKER_PASSWORD, FA_EVAL_PASSWORD, DB_POOL_SIZE, DB_STATEMENT_TIMEOUT_MS, DB_CONNECT_TIMEOUT_S, RRF_K, HNSW_EF_SEARCH, RETRIEVAL_TIMEOUT_MS, RETRIEVAL_LEG_LIMIT, RETRIEVAL_CANDIDATE_LIMIT, PORT, HOME_CELL, POSTGRES_HOST_PORT, KAFKA_HOST_PORT, API_HOST_PORT, ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, LLM_MODEL_ANSWER, LLM_MODEL_AUX, LLM_MODEL_JUDGE, LLM_MODEL_FALLBACK, LLM_FALLBACK_ENABLED, MODEL_RETIRE_WARN_DAYS, RERANK_MODEL, RERANK_TIMEOUT_MS, RERANK_TOP_N, COGNITO_USER_POOL_ID, COGNITO_APP_CLIENT_ID, COGNITO_REGION, COGNITO_JWKS_URL, JWKS_CACHE_TTL_S, JWKS_STALE_TTL_S, JWKS_REFRESH_COOLDOWN_S, JWKS_TIMEOUT_S, JWKS_FETCH_ATTEMPTS, JWKS_RETRY_BACKOFF_S, PRINCIPAL_CACHE_TTL_S, PRINCIPAL_CACHE_MAX_ENTRIES, VOYAGE_API_KEY, VOYAGE_BASE_URL, VOYAGE_MAX_ATTEMPTS, VOYAGE_BACKOFF_MS, EMBED_MODEL, EMBED_DIM, EMBED_BATCH_SIZE, EMBED_QUERY_TIMEOUT_MS, EMBED_DOCUMENT_TIMEOUT_S, PERSIST_BUCKET, S3_TIMEOUT_S, S3_MAX_ATTEMPTS, LANGFUSE_ENABLED, LANGFUSE_HOST, LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_PROMPT_TIMEOUT_S, READINESS_TIMEOUT_S, READINESS_CACHE_TTL_S, ANSWER_CACHE_TTL_S, PII_MODE (commented test-only keys REPLACE_ME-free: REQUIRE_SERVICES, KAFKA_BOOTSTRAP, KAFKA_ADMIN_TIMEOUT_S, REPLAY_*, RACE_STEP_TIMEOUT_S, KAFKA_COMPOSE, KAFKA_DOCKER_TIMEOUT_S, COMPOSE_WAIT_TIMEOUT_S are commented out).
evidence: .env.example:52 `ANTHROPIC_API_KEY=REPLACE_ME`; :53 `ANTHROPIC_BASE_URL=https://api.anthropic.com`; :93 `VOYAGE_API_KEY=REPLACE_ME`; :97 `EMBED_MODEL=voyage-4`
`.env.integration` (the whole file is 34 lines): ENV_PROFILE, DB_HOST, DB_PORT=15432, DB_NAME, DB_USER, DB_PASSWORD, FA_OWNER/APP/WORKER/EVAL_PASSWORD, DB_POOL_SIZE, DB_STATEMENT_TIMEOUT_MS, DB_CONNECT_TIMEOUT_S, PORT, POSTGRES_HOST_PORT=15432, KAFKA_HOST_PORT=29092, API_HOST_PORT=18000, ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, LANGFUSE_ENABLED, PII_MODE. It has no VOYAGE_ line.
evidence: .env.integration:29 `ANTHROPIC_API_KEY=demo-anthropic-api-key`; :30 `ANTHROPIC_BASE_URL=https://api.anthropic.com`
evidence: .env.integration (grep VOYAGE_) → no match

## (4) backend/src/config.py
answer: `anthropic_api_key` is a required `SecretStr` (no default). Its validator is `_secret_not_blank` (shared with db_password and the fa_* passwords), which rejects blank and PLACEHOLDER_SECRETS. `llm_model_*` fields are `llm_model_answer`, `llm_model_aux`, `llm_model_judge`, `llm_model_fallback`, all `str` with defaults; the cross-field validator requires judge != answer.
evidence: config.py:101 `    anthropic_api_key: SecretStr = _env("ANTHROPIC_API_KEY")`
evidence: config.py:102 `    anthropic_base_url: str = _env("ANTHROPIC_BASE_URL", default="https://api.anthropic.com")`
evidence: config.py:103-106 `llm_model_answer` (default "claude-sonnet-5-5"), `llm_model_aux` ("claude-haiku-5-5"), `llm_model_judge` ("claude-haiku-5-5"), `llm_model_fallback` ("claude-sonnet-4-6")
evidence: config.py:197-199 `@field_validator("db_password", "anthropic_api_key", "fa_owner_password", ...` ; config.py:207 `def _secret_not_blank(...)`; config.py:213 `if secret.lower() in PLACEHOLDER_SECRETS:`
evidence: config.py:234 `@field_validator("anthropic_base_url", "voyage_base_url", "cognito_jwks_url", mode="after")` (`_url_safe`)
evidence: config.py:257 `if self.llm_model_judge == self.llm_model_answer:`
Note: `anthropic_base_url` has no `_url_safe`-free path; it is in the https validator at config.py:234.

## (5) backend/src/main.py
answer: `lifespan` builds the Anthropic client after the PII redactor, at lines 73-77, and logs `llm_client_initialized`; `import anthropic` is line 9. The lifespan then sets `app.state.tracer` (line 79).
evidence: main.py:9 `import anthropic`
evidence: main.py:73 `    app.state.llm_client = anthropic.AsyncAnthropic(`; :74 `        api_key=settings.anthropic_api_key.get_secret_value(),`; :75 `        base_url=settings.anthropic_base_url,`; :77 `    log.info("llm_client_initialized", base_url=settings.anthropic_base_url)`
evidence: main.py:45 `async def lifespan(app: FastAPI) -> AsyncIterator[None]:`

## (6) Test names
answer: Five of the seven named items exist (see table). Not found: `test_starts_without_anthropic_key`, `test_missing_db_password_fails_boot`, and the `KONG_ONLY_KEYS` name. The ports key test is `test_cognito_keys_loaded`, which is the second `.env.example` key test; it compares against `ports` on line 310. `test_voyage_key_loaded` also excludes `_HOST_PORT` keys (line 259), so it is a second test with the port rule.

| Name in ticket | origin/master |
|---|---|
| test_lifespan.py: both client tests | exists: `test_lifespan_client_uses_configured_base_url_and_key` (test_lifespan.py:26), `test_lifespan_client_defaults_to_direct_anthropic` (:40) |
| test_missing_anthropic_key_fails_boot | exists: test_settings.py:222 `def test_missing_anthropic_key_fails_boot(` (class TestBootFailure, line 221) |
| test_voyage_key_loaded | exists: test_settings.py:252 `def test_voyage_key_loaded(monkeypatch` |
| test_env_example_placeholder_rejected_for_every_secret | exists: test_settings.py:69 `    def test_env_example_placeholder_rejected_for_every_secret(self) -> None:` |
| test_demo_env_file_boots_settings_without_real_secrets | exists: test_service_gate.py:395 `def test_demo_env_file_boots_settings_without_real_secrets(` |
| test_missing_env_prints_one_line_with_names_and_exits_1 | exists: test_model_lifecycle.py:162 `    def test_missing_env_prints_one_line_with_names_and_exits_1(self, tmp_path: Path) -> None:` (class TestCliConfigErrors, line 161) |
| REQUIRED_KEYS | exists: test_settings.py:15 `REQUIRED_KEYS = [`; line 16 is `    "ANTHROPIC_API_KEY",` |
| SECRET_KEYS | exists: test_settings.py:25 `SECRET_KEYS = ["ANTHROPIC_API_KEY", "DB_PASSWORD"]` |
| second .env.example key test about ports | exists: test_settings.py:305 `def test_cognito_keys_loaded(monkeypatch` with line 310 `    ports = {"POSTGRES_HOST_PORT", "KAFKA_HOST_PORT", "API_HOST_PORT"}` and :311 `    assert set(example) - read - ports == set()` |
Other ANTHROPIC-dependent asserts in the four files (for the change list): test_settings.py:163-186 (TestAnthropicBaseUrl), :225-226, :246; test_model_lifecycle.py:165, :177 (`"model-lifecycle: config invalid: ANTHROPIC_API_KEY\n"`); test_service_gate.py:402 `assert settings.anthropic_api_key.get_secret_value()`.
evidence for test_lifespan.py:26-46: `def test_lifespan_client_uses_configured_base_url_and_key(` and `assert client.api_key == "lifespan-test-key"` (:36)

## (7) tests/compose/check_compose.sh
answer: Line 58 is the image check that rejects a removed image, and the pattern includes `kong`. The script builds one env file (`$ENV_FILE`, from `.env.example` with sed, line 44) and one `other.env` (line 123) for the second project; there is also `$WORK/nopass.env` (line 47). The alembic head check is line 114 and expects `0005`. `check_states` is defined at lines 71-88 and checks postgres, kafka, api (running and healthy) and migrate (exited, ExitCode 0). Host ports set by the sed at lines 41-43 are 35432, 39092, 38000; the second project uses 45432, 49092, 48000 (lines 120-122). `kong` is not in `check_states` and there is no `OPENAI_API_KEY` check.
evidence: check_compose.sh:58 `if echo "$images" | grep -Eqi 'redis|langfuse|litellm|kong'; then fail "removed image present: $images"; fi`
evidence: check_compose.sh:44 `    .env.example > "$ENV_FILE"`; :123 `  "$ENV_FILE" > "$WORK/other.env"`
evidence: check_compose.sh:114 `[ "$version" = "0005" ] || fail "alembic_version is '$version'"`
evidence: check_compose.sh:78 `for svc in ("postgres", "kafka", "api"):` (inside check_states, line 71 `check_states() {`)
evidence: check_compose.sh:41-43 `-e 's/^POSTGRES_HOST_PORT=.*/POSTGRES_HOST_PORT=35432/'` (also KAFKA 39092, API 38000)

## (8) CI jobs compose and trivy
answer: There is no `ci-compose.yml` or `ci-security.yml` on origin/master. Only `ci.yml`, `epic-flow.yml`, `pr-ticket.yml` exist. The compose teardown env is in `ci.yml` job `compose` (line 240), the trivy job is `ci.yml` line 325.
evidence (compose, teardown env, ci.yml:263-270): `        env:` / `          DB_USER: ci_user` / `          DB_PASSWORD: ci-unused-db-pass` / `          FA_OWNER_PASSWORD: ci-unused-owner-pass` / `          FA_APP_PASSWORD: ci-unused-app-pass` / `          FA_WORKER_PASSWORD: ci-unused-worker-pass` / `          FA_EVAL_PASSWORD: ci-unused-eval-pass` / `          ANTHROPIC_API_KEY: ci-unused-anthropic-key`
evidence (compose, teardown run, ci.yml:260-262): `        run: |` / `          docker compose -f docker-compose.yml -p "$COMPOSE_PROJECT_NAME" --env-file .env.example down -v` / `          docker compose -f docker-compose.yml -p "${COMPOSE_PROJECT_NAME}-other" --env-file .env.example down -v`
evidence (compose check step, ci.yml:252-254): `        run: tests/compose/check_compose.sh`
evidence (trivy, build and scan, ci.yml:343-346): `      - name: Build and scan the backend runtime image` / `          docker build --target runtime -t finadvisor-api:scan backend` / `          "${RUNNER_TEMP}/trivy" image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed finadvisor-api:scan`
evidence (trivy repo scan, ci.yml:341): `          "${RUNNER_TEMP}/trivy" fs --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed .`

## (9) Every ANTHROPIC on origin/master
answer: 33 lines in 12 files (command: `git grep -nI ANTHROPIC origin/master`); docker-compose.yml has 2. Not in the ticket list of files to change: README.md:33, backend/tests/conftest.py:28, backend/tests/docker/check_image.sh:128, backend/tests/test_entrypoint.py:84,89, and the ci.yml env blocks at :45-46, :101-102, :184-185 (ci.yml:270 is in the ticket compose teardown). The exact-case grep does not match main.py; its client lines are in section 5.
evidence (full list):
- .env.example:52 `ANTHROPIC_API_KEY=REPLACE_ME`; :53 `ANTHROPIC_BASE_URL=https://api.anthropic.com`
- .env.integration:29, :30
- .github/workflows/ci.yml:45, :46 (backend-static env), :101, :102 (backend-unit env), :184, :185 (backend-integration env), :270 (compose teardown env)
- README.md:33 `cp .env.example .env            # fill ANTHROPIC_API_KEY, DB_* and FA_*_PASSWORD (demo values are fine locally)`
- backend/src/config.py:101, :102
- backend/tests/conftest.py:28 `"ANTHROPIC_API_KEY": "unit-anthropic-key",`
- backend/tests/docker/check_image.sh:128 `  -e ANTHROPIC_API_KEY=check-anthropic-key`
- backend/tests/test_entrypoint.py:84 `    monkeypatch.setenv("ANTHROPIC_API_KEY", rejected)`; :89 `    assert '"field": "ANTHROPIC_API_KEY"' in out and '"field": "DB_PORT"' in out`
- backend/tests/test_lifespan.py:29, :30, :43
- backend/tests/test_model_lifecycle.py:165, :177
- backend/tests/test_settings.py:16, :25, :163, :183, :186, :225, :226, :246
- docker-compose.yml:14, :15

## (10) Makefile targets that start services or export env
answer: The Makefile sets `ENV_FILE` to `.env.integration` only when `test-integration` is a goal (line 17), else `.env` (line 19). Targets: `deps-up` (line 35, `$(DEPS_UP)`, starts postgres kafka migrate with `docker compose --env-file $(ENV_FILE) up -d --wait`), `deps-down` (38, `down -v`), `test-unit` (41, `cd backend && $(PYTEST) -m "not integration" -q`), `test-integration` (58; exports at 47-57 and 74; the trap runs DEPS_DOWN on exit; starts deps and runs pytest with REQUIRE_SERVICES=1), `kafka-stop` (68), `kafka-start` (71). Exports: COMPOSE_PROJECT_NAME (47), DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD (48-52), FA_OWNER/APP/WORKER/EVAL_PASSWORD (53-56), KAFKA_BOOTSTRAP (57), COMPOSE_ENV_FILES (74), KAFKA_COMPOSE=1 (75). None of these export ANTHROPIC or OPENAI keys, and there is no kong target.
evidence: Makefile:17 `ENV_FILE ?= .env.integration`; :35-36 `deps-up:` / `	$(DEPS_UP)`; :41-42 `test-unit:`; :47 `test-integration: export COMPOSE_PROJECT_NAME = $(INTEGRATION_PROJECT)`; :58-61 `test-integration:` (trap at :60 `trap '$(DEPS_DOWN)' EXIT INT TERM; \`); :68-72 kafka-stop/kafka-start; :74 `test-integration: export COMPOSE_ENV_FILES = $(ENV_FILE)`

## Not found
Searched `git ls-tree -r --name-only origin/master` and `git grep` on origin/master.
- `kong/` (any file): not found
- `tests/kong/` (any file, including test_render.py, check_kong.sh, stub_openai.py, docker-compose.stub.yml): not found
- `.github/workflows/ci-kong.yml`, `.github/workflows/ci-compose.yml`, `.github/workflows/ci-security.yml`: not found (only ci.yml, epic-flow.yml, pr-ticket.yml)
- `.github/scripts/ci_gate.py`, `.github/scripts/branch_rules.py`: not found
- `tests/ci/test_workflow_rules.py`, `tests/ci/test_branch_rules.py`: not found (tests/ci/test_ci_workflow.py exists)
- `docs/spikes/S-K1.md`, `docs/spikes/S-L1.md`: not found
- `test_starts_without_anthropic_key` (ticket: backend/tests/test_lifespan.py): not found. The file has test_lifespan_client_uses_configured_base_url_and_key and test_lifespan_client_defaults_to_direct_anthropic.
- `test_missing_db_password_fails_boot` (ticket: test_settings.py): not found (`git grep -n test_missing_db_password origin/master` empty)
- `KONG_ONLY_KEYS` and `KONG_LLM_HOST_PORT` (in any .env.example key test): not found anywhere on origin/master; no kong key in `.env.example`
- `OPENAI_API_KEY`, `KONG_LLM_*`, `OPENAI_UPSTREAM_URL`: not found in docker-compose.yml, .env.example, .env.integration, config.py
- `FROM kong:3.9.5@sha256:` in kong/Dockerfile: not found (no kong/)
- `docs/ci.md` and `docs/repo-layout.md`: exist (but not checked for kong text)
- `kong` in code: only CLAUDE.md:28 (`Kong returns in E2`) and check_compose.sh:58-59

## Files changed (E2-T5 list vs origin/master)
| Path (ticket) | On origin/master |
|---|---|
| kong/Dockerfile | no |
| kong/kong.yml.tmpl | no |
| kong/entrypoint.sh | no |
| docker-compose.yml | yes (change: remove ANTHROPIC lines 14-15 and add kong service) |
| .env.example | yes (change: remove 52-53, add kong keys) |
| .env.integration | yes (change: remove 29-30, add kong keys) |
| backend/src/config.py | yes (change: anthropic_api_key line 101 and validator at 197-199) |
| backend/src/main.py | yes (change: delete import line 9 and lines 73-77) |
| backend/tests/test_lifespan.py | yes (change: both client tests, lines 25-46) |
| backend/tests/test_settings.py | yes (change: REQUIRED_KEYS 16, SECRET_KEYS 25, test at 221-249, key tests 252-267 and 305-311) |
| backend/tests/test_model_lifecycle.py | yes (change: test at 162-177) |
| backend/tests/test_service_gate.py | yes (change: line 402) |
| tests/compose/check_compose.sh | yes (change: line 58, ports 41-43 and 120-122, check_states 71-88, add OPENAI check) |
| .github/workflows/ci-compose.yml | no (the compose job is in .github/workflows/ci.yml:240-270) |
| .github/workflows/ci-kong.yml | no (new) |
| .github/workflows/ci-security.yml | no (the trivy job is in .github/workflows/ci.yml:325-346) |
| tests/ci/test_ci_workflow.py | yes |
| tests/ci/test_workflow_rules.py | no |
| tests/ci/test_branch_rules.py | no |
| .github/scripts/branch_rules.py | no |
| .github/scripts/ci_gate.py | no |
| docs/ci.md | yes |
| docs/repo-layout.md | yes |
| tests/kong/stub_openai.py | no (new) |
| tests/kong/docker-compose.stub.yml | no (new) |
| tests/kong/test_render.py | no (new) |
| tests/kong/check_kong.sh | no (new) |
