# Code map: FinAdvisor origin/master @ 2f68949, model calls

Paths are repo-relative. `T/` = `backend/tests/`, `S/` = `backend/src/`.

## 0. Existence checks

| Path | Result |
|---|---|
| `kong/` | not found (no Kong config or plugin anywhere) |
| `docs/spikes/` | exists: `S-C2.md`, `S-V1.md` |
| `backend/scripts/spikes/` | exists: `s_c2_cognito.py`, `s_v1_voyage.py` |
| `backend/src/llm_gateway/` | not found |
| `backend/tests/scripts/` | not found |
| infra / terraform | not found |

Facts that change the ticket scope:
- No product code calls any model. `app.state.llm_client` (`S/main.py:73`) is built and never used (only `T/test_lifespan.py` reads it).
- `VoyageClient`, `rerank_passages`, `Retriever`, `gate()`, `answer_cache` have no caller in `S/` outside their own modules; only tests construct them.
- Nothing in `S/` writes `llm_ledger`, `chunks`, `documents` or `tenants`. No ingest, no chat route (`S/api/` has only `probes.py`).

## 1. Product code

| File | Symbols / content |
|---|---|
| `S/config.py` | `MODEL_LIFECYCLE_SOURCE_URL` (platform.claude.com), `ModelLifecycle`, `LIFECYCLE_TABLE` (claude ids only); `Settings`: `anthropic_api_key`, `anthropic_base_url`, `llm_model_{answer,aux,judge,fallback}`, `llm_fallback_enabled`, `model_retire_warn_days`, `rerank_model`, `rerank_timeout_ms`, `rerank_top_n`, `gate_score_min`, `gate_gap_min`, `voyage_{api_key,base_url,max_attempts,backoff_ms}`, `embed_{model,dim,batch_size,query_timeout_ms,document_timeout_s}`, `persist_bucket`, `s3_*`, `langfuse_*`, `answer_cache_ttl_s`, `LOCAL_HTTP_HOSTS` |
| `S/main.py` | `import anthropic`; `lifespan` builds `anthropic.AsyncAnthropic(api_key, base_url)` |
| `S/model_lifecycle.py` | `check_models`, `invalid_env_names`, `main` (`python -m src.model_lifecycle`) |
| `S/api/probes.py` | `_check_models` -> `check_models`; `/readyz` check `models` (503 on retired/unknown id) |
| `S/retrieval/embeddings.py` | `PROVIDER="voyage"`, `SpendCallback`, `EmbedDimMismatch`, `RerankUnavailable`, `VoyageError`, `voyage_post`, `cache_key`, `EmbeddingCache`, `InMemoryEmbeddingCache`, `S3EmbeddingCache`, `VoyageClient.embed/.rerank` |
| `S/retrieval/rerank.py` | `rerank_passages`, `RerankResult` (imports `VoyageClient`, `RerankUnavailable`) |
| `S/retrieval/interfaces.py` | `InputType`, `Embedder.embed(texts, input_type)`, `EmbedUnavailable`, `Passage.rerank_score` |
| `S/retrieval/retriever.py` | `Retriever(session, embedder, settings).retrieve`; `_ACTIVE_GEN`; `statement(gen, dense=)` |
| `S/retrieval/generations.py` | `owner_sql(gen, model_id, dim)`, `start_generation`, `mark_validating`, `activate`, `rollback`, `retire` |
| `S/retrieval/gate.py` | `GateConfig`, `load_config`, `default_config`, `decide`, `gate`, `THRESHOLDS_PATH` |
| `S/retrieval/gate_thresholds.json` | see section 7 |
| `S/retrieval/schema/passage.v1.json` | passage schema (has `rerank_score`); test `T/unit/test_passage_schema.py` |
| `S/cache/answer_cache.py` | `cache_key(..., embed_gen, prompt_version, model)` (caller passes both) |
| `S/observability/tracing.py` | Langfuse SDK wrapper: `init_tracing`, `Tracer`, `get_prompt_from_langfuse`; no model ids |
| `S/db/rls.py` | RLS policy names for `embedding_generations`, `llm_ledger`, `langfuse_usage` (lines 49-51); `PUBLIC_TENANT_ID` |

