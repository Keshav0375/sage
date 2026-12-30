# E2-T8 research: OpenAI embeddings through Kong, generation 2, Kong entrypoint hardening (D16)

Parts (all in `research/`): `embed-client.md`, `retriever.md`, `migration.md`, `kong-and-config.md`, `removed-names-and-guards.md`.
Where a part and this file differ, this file wins (Decisions 1, 2, 9). Code paths are relative to the worktree
`context/.runtime/sde/worktrees/E2-T8`; `W` = its `backend/`. Nothing was executed in this stage: researcher and parts have no shell.

## Criteria

1. Body is exactly `model`, `input`, `dimensions`; cassette replays in input order. New `EmbedClient`; no embeddings cassette exists today.
2. Document path cached by sha256, model and dim; query path never. Today's key has no dim (`W/src/retrieval/embeddings.py:87-88`).
3. 429 x3, transport error, bad body, over-time call: `EmbedUnavailable`, then full text with `degraded=True`.
4. OR words only when there is no query vector; `-custody "rule` raises nothing.
5. Generations `1|voyage-4|1024|retired` and `2|text-embedding-3-small|1024|active`, gen 2 index, new tenant on 2; up, down, up.
6. S3 cache: a second run makes 0 calls; a corrupt object is embedded again.
7. `check_compose.sh` fails when `api` and `kong` get different `EMBED_MODEL` values.
8. All suites and gate scripts pass; the removed names are gone.
9. D16 (not in the ticket): `KONG_LOG_LEVEL` allow-list, `__` refused in `EMBED_MODEL` and `OPENAI_UPSTREAM_URL`, anchored CI command checks.

## Code today

### Transport, injection, gzip
- Protocol, `W/src/llm_gateway/types.py:146-151`: `class KongPost(Protocol): async def post_json(self, role: Role, body: dict[str, Any],
  timeout_s: float) -> dict[str, Any]: ...`. `KongTransport.post_json` (`transport.py:146-156`) adds optional keyword ids only, so it fits.
- **An import check enforces it**: `W/tests/unit/test_import_rules.py:41-48` lets `src/retrieval/` import only `src.<module>.interfaces` or
  `.types`, `TYPE_CHECKING` imports included; `:74` plants `from src.llm_gateway.transport import KongTransport` as a bad case.
  So: `EmbedClient(settings: Settings, transport: KongPost, cache: EmbeddingCache)`.
- `W/src/main.py:44-83` builds no transport, model HTTP client, ledger or `Retriever`; only tests do. Nothing to wire here; E2-T11 builds them.
- **Gzip works today, without code of ours.** Set: httpx default header, `httpx/_client.py:120-122` and `:305-316`
  (`gzip, deflate`), merged by `build_request` (`transport.py:249-255`). Kong then sets `gzip` itself (`kong/kong.yml.tmpl:52`).
  Decoded: `transport.py:259` -> `_client.py:1637` `aread()` -> `_models.py:994-1005`, before `response.json()` (`transport.py:163`).
  **Missing: only a test.** Client side: new `test_embed.py::test_gzip_reply` (also asserts `gzip` in the request header). Kong side: exists,
  `case_gzip` in `tests/kong/http_cases.py:209-226`, run by `check_kong.sh http`. A cassette cannot test it (`http_replay.py:48` drops the header).

### One time limit, cancel, ledger
`timeout_s` of `post_json` is per socket operation. The total is one `asyncio.timeout(EMBED_QUERY_TIMEOUT_MS / 1000)` in `embed()` around all
batches, attempts and back-off sleeps; `embed_documents` has one per batch, cache I/O outside it. Catch the builtin `TimeoutError` outside the
block; `httpx.TimeoutException` is not one, it is a `TransportError`. Never catch `CancelledError`.

| Deadline hits | Connection | Ledger | Vector |
|---|---|---|---|
| before the reply headers | closed (`httpcore/_async/http11.py:132-136`, `:238-250`) | no row; may still be billed (E2-T13) | none |
| during the body | closed (`httpx/_client.py:1641-1643`) | no row, although a 2xx (E2-T13) | none |
| during the 0.1 s ledger wait (`transport.py:169`) | already back in the pool | one row: the write is its own task (`:180`) | **lost**: degraded |

Non-2xx, local 413 and transport errors give no row. A complete 2xx always gives one, estimated without usable `usage`.

