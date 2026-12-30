# E2-T6 and E2-T7 code check against origin/master
Read-only. Evidence from `git show origin/master:<path>` and `git grep ... origin/master`. The local checkout was not used. Quotes are as on origin/master.

## (1) Does backend/src/llm_gateway or backend/tests/llm_gateway exist?
answer: No. Neither directory exists on origin/master. No `kong/` directory exists either.
evidence: `git ls-tree -r --name-only origin/master | grep -iE '^backend/tests/llm_gateway|kong'` printed nothing. `git grep -niE 'kong_llm|llm_gateway|ledger|KONG_LLM' origin/master` hits only the `llm_ledger` and `erasure_ledger` lines in migrations 0002 and 0003 (listed under Q6).

## (2) backend/src/config.py (origin/master)
answer: Model keys are the Anthropic `LLM_MODEL_*` set. There is no `KONG_LLM_*` key, no `ANSWER_MODEL` and no `OFFLINE_MODEL`. The URL validator is `_url_safe`. Blank and placeholder secrets are refused by `_secret_not_blank`.
evidence:
- `backend/src/config.py:11-13` "# Values that mean "not filled in". ... PLACEHOLDER_SECRETS = frozenset({"replace_me", "changeme", "change-me", "placeholder", "xxx"})"
- `backend/src/config.py:16` "LOCAL_HTTP_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})"
- `backend/src/config.py:22` "MODEL_LIFECYCLE_SOURCE_URL = "https://platform.claude.com/docs/en/about-claude/model-deprecations""
- `backend/src/config.py:38-48` LIFECYCLE_TABLE rows: "ModelLifecycle("claude-sonnet-5-5")", "ModelLifecycle("claude-haiku-5-5")", "ModelLifecycle("claude-sonnet-4-6")", "ModelLifecycle("claude-sonnet-4-5", retires=date(2026, 11, 30))", "ModelLifecycle("claude-haiku-4-5", deprecated_since=date(2026, 10, 15))", "ModelLifecycle("claude-sonnet-4-20250514", retires=date(2026, 6, 15))"
- `backend/src/config.py:101` "anthropic_api_key: SecretStr = _env("ANTHROPIC_API_KEY")"
- `backend/src/config.py:102` "anthropic_base_url: str = _env("ANTHROPIC_BASE_URL", default="https://api.anthropic.com")"
- `backend/src/config.py:103` "llm_model_answer: str = _env("LLM_MODEL_ANSWER", default="claude-sonnet-5-5")"
- `backend/src/config.py:104` "llm_model_aux: str = _env("LLM_MODEL_AUX", default="claude-haiku-5-5")"
- `backend/src/config.py:105` "llm_model_judge: str = _env("LLM_MODEL_JUDGE", default="claude-haiku-5-5")"
- `backend/src/config.py:106` "llm_model_fallback: str = _env("LLM_MODEL_FALLBACK", default="claude-sonnet-4-6")"
- `backend/src/config.py:107` "llm_fallback_enabled: bool = _env("LLM_FALLBACK_ENABLED", default=False)"
- `backend/src/config.py:109` "model_retire_warn_days: int = _env("MODEL_RETIRE_WARN_DAYS", default=30, ge=0)"
- `backend/src/config.py:113` "rerank_model: str = _env("RERANK_MODEL", default="rerank-3-lite")"
- `backend/src/config.py:143-144` "voyage_api_key: SecretStr | None = _env("VOYAGE_API_KEY", default=None)" and "voyage_base_url: str = _env("VOYAGE_BASE_URL", default="https://api.voyageai.com/v1")"
- `backend/src/config.py:148` "embed_model: str = _env("EMBED_MODEL", default="voyage-4")"
- URL validator `backend/src/config.py:234-251` "def _url_safe(cls, value: str | None) ... must be https (http only for local servers) and must not carry credentials" with `if parts.scheme == "http" and host not in LOCAL_HTTP_HOSTS: raise ValueError("must use https (http is allowed only for localhost)")`. It is applied to `anthropic_base_url`, `voyage_base_url` and `cognito_jwks_url`.
- Blank or placeholder secret: `backend/src/config.py:197-215` `_secret_not_blank` on "db_password", "anthropic_api_key", "fa_owner_password", "fa_app_password", "fa_worker_password", "fa_eval_password". It raises "must not be empty" when blank and "is still a placeholder; set a real value" when `secret.lower() in PLACEHOLDER_SECRETS`.
- Optional keys: `backend/src/config.py:217-223` `_unfilled_is_unset` turns a blank or placeholder value of "voyage_api_key" or "persist_bucket" into None.
- Judge rule: `backend/src/config.py:257-258` "if self.llm_model_judge == self.llm_model_answer: raise ValueError("LLM_MODEL_JUDGE must differ from LLM_MODEL_ANSWER")"
- The `LLM_MODEL_*` comment at `backend/src/config.py:100`: "# LLM (model ids are checked against LIFECYCLE_TABLE above by src/model_lifecycle.py)"