## 2. Scripts, build, deps, infra

| File | Relevant content |
|---|---|
| `backend/scripts/fit_gate.py`, `check_gate_committed.py`, `gate_demo_set.json` | section 7 |
| `backend/scripts/spikes/s_v1_voyage.py` | live Voyage spike; tests `T/spikes/test_s_v1_script.py` (imports it), `T/spikes/test_spike_result_files.py` (reads `docs/spikes/S-V1.md`) |
| `scripts/check_no_litellm.sh` | bans "litellm" in tracked files and dep files (ADR-005); test `T/test_check_no_litellm.py`; asserted by `tests/ci/test_ci_workflow.py` |
| `backend/pyproject.toml` | `anthropic = ">=0.40.0"` (l.15), `httpx = "0.28.1"`, Voyage REST comment (l.24), `live` marker text names Anthropic (l.70), `respx`, `moto`; no `openai`, no `voyageai` |
| `backend/poetry.lock` AND root `poetry.lock` | both lock `anthropic`; root `pyproject.toml` depends on `backend` by path. CI checks only the backend lock |
| `backend/Dockerfile` | installs from backend lock; no model names |
| `Makefile` | `test-integration` uses `.env.integration`; no seed target |
| `docker-compose.override.yml` | api dev target only; no model keys |
| `.gitleaks.toml`, `.trivyignore` | no model keys |

## 3. Env and compose