### What `post_json` can raise
| Raised | Client |
|---|---|
| `HTTPStatusError` 429 or >= 500; `httpx.TransportError` | retry up to `EMBED_MAX_ATTEMPTS`, then `EmbedUnavailable` |
| other `HTTPStatusError`, the local 413 (`transport.py:257-258`) included | fail at once |
| `httpx.DecodingError` (broken gzip; a `RequestError`, **not** a `TransportError`; no ledger row) | fail at once |
| `httpx.InvalidURL` (**not** an `HTTPError`; `http://kong:abc/llm` passes boot) | fail at once |
| `ValueError` (not JSON), `RecursionError` (deep JSON) | fail at once |
| result not a dict; no `data`; wrong, repeated, bool or float index; vector not a list (base64), or with bool, NaN, infinity, string | `EmbedUnavailable` |
| finite numbers of the wrong length | `EmbedDimMismatch`, not caught by the retriever (arch 12.2 stage 6) |

Today `embeddings.py:272-281` raises `EmbedDimMismatch` for every unusable vector, which escapes the retriever. That is a full-text guarantee
bug to fix in the move. Error text: status or class name only; `str(exc)` of httpx holds the URL and the request holds the `apikey`.

### Batch size
Cap 1,048,576 bytes (`transport.py:23`, Kong the same). 64 x 512 tokens: 182,078 bytes measured by E2-T5. A larger batch: local 413, not sent, not
split, `EmbedUnavailable`.

### Retriever (`W/src/retrieval/retriever.py`)
- `:51` `FROM chunks, websearch_to_tsquery('simple', :query) q`; `:77` `def statement(gen: int, *, dense: bool)`; `:105` `embed([query], "query")`;
  `:107` catches only `EmbedUnavailable`; `:109` reads the pointer; `:127` the FTS-only read, used both without a vector and after a dense timeout.
- After a dense timeout `embedding` is still set, so `any_word=embedding is None` keeps all words there. **No test pins that today**
  (`test_retrieval_sql.py:230-236` uses one word).
- PostgreSQL 17: `plainto_tsquery` joins with `&` only, never `<->`, also for hyphens and URLs; quotes and backslashes in lexemes are doubled on
  output; the cast does not normalise again. No word: NOTICE, 0 rows. The bind type is `text`, as today.
- A URL lexeme can hold `&` (`example.com/a?x=1&y=2`), never a space, so replace `' & '`, not `'&'` (Decision 3).

### Can old and new vectors mix?
Yes, today and with the ticket as written: the retriever reads `active_embed_gen` only (`retriever.py:31`), while the vector comes from
`Settings.embed_model`; nothing compares them, and the length is 1024 for both.

| Case | Without a guard |
|---|---|
| `EMBED_MODEL` set to another valid model (`text-embedding-3-large`; the variable is now shared, so Kong agrees) | silent mixing |
| new api on a database not yet at 0008, or the old image after 0008 | mixing (compose runs migrate first; the api checks nothing) |
| pointer set back to gen 1 (`retired` blocks only `rollback` and `activate`, `generations.py:165,179`) | mixing |
| stale `EMBED_MODEL=voyage-4` in a local `.env` | OpenAI should refuse it (UNVERIFIED): degraded |
| public tenant on another generation | rows missing, no mixing: the caller's generation filters both |

The arch states the rule ("vectors of two models never mix", 05-1 5.14, 12.2) but asks for no check. Decision 1 adds one.

### Migration
- Head is `0007`; next free is **`0008`**. `W/migrations/env.py:17-24` runs the whole command in one transaction, so an error in the middle rolls back
  rows, index, default and the NO FORCE too.
- No policy on `embedding_generations` or `tenants` names `fa_owner` (`0003_roles_rls.py:163-179,237-238`, `0005:24-27`). Without NO FORCE, as
  `fa_owner`: INSERT fails (42501); UPDATE and DELETE change 0 rows in silence. Index, default and FK checks need no lift.

### Kong, compose, settings
- `kong/entrypoint.sh:17-18` `check_chars` allows `[A-Za-z0-9._-]`; `:40-41` uses it for `EMBED_MODEL`; `:49` allows `[A-Za-z0-9._:-]` in the
  upstream host; `:53` `[ "${KONG_LOG_LEVEL:-}" != debug ] || fail ...`.
- `"debug "` differs from `debug`, and Kong trims the value. `__OPENAI_API_KEY__` is letters and `_`; sed writes it at `:56-60` and expands it at `:67`.
  Both were reproduced on the image by the E2-T5 review.