## (3) backend/src/model_lifecycle.py
answer: It checks four settings: `llm_model_answer`, `llm_model_aux`, `llm_model_judge` and `llm_model_fallback`. It does not check `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL` or `OFFLINE_MODEL`, because those do not exist on master.
evidence: `backend/src/model_lifecycle.py:68-73` "configured = (("LLM_MODEL_ANSWER", settings.llm_model_answer), ("LLM_MODEL_AUX", settings.llm_model_aux), ("LLM_MODEL_JUDGE", settings.llm_model_judge), ("LLM_MODEL_FALLBACK", settings.llm_model_fallback),)"

## (4) git grep -niE 'anthropic|claude-' origin/master (scoped paths)
answer: Hits in 13 files. The ticket's removal check would fail today. The list is below.
evidence (`git grep -niE 'anthropic|claude-' origin/master -- <paths>`):
- `.env.example:52-57` "ANTHROPIC_API_KEY=REPLACE_ME", "ANTHROPIC_BASE_URL=https://api.anthropic.com", "LLM_MODEL_ANSWER=claude-sonnet-5-5", "LLM_MODEL_AUX=claude-haiku-5-5", "LLM_MODEL_JUDGE=claude-haiku-5-5", "LLM_MODEL_FALLBACK=claude-sonnet-4-6"
- `.env.integration:29-30` "ANTHROPIC_API_KEY=demo-anthropic-api-key", "ANTHROPIC_BASE_URL=https://api.anthropic.com"
- `.github/workflows/ci.yml:45,46,101,102,184,185,270` "ANTHROPIC_API_KEY: ci-unused-anthropic-key" (and ANTHROPIC_BASE_URL at 46, 102, 185). The file is `ci.yml`. `ci-backend.yml` does not exist (E2-T3 split is not on master).
- `docker-compose.yml:14-15` "ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:?set ANTHROPIC_API_KEY in .env}", "ANTHROPIC_BASE_URL: ${ANTHROPIC_BASE_URL:-https://api.anthropic.com}"
- `backend/pyproject.toml:15` "anthropic = ">=0.40.0""; `:70` "live: calls a real external API (Anthropic); runs only when LIVE_API_TESTS=1"
- `backend/src/config.py` lines 16-48 and 99-107, 199, 234 (as quoted in Q2)
- `backend/src/main.py:9` "import anthropic"; `:73-77` "app.state.llm_client = anthropic.AsyncAnthropic(" and "llm_client_initialized"
- `backend/tests/conftest.py:28` "ANTHROPIC_API_KEY": "unit-anthropic-key"; `:52` "# Tests marked `live` call a real external API (Anthropic)..."
- `backend/tests/docker/check_image.sh:27-28` "expected="$(lock_version fastapi) $(lock_version anthropic) $(lock_version langfuse)"" and the `import fastapi,anthropic,langfuse` line; `:128` "-e ANTHROPIC_API_KEY=check-anthropic-key"
- `backend/tests/helpers/test_http_replay.py:192` ("anthropic-api-key", "k")
- `backend/tests/integration/test_answer_cache.py:86` model="claude-sonnet-5-5"
- `backend/tests/test_entrypoint.py:84-99`, `test_lifespan.py:29-46`, `test_model_lifecycle.py:18-200`, `test_probes.py:22-24`, `test_service_gate.py:402`, `test_settings.py:16-227`, `test_tracing.py:291`, `unit/test_answer_cache_key.py:26,39` (all contain ANTHROPIC_ or claude- ids)
- `backend/tests/test_no_hardcoded_models.py:8` (the pattern quoted in Q5)
- `docs/ci.md:89,108` "LLM_MODEL_ANSWER: claude-sonnet-4-20250514"
- `scripts/check_no_litellm.sh:3` "# dependency files mention it (ADR-005: the backend calls Anthropic directly)."
- `README.md:24,33`; `CLAUDE.md:27,28,123`
- Not in the scope list but also matching: `backend/tests/test_lifespan.py` and `test_model_lifecycle.py` as above.

