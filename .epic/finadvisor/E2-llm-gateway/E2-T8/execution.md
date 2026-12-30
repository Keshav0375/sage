## Tests written

sha: d7b6d4450a22ffcf5ffe4cf651516abe87867059 (edits A1 to A16; A17 is the red run below)

`W` = `python3 -I factory/sde/scripts/worktree.py run E2-T8`, from the sage root.

### Red: unit (`W -- sh -c 'cd backend && poetry run pytest tests/unit/test_embed.py -q'`)

Failing line: `E   ImportError: cannot import name 'EmbedClient' from 'src.retrieval.embeddings'` (collection; all tests below).

| test (`tests/unit/test_embed.py`) | criterion |
|---|---|
| test_request_body, test_replay, test_gzip_reply | AC1, D11, D13 |
| test_cache_key_and_hit, test_query_not_cached | AC2 |
| test_failures_are_unavailable (20 cases, incl. over-halfvec, plan-check N1), test_retries_then_succeeds, test_deadline_covers_attempts_and_backoff, test_query_deadline_spans_batches, test_document_batch_deadline, test_dim_mismatch_raises | AC3 |
| test_cache_hit_skips_call, test_cached_per_batch, test_cache_failure_keeps_the_embedding, test_corrupt_cache_entry_is_reembedded, test_empty_input_makes_no_call, test_batches_keep_input_order, test_key_not_leaked | N4, AC2 |

### Red: settings and gate (`W -- sh -c 'cd backend && poetry run pytest tests/unit/test_rerank.py tests/unit/test_generations_sql.py tests/llm_gateway tests/helpers tests/test_settings.py tests/test_service_gate.py -q'`)

6 failed, 429 passed, 1 skipped.

- `test_settings.py::TestRequiredKeys::test_valid_env_builds` (AC1): assert on `embed_model` / new keys.
- `test_settings.py::TestRequiredKeys::test_empty_value_rejected[EMBED_MODEL]` (Decision 9): no ValidationError.
- 4 `test_service_gate.py` tests: collection errors of the files that import `EmbedClient`.

### Red: integration (`W --slot integration -- make test-integration PYTEST='poetry run pytest <files>'`)

- `test_generations.py`, `test_embedding_cache_s3.py` (AC5, AC6; incl. test_downgrade_of_0005, test_rollback, test_second_run_zero_calls, test_corrupt_object_is_reembedded): `ImportError: cannot import name 'EmbedClient'`.
- `test_retrieval_sql.py`, `test_leak_matrix.py`, `test_v3_schema.py`: 6 failed, 47 errors. Setup line: `ForeignKeyViolationError ... Key (embed_gen)=(2) is not present in table "embedding_generations"`. Failed: test_v3_schema.py::test_all_tables_exist, ::test_keys_checks_and_defaults, ::test_hnsw_and_gin_indexes (KeyError on the gen 2 index), ::test_bitemporal_constraints, ::test_fk_starts_with_tenant_id, ::test_migration_roundtrip.
- Behaviour red for the two new retriever tests (scratch copy of the commit with only a throwaway 0008 and `embed([query])`, so the seed error does not hide them; 2 failed, 16 passed):
  - `test_or_words_without_vector` (AC4): `AssertionError: custody zebra`, `assert (True and set() == {UUID(...)})`, test_retrieval_sql.py:251.
  - `test_other_model_is_full_text_only` (model guard): `assert ({...two ids} == {...by_word})`, test_retrieval_sql.py:284.

### Red: compose probe (`W --slot compose -- env RUNTIME=0 bash tests/compose/check_compose.sh`, literal `EMBED_MODEL` still in place)

```
ok: OpenAI key only in kong
EMBED_MODEL: {'api': 'probe-embed-model', 'kong': 'text-embedding-3-small'}
FAIL: api and kong do not share EMBED_MODEL
```

### Red: Kong (`W -- python3 -m unittest discover -s tests/kong -p 'test_*.py'`): 10 run, 9 failures

- `test_debug_log_level_refused` subtests `'debug '`, `' debug'`, `'DEBUG'`, `'verbose'` (D16): `AssertionError: 0 == 0` (`debug` itself is already refused).
- `test_placeholder_in_value_refused`, 4 subtests (D16): `AssertionError: 0 == 0`.
- `test_compose_model_env` (AC7): `'EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}' not found in [...]`.