| File | Keys |
|---|---|
| `.env.example` | `ANTHROPIC_API_KEY` (l.52), `ANTHROPIC_BASE_URL`, `LLM_MODEL_*`, `LLM_FALLBACK_ENABLED`, `MODEL_RETIRE_WARN_DAYS`, `RERANK_*`, `GATE_*`, `VOYAGE_*` (l.93-96), `EMBED_*`, `PERSIST_BUCKET`, `S3_*`, `LANGFUSE_*` |
| `.env.integration` | only `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, `LANGFUSE_ENABLED=false`; no Voyage/embed/model keys |
| `docker-compose.yml` `x-backend-env` | `ANTHROPIC_API_KEY: ${...:?}` (l.14), `ANTHROPIC_BASE_URL` (l.15), pass-through `LLM_MODEL_*`, `LLM_FALLBACK_ENABLED`, `MODEL_RETIRE_WARN_DAYS`, `RERANK_*`, `GATE_*`, `VOYAGE_*`, `EMBED_*`, `PERSIST_BUCKET`, `S3_*`, `LANGFUSE_*` |
| compose services | `postgres` (pgvector/pgvector:0.8.5-pg17), `kafka` (apache/kafka:4.4.0), `migrate`, `api`. No kong, no ollama, no langfuse |

Compose check `tests/compose/check_compose.sh`:
- **l.58 fails if any image line matches `redis|langfuse|litellm|kong`** (a Kong service turns CI red).
- builds its env from `.env.example`, replacing every `=REPLACE_ME` with `check-unused-value` (so `VOYAGE_API_KEY`, `PERSIST_BUCKET` are set there).
- `check_states` covers postgres, kafka, api, migrate only; l.114 pins alembic `0005`.

`backend/tests/docker/check_image.sh` (not run by CI): l.27-28 imports `anthropic` and compares lock version; l.128 passes `ANTHROPIC_API_KEY`; l.139 pins `0005`.

## 4. CI (`.github/workflows/ci.yml`)

| Job | Model-related |
|---|---|
| `backend-static` | env `ANTHROPIC_API_KEY/BASE_URL` (l.45-46); `ruff`, `mypy src/`, `python -m src.model_lifecycle` (l.79), `fit_gate.py --check`, `check_gate_committed.py`, `check_no_litellm.sh`, `tests/ci` unittest |
| `backend-unit` | env l.101-102; `pytest -m "not integration"` |
| `backend-integration` | env l.184-185; `pytest -m integration`; `check_no_skips.sh` |
| `compose` | teardown env `ANTHROPIC_API_KEY` (l.270), `--env-file .env.example`; runs `check_compose.sh` |
| `pip-audit`, `gitleaks`, `trivy` | scan lockfiles, history, repo misconfig (new Dockerfiles/config get scanned) |

Other workflows (`epic-flow.yml`, `pr-ticket.yml`): nothing model-related.
`tests/ci/test_ci_workflow.py`: pins the job list (l.20-28) and the static-job commands, including `python -m src.model_lifecycle`, both gate scripts, `check_no_litellm.sh`; asserts no `LLM_MODEL` in that job.

## 5. Settings that fail boot

No default (missing fails): `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`, `ANTHROPIC_API_KEY` (`anthropic_api_key`, validator `_secret_not_blank`: blank or `PLACEHOLDER_SECRETS` rejected).

| Setting | Boot rule (`S/config.py`) | Who sets it |
|---|---|---|
| `ANTHROPIC_API_KEY` | required | ci.yml l.45/101/184/270; compose l.14; `.env.example`; `.env.integration`; `T/conftest.py` `TEST_ENV` (l.28); `check_image.sh:128`; `T/test_lifespan.py`; `check_compose.sh` via `.env.example` |
| `ANTHROPIC_BASE_URL` | default; `_url_safe` | ci.yml, compose, both env files, `T/test_settings.py::TestAnthropicBaseUrl`, `T/test_lifespan.py` |
| `VOYAGE_API_KEY` | optional; `_unfilled_is_unset`, `_header_safe` (printable ASCII) | `T/test_settings.py`, `T/unit/test_voyage_embed.py`, `test_rerank.py`, `T/integration/test_embedding_cache_s3.py`, `test_generations.py:361`; no CI or compose env sets it (compose check gets the placeholder substitute) |
| `VOYAGE_BASE_URL` | default; `_url_safe` | `T/test_settings.py:287` |
| `LLM_MODEL_JUDGE` | must differ from `LLM_MODEL_ANSWER` (`_check_cross_field_rules`) | defaults; `T/test_settings.py`, `T/test_entrypoint.py:98` |
| `LANGFUSE_HOST/PUBLIC_KEY/SECRET_KEY` | required only if `LANGFUSE_ENABLED=true` | `T/test_tracing.py` |

- `rerank_model` must be non-blank (`_not_blank`).
- `_url_safe` allows plain http only for `localhost`, `127.0.0.1`, `::1`; a compose hostname URL such as `http://kong:8000` is rejected for the three validated URL fields.
- Unknown/retired model id does not fail boot: it fails `/readyz` and the CI step.

## 6. Database

Migrations: `backend/migrations/versions/` `0001` to `0005` (head `0005`). `backend/db/schema.sql` is v2 only.

`llm_ledger` (`0002_v3_schema.py:250-259`): `id uuid PRIMARY KEY, ts, provider text NOT NULL, model text NOT NULL, tokens_in int NOT NULL, tokens_out int NOT NULL, cost_usd numeric NOT NULL, request_id text`.
- **No CHECK, enum, FK or extra unique on provider or model. No `kind` column.**
- `0003_roles_rls.py`: l.81 `GRANT SELECT, INSERT ON llm_ledger TO fa_app`; policies l.239-240.

`embedding_generations` (`0002:32-39`):
- l.33-35 `gen smallint PRIMARY KEY, model_id text NOT NULL, dim integer NOT NULL`
- l.36 `status text NOT NULL CHECK (status IN ('building', 'validating', 'active', 'retired'))`
- l.38-39 `INSERT INTO embedding_generations (gen, model_id, dim, status) VALUES (1, 'voyage-4', 1024, 'active')`
- No CHECK/unique on `model_id`.
- `tenants`: `active_embed_gen smallint NOT NULL DEFAULT 1 REFERENCES embedding_generations (gen)` (l.47).
- `chunks`: `embed_gen smallint NOT NULL REFERENCES embedding_generations (gen)` (l.112); `embedding halfvec(1024)` (l.113); `embed_gen` in `chunks_no_overlap` and `chunks_identity`; `chunks_embedding_gen1_hnsw ... WHERE kind = 'child' AND embed_gen = 1` (l.140-142).
- `0005_worker_reads_generations.py`: column grant and policy for `fa_worker`.
- `tenants.kind` CHECK `('firm','public','eval')` (l.43) is unrelated to models.