- Compose: `KONG_LOG_LEVEL` is **not passed** to kong; `OPENAI_UPSTREAM_URL: ${OPENAI_UPSTREAM_URL:-}` (`docker-compose.yml:145`);
  `EMBED_MODEL: text-embedding-3-small`, a literal (`:151`). api and migrate get `EMBED_MODEL` through the pass-through `EMBED_MODEL:` of `x-backend-env`
  (`:38`); there is no `env_file`.
- No caller sets a value the new checks refuse, except `test_render.py:156`, which expects the refusal.
- An empty `EMBED_MODEL` gives kong the default but boots the api with `""`: `embed_model` is not in `_not_blank` (`W/src/config.py:214-226`).
- `tests/ci/test_ci_workflow.py:227-229`: three plain `assertIn` command checks, which a commented line satisfies.

## Arch rules

- ADR-056: "`text-embedding-3-small` with `dimensions=1024`"; no `input_type`.
- 12.2 stage 5: "429/5xx or transport error: 3 calls in total ... then FTS-only with OR words (not all words) and `retrieval_degraded`", all inside
  350 ms. Stage 6: "a wrong embed length (`EmbedDimMismatch`) is not caught by the retriever and does not degrade to FTS".
- 05-1 5.14: "vectors of two models never mix"; "the insert lifts and restores FORCE RLS in one transaction".
- D11, D13: gzip on embeddings, tested. D5: 350 ms stays. D6: migration number and pins. D14: gates after the merge. D16: hardening here.

## Library facts

- `poetry.lock`: httpx 0.28.1, httpcore 1.0.9, alembic 1.20.1 (`transaction_per_migration` False by default), asyncpg 0.31.0, pydantic-settings
  2.16.4 (`env_ignore_empty` False). Python 3.12: `asyncio.timeout` turns its own cancel into `TimeoutError`.
- PostgreSQL 17: "If no policy exists for the table, a default-deny policy is used" (ddl-rowsecurity.html); "a standard index build locks out writes (but not
  reads)" (sql-createindex.html); "NOT DEFERRABLE is the default" (sql-createtable.html). FK checks therefore run at the end of each statement, so
  ALTER TABLE after an UPDATE meets no "pending trigger events".
- Compose: `${VAR:-default}` uses the default when unset or empty; a bare key takes the shell value, else `.env`.
- OpenAI embeddings (read 2026-12-30): 8,192 tokens per input, 2,048 inputs, 300,000 tokens per request; default format `float`.

## Files to change

**New**
- `W/migrations/versions/0008_openai_embed_generation.py`, `down_revision = "0007"`, one `op.execute` per statement, in this order:
  - upgrade: `CREATE INDEX chunks_embedding_gen2_hnsw ON chunks USING hnsw (embedding halfvec_cosine_ops) WITH (m = 16, ef_construction = 64)
    WHERE kind = 'child' AND embed_gen = 2`; NO FORCE on `embedding_generations` and `tenants`; INSERT `(2, 'text-embedding-3-small', 1024, 'active')`;
    `UPDATE tenants SET active_embed_gen = 2`; default 2; `UPDATE embedding_generations SET status = 'retired' WHERE model_id = 'voyage-4'`; FORCE on both.
  - downgrade: drop the index; NO FORCE on both; gen 1 `active`; `UPDATE tenants SET active_embed_gen = 1`; default 1; `DELETE ... WHERE gen = 2`; FORCE on both.
  - With gen 2 chunks the DELETE fails (23503, FK of `chunks.embed_gen`) and all rolls back, as intended. All tenants move, also one on a
    third generation. Do not use `owner_sql` (it commits), `IF NOT EXISTS` or `ON CONFLICT`.
  - Docstring: an image rollback across 0008 needs `alembic downgrade 0007` first. `shortcut:` comment on the plain CREATE INDEX (blocks writes).
- `W/tests/unit/test_embed.py`; `W/tests/fixtures/cassettes/openai_embeddings.json` (hand-made, a `note` says so; no `authorization` or `api-key`).

**Code and config**