## (5) Existence and patterns
answer: `test_import_boundary.py` is missing. The other four exist, and the root `poetry.lock` exists.
evidence (`git cat-file -e origin/master:<path>`):
- `backend/tests/test_import_boundary.py`: MISSING
- `backend/tests/test_no_hardcoded_models.py`: EXISTS
- `backend/tests/test_probes.py`: EXISTS
- `backend/tests/test_entrypoint.py`: EXISTS
- `backend/tests/docker/check_image.sh`: EXISTS
- `poetry.lock` (root): EXISTS. `backend/poetry.lock`: EXISTS.
Pattern in `backend/tests/test_no_hardcoded_models.py:7-9`: "HARD_CODED_MODEL = re.compile(r"claude-(sonnet|haiku|opus)-[\w.-]+|DEFAULT_MODEL = \"claude|JUDGE_MODEL = ")". It scans `src/**/*.py` except `config.py` (`:15-16`). It does not match `gpt-<n>` or `text-embedding-`, so the ticket's change to it is still needed.

## (6) llm_ledger
answer: The table exists with the columns listed below. The RLS policy allows SELECT to fa_app and fa_eval and INSERT to fa_app only. No code writes it on master. The only writer is a test fixture (`test_leak_matrix.py`).
evidence:
- Columns: `backend/migrations/versions/0002_v3_schema.py:250-258` "CREATE TABLE llm_ledger (id uuid PRIMARY KEY, ts timestamptz NOT NULL DEFAULT now(), provider text NOT NULL, model text NOT NULL, tokens_in integer NOT NULL, tokens_out integer NOT NULL, cost_usd numeric NOT NULL, request_id text)". No `tenant_id`, `turn_id`, `month` or `estimated` column.
- Grants: `backend/migrations/versions/0003_roles_rls.py:81` "GRANT SELECT, INSERT ON llm_ledger TO fa_app", `:83` "langfuse_usage, llm_ledger TO fa_eval" (SELECT).
- Policies: `backend/migrations/versions/0003_roles_rls.py:239` "_policy("llm_ledger", "read", "SELECT", "fa_app, fa_eval", "true")", `:240` "_policy("llm_ledger", "insert", "INSERT", "fa_app", check="true")".
- `backend/src/db/rls.py:50` "    "llm_ledger": ("read", "insert"),"
- Writers on master: `git grep -niE 'llm_ledger' origin/master` shows only `backend/tests/integration/test_leak_matrix.py:134-141` "INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd) ..." (a test). No file under `backend/src/` writes it.
- Roles who may INSERT: fa_app only. SELECT: fa_app and fa_eval.

## (7) Migrations
answer: Head is 0005. Five revisions exist, all in a single chain. The next free number is 0006. The head is pinned in `backend/tests/test_migrations.py` and `backend/tests/docker/check_image.sh`.
evidence:
- `backend/migrations/versions/0001_baseline.py:13-14` revision "0001", down_revision None
- `backend/migrations/versions/0002_v3_schema.py:18-19` revision "0002", down_revision "0001"
- `backend/migrations/versions/0003_roles_rls.py:20-21` revision "0003", down_revision "0002"
- `backend/migrations/versions/0004_user_lookup_policy.py:14-15` revision "0004", down_revision "0003"
- `backend/migrations/versions/0005_worker_reads_generations.py:14-15` revision "0005", down_revision "0004"
- Pins: `backend/tests/test_migrations.py:36` "HEAD = "0005""; `:188` and `:193` assert `version_num == [HEAD]`.
- `backend/tests/docker/check_image.sh:139` "[ "$version" = "0005" ] || fail "alembic_version is '$version', expected 0005""
- `backend/tests/integration/test_generations.py:408` `_alembic(name, "downgrade", "0004")` (downgrade target, not the head).
- `backend/src/entrypoint.py:78` `command.upgrade(config, "head")`.