Tests pinning these: `T/integration/test_v3_schema.py` (columns l.191, seed row `"1|voyage-4|1024|active"` l.558), `test_leak_matrix.py` (ledger insert l.134), `test_rls_roles.py` (grants l.62-87), `test_generations.py`, `test_retrieval_sql.py` (l.161 registers gen 2 `voyage-4`).

### Seeding and existing local databases
- Generation 1 comes only from migration `0002`; `active_embed_gen` from the column default. No seed script or seed data; no tenants are seeded (`S/db/rls.py:22` mentions a future seed).
- `EMBED_MODEL` (setting) and `embedding_generations.model_id` (row) are not compared at runtime by `Retriever`; only `generations.start_generation` checks model+dim.
- Editing `0002` does not re-run on an existing `pgdata` volume. An existing DB keeps `voyage-4` for gen 1 until: a new migration changes it, a new generation is registered (`owner_sql` as `fa_owner`, then build, `activate` public tenant first), or the volume is dropped (`docker compose down -v`).
- `owner_sql` lifts `FORCE ROW LEVEL SECURITY` to insert: no policy lets the owner insert.
- `dim` other than 1024 needs a schema change (`halfvec(1024)`).
- Embedding cache key is `sha256(text):model` under `embeddings/`; a new model never hits old entries.
- A new migration `0006` must bump: `T/test_migrations.py:36` `HEAD`, `tests/compose/check_compose.sh:114,117`, `T/docker/check_image.sh:139-140`; check `T/integration/test_generations.py::test_downgrade_of_0005` (upgrades to head, downgrades to 0004).

## 7. Confidence gate

`gate_thresholds.json`: `GATE_SCORE_MIN 0.68`, `GATE_GAP_MIN 0.38` (0.37999999999999995), `rerank_model "rerank-3-lite"`, `fitted_on "sha256:986ff7e9..."`, `demo_set true`, `precision 1.0`, `date 2026-12-24`.

- `fit_gate.py`: input `--set` (default `gate_demo_set.json`, 16 items: `id, question, answerable, sentinel, rerank_scores` in 0..1, plus `demo, note, rerank_model`). **No live key, no HTTP, no cassette: scores are read from the set file.** A live run through the Retriever is not built.
- Fit writes thresholds; `rerank_model` and `demo_set` are copied from the set; `fitted_on` = sha256 of the set file bytes. `MIN_REFUSAL_PRECISION = 0.9`.
- `--check`: hash must match and precision >= 0.9.
- `check_gate_committed.py`: `Settings().rerank_model` must equal the JSON `rerank_model` (so it needs a bootable Settings env).
- Demo marker: `"demo": true` in the set, `"demo_set": true` in thresholds, "DEMO set" suffix in the summary.
- CI: `backend-static` runs both.
- Tests: `T/unit/test_gate.py` (hardcodes `rerank-3-lite` l.22, l.103; runs `check_gate_committed` at l.166-172), `T/unit/test_fit_gate.py`.

## 8. Cassette / replay