| Path | What |
|---|---|
| `W/src/retrieval/embeddings.py` | add `EmbedClient` (sketch in `research/embed-client.md`, "For the plan"); `cache_key(text, model, dim)`; `VoyageClient` keeps constructor (with `cache`, `on_spend`) and `rerank`; `voyage_post` one try, no `max_attempts`; docstrings `:1,:34,:155` |
| `W/src/retrieval/interfaces.py:3,8,16` | drop `Literal` and `InputType`; `embed(self, texts)` |
| `W/src/retrieval/retriever.py` | `{words}` slot in `_FTS`; `statement(gen, *, dense, any_word=False)`; `_read(..., any_word=False)`; `:105` `embed([query])`; `:127` `any_word=embedding is None`; model guard (Decision 1); `shortcut:` comment |
| `W/src/retrieval/generations.py:77-79` | docstring: a waiting owner step now also queues queries (Decision 1) |
| `W/src/config.py:163-176`, `:214-226` | default `text-embedding-3-small`; `embed_max_attempts` (3, 1 to 10), `embed_backoff_ms` (100, >= 0) replace the two `voyage_*`; comments; `embed_model` in `_not_blank` |
| `.env.example:109-118` | same keys and comments, "api and kong both read it" |
| `docker-compose.yml:36-37`, `:151` | two removed keys out, two new pass-through keys in; `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}` on kong |
| `kong/entrypoint.sh` | after `:41` and `:44`: `case "$embed" in *__*) fail ...`, the same for `$upstream`; `:52-53`: `case "${KONG_LOG_LEVEL:-notice}" in info \| notice \| warn \| error \| crit \| alert \| emerg) ;; *) fail ...`. Unset and empty pass. Not in `check_chars`: a real key may hold `__` |
| `README.md:91`, `docs/testing.md:47-57` | only rerank still calls Voyage; list the new cassette |

**Pins of the old head** (grep `0007|HEAD|alembic_version` over the whole worktree): `W/tests/test_migrations.py:36`, `tests/compose/check_compose.sh:141,144`,
`W/tests/docker/check_image.sh:139-140`. `test_v3_schema.py` and `test_rls_roles.py` import `HEAD`.

**Tests and guards that go red**

| Path | What |
|---|---|
| `W/tests/llm_gateway/test_cassettes.py:82` | **not in the ticket**: demands exactly its 7 `openai_*` names; allow `openai_embeddings` |
| `W/tests/integration/test_leak_matrix.py:161` | **not in the ticket**: `"UPDATE 1"` becomes `"UPDATE 2"` |
| `tests/kong/test_render.py:230-237` | `EMBED_MODEL` moves into the loop of `${NAME:-default}` lines; delete `:237` |
| `W/tests/test_service_gate.py:44` | 16 to 18 (two new tests in `test_retrieval_sql.py`); no other count changes |
| `W/tests/test_settings.py:56` | `EMBED_MODEL` in the empty-value list; asserts for the defaults. It has no case for the removed keys, and `EMBED_MODEL` is not in `KONG_ONLY_KEYS`: nothing to drop |
| `W/tests/integration/test_v3_schema.py:329,437,554-556,750,752` | default `2`; seed `embed_gen` 2; two rows with `ORDER BY gen` (heap order changes); extra generation 3 |
| `W/tests/integration/test_retrieval_sql.py:23,40-52,120,161,164,171,181,182` | `embed(texts)`, `calls == [["custody"]]`; extra generation 3; `statement(2, ...)`; gen 2 index name |
| `W/tests/integration/test_generations.py` | old 1 to 2, new 2 to 3, third 3 to 4; line table in `research/migration.md`. `:120` `Validation(3, 0.0)` becomes `Validation(2, 0.0)`. Model `text-embedding-3-small` at `:60,75,101,204,213,228,253,372`, else the guard makes `:299` fail. Rebuild test on `EmbedClient.embed_documents` |
| `W/tests/integration/test_embedding_cache_s3.py` | `EmbedClient` over `KongTransport`; still 3 tests |
| `W/tests/unit/test_generations_sql.py:15-42` | model literals |
| `tests/ci/test_ci_workflow.py:227-229` | exact lines: `assertRegex(job_block(job), rf"(?m)^      - run: {re.escape(command)}$")` for the three commands (`ci-kong.yml:46,47,56`). Not the `not_comment` prefix of `:216`: `- run: true # bash ...` passes it |
| `tests/compose/check_compose.sh`, after `:92` | the probe: `EMBED_MODEL=probe-embed-model docker compose --env-file "$ENV_FILE" config --format json` into python, which prints only the two values (the config holds the key). A literal is not interpolated, so restoring it fails |