## (8) backend/tests/helpers/http_replay.py
answer: Matching is on method and scrubbed URL with the query sorted. It is not on headers or body. Credential-like headers and query names are dropped. `REPLAY_STRICT` defaults to on and is refused with CI=true when 0. The loader refuses a file that contains `authorization` or `api-key`. Cassettes on master are only two files.
evidence:
- Match key: `backend/tests/helpers/http_replay.py:111-115` "def request_key(method: str, url: str) -> str: """What a request is matched on: method and scrubbed URL with the query sorted."""
- Dropped headers: `:44-48` "_CREDENTIAL_WORDS = ("authorization", "api-key", "apikey", "token", "secret", "cookie", "password")", "_CREDENTIAL_NAMES = frozenset({"key", "auth", "signature", "sig"})", and `:48` "_FRAMING_HEADERS = frozenset({"content-encoding", "content-length", "transfer-encoding"})". `scrub_headers` at `:93-99` drops these names.
- REPLAY_STRICT: `backend/tests/helpers/http_replay.py:8` "REPLAY_STRICT 1 (default) fails any request with no recording; 0 lets it reach the network. Refused when CI=true". Code at `:77` "strict = environ.get("REPLAY_STRICT", "1") != "0"" and `:80-81` refuses it with CI=true.
- Loader refusal: `:172-173` "if FORBIDDEN_TEXT.search(text): raise CassetteError(f"cassette {path.name} mentions an authorization or api-key value")". `FORBIDDEN_TEXT` is at `:41` "re.compile(r"authorization|api-key", re.IGNORECASE)". Also refused: a missing file (`:168-171`), an unsupported version (`:176-177`) and a malformed file (`:179-180`).
- Cassettes on master: `git ls-tree -r --name-only origin/master backend/tests/fixtures/cassettes` lists `backend/tests/fixtures/cassettes/demo_quotes.json` and `backend/tests/fixtures/cassettes/voyage_rerank.json`. No OpenAI cassette exists.

## (9) test_service_gate.py
answer: `ADDED_INTEGRATION` is a dict of file to test count. It sums with `FORMER_REQUIRES_DB` into `EXPECTED_INTEGRATION_COUNT`. The test checks the total, then each file's count.
evidence:
- `backend/tests/test_service_gate.py:39` "ADDED_INTEGRATION = {" with entries such as `:4` ""integration/test_embedding_cache_s3.py": 3," and `:9` ""integration/test_leak_matrix.py": 29,"
- `:56` "EXPECTED_INTEGRATION_COUNT = sum(FORMER_REQUIRES_DB.values()) + sum(ADDED_INTEGRATION.values())"
- `:291` "for name, count in ADDED_INTEGRATION.items():" and `:292` "assert sum(1 for i in ids if i.startswith(f"tests/{name}::")) == count, name"; `:288-289` "assert len(ids) == EXPECTED_INTEGRATION_COUNT, ids"

## (10) src/observability: request_id binding
answer: `bind_request_context` in `logging.py` clears the contextvars and binds `request_id`. A middleware calls it with the `X-Request-Id` header or a new uuid4. `auth/principal.py` binds more ids later.
evidence: `backend/src/observability/logging.py:35-37` "def bind_request_context(*, request_id: str) -> None: structlog.contextvars.clear_contextvars(); structlog.contextvars.bind_contextvars(request_id=request_id)". `:42` "request_id = request.headers.get("X-Request-Id", str(uuid.uuid4()))". `:47` "response.headers["X-Request-Id"] = request_id". Also `backend/src/auth/principal.py:132` "structlog.contextvars.bind_contextvars(**request.state.log_ids)". `budget_month` is not bound anywhere on master.

## (11) docs/testing.md
answer: It exists on origin/master. The ticket's edit to it is a change, not a new file.
evidence: `git cat-file -e origin/master:docs/testing.md` returned EXISTS.

## Not found
- `backend/src/llm_gateway/` and `backend/tests/llm_gateway/`: searched with `git ls-tree -r --name-only origin/master`. Neither exists. Both are new per E2-T6.
- `kong/` directory: `git ls-tree --name-only origin/master kong/` returned nothing.
- `backend/tests/test_import_boundary.py`: missing (cat-file). Named in E2-T6 as an existing unit test, so it is new in E2-T6 and not created by an earlier E2 ticket on master.
- `.github/workflows/ci-backend.yml`: missing. E2-T6 says it is "split from ci.yml by E2-T3". On master only `ci.yml` exists.
- `backend/tests/integration/test_llm_gateway_stub_kong.py`: missing (new in E2-T6).
- `backend/tests/integration/test_llm_ledger.py`: missing (new in E2-T7).
- `backend/src/llm_gateway/prices.py`, `meter.py`: missing (new in E2-T7).
- `backend/tests/fixtures/cassettes/openai_answer_cited.json`: missing. The E2-T7 cassettes are all new (seven files).
- `budget_month` contextvar: not bound on master (`git grep budget_month origin/master -- backend/src` returned nothing). E2-T13 binds it, per the ticket.
- Ticket items that are marked done by E2-T5 on origin/master: the E2-T6 text says E2-T5 removed the `ANTHROPIC_*` keys from compose, `.env.example` and `.env.integration`, and added `OPENAI_API_KEY`, `KONG_LLM_API_KEY` and the four `*_MODEL` keys. This is not true on origin/master. `docker-compose.yml:14-15`, `.env.example:52-57` and `.env.integration:29-30` still hold `ANTHROPIC_*`, and no `OPENAI_API_KEY` or `KONG_LLM_API_KEY` appears in those files. Also `KONG_ONLY_KEYS` was not found: `git grep KONG_ONLY_KEYS origin/master` returned nothing. E2-T5 is therefore not merged on master, or its work is not on this branch. The epico should confirm this before it relies on E2-T5.
- `backend/tests/test_settings.py::test_model_id_defaults`, `::test_env_example_kong_url`, `::test_kong_url_http_hosts`: not present on master (the file has the `anthropic` tests only).
- `OPENAI_API_KEY`, `ANSWER_MODEL`, `KONG_LLM_BASE_URL`, `LIFECYCLE_TABLE` with GPT ids: not on master (`git grep` for `OPENAI|gpt-` was not run in full; the Q2 grep over config.py shows none).

## Files changed per ticket
### E2-T6 (story, M)
| Path | On origin/master |
|---|---|
| backend/src/llm_gateway/__init__.py, types.py, transport.py, openai_adapter.py, parser.py, gateway.py | no (new) |
| backend/src/llm_gateway/prompts/static_policy_v1.md | no (new) |
| backend/tests/llm_gateway/ (test_payload.py, test_types.py, test_parser.py, test_retry.py) | no (new) |
| backend/tests/integration/test_llm_gateway_stub_kong.py | no (new) |
| backend/src/config.py | yes (change) |
| backend/tests/test_import_boundary.py | no (new) |
| backend/tests/test_settings.py | yes (change) |
| backend/tests/test_service_gate.py | yes (change) |
| backend/tests/test_no_hardcoded_models.py | yes (change) |
| backend/tests/test_model_lifecycle.py | yes (change) |
| backend/tests/test_probes.py | yes (change) |
| backend/tests/test_entrypoint.py | yes (change) |
| backend/tests/conftest.py | yes (change) |
| backend/tests/docker/check_image.sh | yes (change) |
| backend/tests/test_lifespan.py | yes (change; in E2-T5 per the ticket, still present on master) |
| backend/src/model_lifecycle.py | yes (change) |
| backend/src/main.py | yes (change; removes the anthropic client) |
| backend/pyproject.toml | yes (change) |
| backend/poetry.lock | yes (change) |
| poetry.lock (root) | yes (change) |
| .env.example | yes (change) |
| .env.integration | yes (change) |
| docker-compose.yml | yes (change) |
| .github/workflows/ci-backend.yml | no (the ticket's file; on master it is `.github/workflows/ci.yml`) |
| .github/workflows/ci.yml | yes (change if ci-backend.yml is not used) |
| tests/compose/check_compose.sh | yes (change) |
| README.md, CLAUDE.md, docs/ci.md | yes (change) |

### E2-T7 (story, S)
| Path | On origin/master |
|---|---|
| backend/src/llm_gateway/prices.py | no (new) |
| backend/src/llm_gateway/meter.py | no (new) |
| backend/src/llm_gateway/transport.py | no (change; the file is E2-T6's, so it exists only if E2-T6 is merged) |
| backend/migrations/versions/0006_*.py | no (new; next free number is 0006) |
| backend/tests/test_migrations.py | yes (change if the head pin is changed; `HEAD = "0005"` at line 36) |
| backend/tests/llm_gateway/test_prices.py, test_transport_ledger.py, test_cassettes.py | no (new) |
| backend/tests/integration/test_llm_ledger.py | no (new) |
| backend/tests/fixtures/cassettes/openai_answer_cited.json | no (new) |
| backend/tests/fixtures/cassettes/openai_answer_insufficient.json | no (new) |
| backend/tests/fixtures/cassettes/openai_answer_truncated.json | no (new) |
| backend/tests/fixtures/cassettes/openai_answer_429_then_200.json | no (new) |
| backend/tests/fixtures/cassettes/openai_answer_500_twice.json | no (new) |
| backend/tests/fixtures/cassettes/openai_answer_interrupted.json | no (new) |
| backend/tests/fixtures/cassettes/openai_degrade_cited.json | no (new) |
| backend/tests/test_no_hardcoded_models.py | yes (change; add the prices.py exemption) |
| backend/tests/test_service_gate.py | yes (change; add the new integration file count) |
| docs/testing.md | yes (change) |