- Fixture `replay` in `T/helpers/http_replay.py`; imported via `from tests.helpers.http_replay import replay` (`T/helpers/conftest.py`, `T/unit/test_rerank.py`). Docs: `docs/testing.md`.
- Files: `T/fixtures/cassettes/<name>.json`: `voyage_rerank.json` (hand-made, not recorded), `demo_quotes.json`.
- Shape: `{"version":1,"interactions":[{"request":{"method","url"},"response":{"status","headers":[[k,v]],"body":str,"body_encoding":"utf-8"|"base64"}}]}`.
- Match: method + URL (credential query params dropped, query sorted). **Request body and headers are not matched.** Repeats play in order, last one repeats.
- Strict default (`REPLAY_STRICT=1`): unmatched raises `NoMatchingRecordingError` and fails at teardown. `REPLAY_STRICT=0` / `REPLAY_RECORD=1` refused when `CI=true`.
- Clients: replay is a `respx` router, so any sync/async httpx client, including SDKs on httpx. Record patches `httpx.HTTPTransport` / `AsyncHTTPTransport`.
- A cassette containing `authorization` or `api-key` (case-insensitive) is refused on load and save.
- Most Voyage tests do not use cassettes; they pass `httpx.MockTransport` stubs.

## 9. Embed and rerank clients

- `VoyageClient(settings: Settings, http: httpx.AsyncClient, cache: EmbeddingCache, on_spend: SpendCallback | None = None)`.
- `async embed(texts: list[str], input_type: "query"|"document") -> list[list[float]]`: query bounded by `EMBED_QUERY_TIMEOUT_MS`, no cache; document cached, `EMBED_DOCUMENT_TIMEOUT_S` per batch. Body: `input, model, input_type, output_dimension`. POST `{VOYAGE_BASE_URL}/embeddings`.
- `async rerank(query, docs: list[str]) -> list[tuple[int, float]]`: one try, `RERANK_TIMEOUT_MS`. Body: `query, documents, model`; reads `data[].index/relevance_score`, `usage.total_tokens`. POST `.../rerank`.
- `SpendCallback = Callable[[str, str, int], None]` (provider, model, tokens); no product implementation.
- Injection: `Retriever(session, embedder, settings)`; `rerank_passages(query, passages, client: VoyageClient, settings) -> RerankResult`.
- Callers (all tests): `T/unit/test_voyage_embed.py`, `T/unit/test_rerank.py`, `T/integration/test_embedding_cache_s3.py`, `test_generations.py:353-373`; `test_retrieval_sql.py` uses its own `FakeEmbedder` (l.40).

## 10. Tests and docs that name model things

| File | Why it matters |
|---|---|
| `T/conftest.py` | `TEST_ENV` Anthropic key; `live` comment |
| `T/test_settings.py` | `REQUIRED_KEYS`, `SECRET_KEYS`, `TestModels.test_defaults`, `TestAnthropicBaseUrl`, `TestBootFailure`, `test_voyage_key_loaded` (every `.env.example` key must be a Settings field or `*_HOST_PORT`), voyage tests l.252-291 |
| `T/test_lifespan.py` | both tests assert the Anthropic client |
| `T/test_model_lifecycle.py` | claude ids l.18-20; `ANTHROPIC_API_KEY` l.165-177 |
| `T/test_probes.py` | claude ids l.22-24, `models` check |
| `T/test_no_hardcoded_models.py` | regex matches only claude ids / `JUDGE_MODEL =`; new provider ids would not be caught |
| `T/test_entrypoint.py` | l.84-99 Anthropic key and claude ids |
| `T/test_service_gate.py` | l.402 `anthropic_api_key` on `.env.integration`; asserts no value there starts `sk-` or `pa-`; `ADDED_INTEGRATION` pins test count per file (`test_embedding_cache_s3.py`: 3, `test_generations.py`: 16) |
| `T/helpers/test_http_replay.py` | `anthropic-api-key` header name l.192 |
| `T/unit/test_answer_cache_key.py`, `T/integration/test_answer_cache.py` | claude ids as strings |
| `T/unit/test_generations_sql.py` | `voyage-4` literals |
| `T/test_tracing.py`, `T/test_langfuse_stub.py`, `T/stubs/langfuse_stub.py` | Langfuse; one claude id string at test_tracing l.291 |
| `T/unit/test_retrieval_static.py`, `T/integration/rls_support.py` | retrieval/RLS support |
| Docs | `README.md` l.25, 34; `CLAUDE.md` l.27-29, 124; `docs/ci.md` l.16, 89, 108; `docs/repo-layout.md` l.15; `docs/testing.md` (replay); `docs/spikes/S-V1.md` |