**Delete:** `W/scripts/spikes/s_v1_voyage.py`, `W/tests/spikes/test_s_v1_script.py`, `W/tests/unit/test_voyage_embed.py`. Nothing else imports them;
`test_spike_result_files.py:18-42` reads only `docs/spikes/S-V1.md`, which stays.

### Every remaining use of the removed names
Full tables with grep patterns and counts: `research/removed-names-and-guards.md` section 1. Outside the three deleted files:

| Name | Uses |
|---|---|
| `InputType`, `input_type` | `interfaces.py:8,16`; `embeddings.py:22,169,177,184,250,258`; `test_retrieval_sql.py:23,46,48,49`; `docs/spikes/S-V1.md:34,39,47` (history, stays) |
| `embed` on `VoyageClient` | `embeddings.py:169-189`; `test_embedding_cache_s3.py:47-48`; `test_generations.py:367,373`; through `Embedder`: `retriever.py:105` |
| `VOYAGE_MAX_ATTEMPTS`, `voyage_max_attempts` | `.env.example:113`; `config.py:168`; `embeddings.py:57,66`; `docker-compose.yml:36` |
| `VOYAGE_BACKOFF_MS`, `voyage_backoff_ms` | `.env.example:114`; `config.py:169`; `embeddings.py:68`; `docker-compose.yml:37` |
| `s_v1_voyage` | `docs/spikes/S-V1.md:20,99` (history, stays) |

Stay until E2-T9: `VoyageClient.rerank`, `voyage_post`, `VoyageError`, `PROVIDER`, `SpendCallback`, `RerankUnavailable`, `VOYAGE_API_KEY`, `VOYAGE_BASE_URL`,
`voyage_rerank.json`, `backend/pyproject.toml:23`. `rerank.py` and `test_rerank.py` do not change.
`fit_gate.py --check` reads `gate_demo_set.json` and `gate_thresholds.json`; `check_gate_committed.py` compares `RERANK_MODEL`. This ticket changes neither.

Rules for new code: no `text-embedding-` in `W/src` outside `config.py` and `llm_gateway/prices.py`, comments too (`test_no_hardcoded_models.py:17`); no
`kong_llm_base_url` in `retrieval` (`test_import_boundary.py:14-17`); each SQL string on `chunks` keeps both validity predicates; changed lines 90% covered.

## Tests

Names in **bold** are fixed by the ticket. Unit helper: `EmbedClient` over the real `KongTransport` on `httpx.MockTransport`, with `FakeLedger`,
`build_settings`, `drain` from `tests/llm_gateway/support.py`.

| Criterion | Test |
|---|---|
| 1 | `test_embed.py::`**`test_request_body`** (both methods), **`test_replay`** (`data` stored in reverse order, one served call), `test_gzip_reply` |
| 2 | **`test_cache_key_and_hit`**, **`test_query_not_cached`** |
| 3 | **`test_failures_are_unavailable`**: every row of the error table with its call count (3 for retried, 1 for the rest, 0 for an over-cap body or a bad URL), and a hang with `EMBED_QUERY_TIMEOUT_MS=20`; `test_retries_then_succeeds`; `test_deadline_covers_attempts_and_backoff` (429 with a 60 s back-off ends at once); `test_dim_mismatch_raises`. Retriever: `test_retrieval_sql.py::`**`test_degrades_to_fts_only`** (exists) |
| 4 | `test_retrieval_sql.py::`**`test_or_words_without_vector`**: one chunk "custody rules" with `axis=None`. Failing embedder: "custody zebra" and `-custody "rule` find it, `""` finds nothing, a URL with `&` raises nothing. Working embedder: "custody zebra" is empty, and `statement(2, dense=True)` holds `websearch_to_tsquery`. Slow `_DENSE` patch: empty, `degraded` (all words after a timeout) |
| never mix | `test_retrieval_sql.py::test_other_model_is_full_text_only`: working embedder, `EMBED_MODEL="text-embedding-3-large"`; a chunk that only the dense leg finds is absent, a chunk with the word is returned, `degraded=True`, log reason `embed_model_mismatch` |
| 5 | `test_v3_schema.py::`**`test_keys_checks_and_defaults`**; `test_generations.py::`**`test_downgrade_of_0005`**, extended: at 0007 insert one tenant row, then as **`fa_owner`** (pattern `test_llm_ledger.py::test_backfill_as_owner`) upgrade, `downgrade 0004`, upgrade; assert pointer, rows and `relforcerowsecurity` each time. The other migration runs are superuser or have no tenant row and cannot see a missing NO FORCE. In `test_rollback`: `rollback(a, 1)` raises `retired` |
| 6 | `test_embedding_cache_s3.py::`**`test_second_run_zero_calls`**, **`test_corrupt_object_is_reembedded`** |
| 7 | the probe in `check_compose.sh`; `test_render.py::test_compose_model_env` |
| 8 | the commands of the criterion |
| 9 | `test_render.py::test_debug_log_level_refused`, extended (`debug`, `debug `, ` debug`, `DEBUG`, `verbose` refused; empty and the seven levels pass); new `test_placeholder_in_value_refused` (`__OPENAI_API_KEY__` and `__KONG_LLM_API_KEY__` in each of the two variables). Both assert that no key marker is in stdout or stderr and no file is written. `test_ci_workflow.py::test_kong_jobs_run_the_checks` |