### Green already (not red by design)

- `tests/ci` (71 OK), including the tightened `test_kong_jobs_run_the_checks`: the workflow lines already match.
- `test_cassettes.py` (name set), `test_generations_sql.py` (literals only).
- Head pins `0008` in `test_migrations.py`, `check_compose.sh`, `check_image.sh`: they go green with B1; `check_compose.sh` runtime part and `check_image.sh` were not run.

### Tests checked against a throwaway implementation

A scratch copy (outside the worktree, not committed) with a rough B1 to B5, B8 (kong line) and B9:

- unit selection above plus test_embed.py: 477 passed, 1 skipped;
- the five integration files: 72 passed;
- tests/kong: 10 OK; compose probe: `ok: api and kong share EMBED_MODEL`.

No live call; the only keys are the test stand-ins. The `fa-e2t8-*` stacks are down and left no volume.

### For the editor

- A vector value above 65504 must give `EmbedUnavailable("embeddings failed: ...")` (N1).
- A non-JSON or too-deep reply must match "embeddings failed" (the class name after it is fine).

## Attempt 1

sha: eab32b2a6bdab4dda9cdc6309edb748912d62055 (on top of d7b6d44; worktree clean; no test file changed)

### Edits (plan B1 to B11)

- B1 `backend/migrations/versions/0008_openai_embed_generation.py` (new).
- B2 `config.py`: default `text-embedding-3-small`, `EMBED_MAX_ATTEMPTS`, `EMBED_BACKOFF_MS`, `embed_model` in `_not_blank`, the two `VOYAGE_*` retry keys removed.
- B3, B4 `retrieval/interfaces.py`, `retrieval/embeddings.py`: `EmbedClient` over `KongPost`; `VoyageClient` is rerank only; `voyage_post` is one try.
- B5 `retrieval/retriever.py`: model guard, OR words without a vector. B6 `generations.py` docstring.
- B7, B8 `.env.example`, `docker-compose.yml`. B9 `kong/entrypoint.sh` (D16). B10 `s_v1_voyage.py` deleted. B11 `README.md`, `docs/testing.md`.

### Commands (all through `worktree.py run E2-T8`)

| command | exit | summary |
|---|---|---|
| `poetry install --with dev` | 0 | |
| pytest, targeted selection (plan command 2) | 0 | 482 passed, 1 skipped |
| `ruff check .`, `ruff format --check .`, `mypy src/` | 0 | All checks passed; 138 files formatted; no issues in 41 source files (first run: 2 lint and 2 format findings in interfaces.py and retriever.py, fixed) |
| `make test-unit` | 0 | 871 passed, 131 deselected |
| `make test-integration` (`--slot integration`) | 0 | 131 passed, 871 deselected |
| `src.model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py` | 0 | gate-committed: thresholds match RERANK_MODEL=rerank-3-lite |
| `python3 -m unittest discover -s tests/ci` | 0 | 71 OK |
| `python3 -m unittest discover -s tests/kong` | 0 | 10 OK |
| `bash scripts/check_no_litellm.sh` | 0 | |
| `bash tests/compose/check_compose.sh` (`--slot compose`) | 0 | `ok: api and kong share EMBED_MODEL`; `ok: alembic 0008, /healthz and /readyz 200` |
| `bash tests/kong/check_kong.sh` (`--slot compose`, config and http) | 0 | `ok: check_kong.sh all`, case_gzip and case_batch ok |
| `git grep` of the last criterion (plan command 13) | 1 | prints nothing (pass) |
| `git grep -n KongTransport -- backend/src/retrieval` | 1 | prints nothing |
| coverage unit, integration, `coverage_gate.sh origin/master` | 0 | total 99.12%; changed lines 90, missing 0 |

### Decisions

- The halfvec limit (plan-check N1) also applies to cache entries: an entry above 65504 is embedded again.
- Not run: `check_image.sh` (not a gate, red on master), no live OpenAI call (UNVERIFIED: real reply shape and gzip).

### For the PR text

- A local `.env` with `EMBED_MODEL=voyage-4` gives full text only until it is updated.
- An api image rollback across 0008 needs `alembic downgrade 0007` first.