## 11. Removal risks (change in the same PR)

### (a) Remove `ANTHROPIC_*` from compose and `.env.example`
- `docker-compose.yml` l.14-15, `.env.example` l.52-53.
- While `anthropic_api_key` stays required, compose `api`/`migrate` fail to boot and `check_compose.sh` goes red. So (a) cannot land without the `S/config.py` change in (b).
- `.env.integration` (`make test-integration` uses compose; without the key the containers do not get it).
- Not broken by (a) alone: `T/test_settings.py::test_voyage_key_loaded` (it only checks example -> Settings direction).

### (b) Remove the `anthropic` package and its settings
- `S/config.py` (fields, `_secret_not_blank`, `_url_safe` list, defaults of `llm_model_*`, `LIFECYCLE_TABLE`, source URL), `S/main.py`.
- If model defaults change: `LIFECYCLE_TABLE` must list every configured id, or CI model step and `/readyz` fail (compose healthcheck uses `/healthz`, but `check_compose.sh` curls `/readyz`).
- `backend/pyproject.toml`, `backend/poetry.lock`, root `poetry.lock`.
- `docker-compose.yml`, `.env.example`, `.env.integration`, `.github/workflows/ci.yml` (l.45, 101, 184, 270).
- `T/conftest.py`, `T/test_settings.py`, `T/test_lifespan.py`, `T/test_entrypoint.py`, `T/test_model_lifecycle.py`, `T/test_probes.py`, `T/test_service_gate.py` (l.402), `T/integration/test_answer_cache.py` / `unit/test_answer_cache_key.py` (strings only, pass either way), `T/test_no_hardcoded_models.py` (regex).
- `T/docker/check_image.sh` (l.27-28, 128).
- A new required key needs the same spots as above, plus a non-placeholder dummy in `.env.integration` not starting `sk-` or `pa-`.
- Docs: `README.md`, `CLAUDE.md`.

### (c) Replace Voyage embed
- `S/retrieval/embeddings.py` (rerank lives in the same class and `voyage_post`: (c) and (d) share it), `S/retrieval/rerank.py` (imports), `S/retrieval/interfaces.py` (if `input_type` goes), `S/retrieval/retriever.py` l.105 (same).
- `S/config.py` (`voyage_*`, `embed_model`, validators), `.env.example`, `docker-compose.yml`.
- Generation row: new migration or re-generation (section 6), with the `0005` pins and `T/integration/test_v3_schema.py:558`.
- `T/unit/test_voyage_embed.py`, `T/unit/test_rerank.py`, `T/integration/test_embedding_cache_s3.py`, `test_generations.py`, `test_retrieval_sql.py` (FakeEmbedder signature), `T/unit/test_generations_sql.py` (literals), `T/test_settings.py` (l.252-291), `T/test_service_gate.py` `ADDED_INTEGRATION` if files or counts change.
- `backend/scripts/spikes/s_v1_voyage.py` + `T/spikes/test_s_v1_script.py` are self-contained (own URL, env read); they stay green unless deleted. Deleting them: keep or also edit `T/spikes/test_spike_result_files.py::test_s_v1_has_numbers_and_verdict` (reads `docs/spikes/S-V1.md`).
- If calls go through Kong: `check_compose.sh` l.58, `_url_safe` localhost rule, compose env.

### (d) Replace Voyage rerank
- `S/retrieval/embeddings.py` (`rerank`), `S/retrieval/rerank.py`, `S/config.py` (`rerank_model` default, timeout).
- `gate_demo_set.json` (`rerank_model`, and scores if the scale changes), re-run `fit_gate.py` to rewrite `gate_thresholds.json` (hash changes), `.env.example` `RERANK_MODEL`. Otherwise `fit_gate.py --check` or `check_gate_committed.py` fails.
- `T/unit/test_gate.py` (l.22, 103), `T/unit/test_rerank.py`, `T/fixtures/cassettes/voyage_rerank.json` (URL is the match key).
- Docs: `docs/ci.md` l.16 only if the steps change.