Trap: the `delays` fixture to port from `test_voyage_embed.py` patches `asyncio.sleep` for everything, `FakeLedger.append` too (zeros in the list).

## Same-file risk

- E2-T15 is held until this ticket ends (`docker-compose.yml`, `test_settings.py`). E2-T9 comes after it on the same files. E2-T13 and E2-T17 take later
  migration numbers. No other open ticket runs beside it. If another migration lands first, `0008` and every pin move.

## Decisions

1. **Add the never-mix check in the retriever** (not in the ticket; the arch rule has no enforcement today). The pointer lookup also reads the model:
   `SELECT g.gen, g.model_id FROM tenants t JOIN embedding_generations g ON g.gen = t.active_embed_gen WHERE t.id = :tenant_id`. When a vector exists and
   `model_id != settings.embed_model`: log `retrieval_degraded` with reason `embed_model_mismatch` and set `embedding = None`, so OR-word full text
   runs. About 5 lines; `fa_app` and `fa_eval` may read the table (`0003:77-78,237`). It closes every mixing row above on the read side. Cost: queries now
   take ACCESS SHARE on `embedding_generations`, so the owner step `owner_sql` (ACCESS EXCLUSIVE, gives up after 2 s) can hold a query back while
   it waits or runs; say so in its docstring.
2. `test_service_gate.py` goes to 18, not the 17 of the parts, because the check of Decision 1 gets its own test.
3. `replace(..., ' & ', ' | ')` with spaces, not the ticket's `'&'`: same result for normal text, and URL lexemes stay whole.
4. Bool, NaN, string or base64 vectors are a bad body (`EmbedUnavailable`); `EmbedDimMismatch` is for length only (ticket line 26).
5. `DecodingError` is not retried: the ticket retries 429, 5xx and transport errors, and a broken 2xx is paid for without a ledger row.
6. No literal `Accept-Encoding` in code: httpx sends it and Kong sets it again. The test pins D11 and D13. `transport.py` does not change.
7. A vector lost in the 0.1 s ledger wait is accepted: the result is full text and the spend is recorded. `shortcut:` comment in `embed()`.
8. Retire by `model_id = 'voyage-4'`, not only `gen = 1`: it also closes a hand-made third generation of the old model. Index before the lift: CREATE INDEX
   takes its lock on `chunks` before the one on `tenants`.
9. `Validation(2, 0.0)` at `test_generations.py:120` (one part said 4): both differ from 3, and 2 is the plain swap.
10. `embed_model` in `_not_blank`: an empty value stops the boot, as for `ANSWER_MODEL`, instead of a silent difference with kong.

For later tickets: E4 ingest must compare `EMBED_MODEL` with the generation it writes into (the check above covers reads only). E2-T9 meets
`test_cassettes.py:82` again. E2-T13 owns the calls that leave no row. E2-T11 wires `EmbedClient`. `KONG_NGINX_*` logging stays with E7-T8.

## Unverified

- Nothing was run: SQL, shell snippets, the compose probe and all "goes red" claims come from source and docs. The named tests prove them.
- Real OpenAI: reply shape, gzip, and its answer to an unknown model. Demo: hand-made cassette, `tests/kong/stub_openai.py`,
  `KONG_LLM_API_KEY=demo-kong-llm-key`. Live check: E9-T1.
- How much a normal ledger write takes from the 350 ms. The FK constraint names and the heap order of the generation rows are inferred.
- Kong's trimming of `KONG_LOG_LEVEL` was read at tag 3.9.1; the leak itself was reproduced on the 3.9.5 image (E2-T5 review).
