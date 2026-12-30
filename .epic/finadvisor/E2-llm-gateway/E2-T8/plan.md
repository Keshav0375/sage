# E2-T8 plan

`W/` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T8/` (base `f7d5395`). Line numbers are
those of the worktree before any edit. Order: the test-writer does part A, then the editor does part B. Nobody
redesigns. Names in **bold** are fixed by the ticket. `W` (no slash) is the runner prefix defined under
"Commands to prove it". Wrap every Python line, comments included, at 100 columns (ruff), also where this plan
shows a longer one.

## Criteria

1. Body is exactly `model`, `input`, `dimensions: 1024`; cassette replays in input order, 0 live calls ->
   `W/backend/tests/unit/test_embed.py::`**`test_request_body`**, `::`**`test_replay`** (unit).
   Gzip reply decoded and gzip asked for (D11, D13) -> `test_embed.py::test_gzip_reply` (unit).
2. Document path cached by sha256, model, dim; query path never cached ->
   `test_embed.py::`**`test_cache_key_and_hit`**, `::`**`test_query_not_cached`** (unit).
3. 429 x3, transport error, bad body, over-time call -> `EmbedUnavailable`; full text with `degraded=True` ->
   `test_embed.py::`**`test_failures_are_unavailable`**, `::test_retries_then_succeeds`,
   `::test_deadline_covers_attempts_and_backoff` (the total limit covers retries and back-off),
   `::test_query_deadline_spans_batches`, `::test_document_batch_deadline`, `::test_dim_mismatch_raises` (unit);
   `W/backend/tests/integration/test_retrieval_sql.py::`**`test_degrades_to_fts_only`** (integration, exists).
4. OR words only without a query vector; `-custody "rule` raises nothing ->
   `test_retrieval_sql.py::`**`test_or_words_without_vector`** (integration, new).
5. Generations `1|voyage-4|1024|retired` and `2|text-embedding-3-small|1024|active`, gen 2 index, new tenant on 2;
   up, down, up -> `W/backend/tests/integration/test_v3_schema.py::`**`test_keys_checks_and_defaults`**,
   `test_generations.py::`**`test_downgrade_of_0005`** (extended, runs as `fa_owner`), `::test_rollback`
   (gen 1 is retired) (integration).
6. Second run 0 calls, corrupt object embedded again ->
   `W/backend/tests/integration/test_embedding_cache_s3.py::`**`test_second_run_zero_calls`**,
   `::`**`test_corrupt_object_is_reembedded`** (integration).
7. `check_compose.sh` fails when `api` and `kong` differ in `EMBED_MODEL` -> the probe in
   `W/tests/compose/check_compose.sh`; `W/tests/kong/test_render.py::test_compose_model_env`. "Restoring the
   literal makes it fail" is proven by the test-writer's red run (A, last step), while the literal is still there.
8. Suites, gate scripts and the grep for removed names -> no test of its own: it is the run of the commands below.

Model guard (Decision 1, not in the ticket) -> `test_retrieval_sql.py::test_other_model_is_full_text_only`
(integration, new); the N2 assert `assert not result.degraded` in
`::test_active_generation_only_and_hnsw_used`.

D16 (not in the ticket):
- `KONG_LOG_LEVEL="debug "` and other values refused, no key in the output ->
  `W/tests/kong/test_render.py::test_debug_log_level_refused` (extended).
- `__` refused in `EMBED_MODEL` and `OPENAI_UPSTREAM_URL`, no key in the output ->
  `test_render.py::test_placeholder_in_value_refused` (new).
- Anchored CI command checks -> `W/tests/ci/test_ci_workflow.py::test_kong_jobs_run_the_checks` (a `^      - run: `
  regex cannot match a commented or prefixed line).

Cache behaviour (N4), all in `test_embed.py`: `test_cache_hit_skips_call`, `test_cached_per_batch`,
`test_cache_failure_keeps_the_embedding`, `test_corrupt_cache_entry_is_reembedded`,
`test_empty_input_makes_no_call`, `test_batches_keep_input_order`, `test_key_not_leaked`.

## Edits (in order)

### A. Test-writer (tests, test scripts, cassette; no product code)

A1. New `W/backend/tests/unit/test_embed.py`. Read `tests/unit/test_voyage_embed.py` first and port from it (A2
deletes it). No network, no key, no Docker.
- Imports: `FakeLedger`, `build_settings` from `tests.llm_gateway.support`; `replay` (`# noqa: F401`, fixture)
  from `tests.helpers.http_replay`; `KongTransport`, `build_http_client` from `src.llm_gateway.transport`;
  `EmbedClient`, `EmbedDimMismatch`, `InMemoryEmbeddingCache`, `cache_key` from `src.retrieval.embeddings`;
  `EmbedUnavailable` from `src.retrieval.interfaces`.
- `KEY = "unit-kong-llm-key"` (from `TEST_ENV`), `DIM = 1024`, `vector(text, dim=DIM) = [float(len(text))] * dim`.
- `Stub(*statuses, dim=DIM)` like today's: replies `statuses` in order, then 200; data reversed;
  `usage: {"prompt_tokens": 7}`; non-200 body `echo {KEY}`; keeps `requests`; property `inputs`.
- `client(handler, cache=None, ledger=None) -> EmbedClient`: `settings = build_settings()`,
  `EmbedClient(settings, KongTransport(settings, httpx.AsyncClient(transport=httpx.MockTransport(handler)),
  ledger or FakeLedger()), cache or InMemoryEmbeddingCache())`.
- Autouse fixture: `EMBED_BACKOFF_MS=0`, `EMBED_QUERY_TIMEOUT_MS=5000` (tests that need other values set them
  again, before building the client).
- `delays` fixture: today's (patches `asyncio.sleep`, records), **not** autouse, no Voyage key. `FakeLedger.append`
  also calls `sleep(0)`, so zeros appear after the back-off entries: assert only `delays[0]`, `delays[1]`.
- `test_request_body`: one `embed(["a"])`, one `embed_documents(["bb"])`; each request: path `/llm/embeddings`,
  JSON `== {"model": "text-embedding-3-small", "input": [...], "dimensions": 1024}`,
  `"gzip" in request.headers["accept-encoding"]` (never equality, N5).
- `test_replay(replay)`: `handle = replay("openai_embeddings")`; `async with build_http_client() as http:` real
  `KongTransport` + `FakeLedger` + `EmbedClient`; `embed_documents(["first passage", "second passage"])`
  `== [[0.5] * 1024, [0.25] * 1024]`; `len(handle.served) == 1`; one ledger row, `estimated is False`.
- `test_gzip_reply`: handler asserts `"gzip"` in the request's accept-encoding and returns 200 with headers
  `content-encoding: gzip`, `content-type: application/json` and `content=` an async generator yielding
  `gzip.compress(json.dumps(body).encode())`; vectors come back; one ledger row with `estimated is False`,
  `tokens_in == 7`.
- `test_cache_key_and_hit`: two `embed_documents(["a"])` over one cache: equal results, one request;
  `key = f"{hashlib.sha256(b'a').hexdigest()}:text-embedding-3-small:1024"`;
  `cache_key("a", "text-embedding-3-small", 1024) == key`; `await cache.get(key) == vector("a")`.
- `test_query_not_cached`: two `embed(["a"])`: two requests; `cache.get(key)` is None.
- `test_failures_are_unavailable`, parametrised `(handler factory, env, calls, match)`; uses `embed`, inside
  `async with asyncio.timeout(5)`; count calls in a wrapper `def counted(request): calls.append(request); return
  handler(request)`; assert `pytest.raises(EmbedUnavailable, match=match)`, `len(calls) == calls`,
  `KEY not in str(exc.value)`, `exc.value.__cause__ is None`. Cases:
  - 3 calls: `Stub(429, 429, 429)` "HTTP 429"; `Stub(500, 502, 503)` "HTTP 503"; raises
    `httpx.ConnectError(f"boom {KEY}")` "ConnectError"; raises `httpx.ReadTimeout` "ReadTimeout".
  - 1 call: `Stub(400)` "HTTP 400"; `Stub(307)` "HTTP 307"; broken gzip (200, `content-encoding: gzip`, async body
    `b"not gzip"`) "DecodingError"; and, match "embeddings failed": `b"<html>"`; `b"[]"`; `b"{}"`; data with only
    index 1; `"index": False`; `"embedding": "AAAA"`; `[True] * DIM`; `[float("nan")] * DIM` (send
    `content=json.dumps(...)`, which writes `NaN`); `b"[" * 100_000`.
  - 0 calls: input `["x" * 1_100_000]` "HTTP 413"; env `KONG_LLM_BASE_URL=http://kong:abc/llm` "InvalidURL".
  - hang: `async def` handler awaiting `asyncio.Event().wait()`, env `EMBED_QUERY_TIMEOUT_MS=20`, 1 call,
    "deadline". (The input is a case parameter, default `["a"]`.)
- `test_retries_then_succeeds` (`delays`): `EMBED_BACKOFF_MS=100`, `Stub(429, 429)`; vectors; 3 requests;
  `0.05 <= delays[0] <= 0.15`, `0.1 <= delays[1] <= 0.3`; exactly one ledger row.
- `test_deadline_covers_attempts_and_backoff` (real sleep): `EMBED_BACKOFF_MS=60000`,
  `EMBED_QUERY_TIMEOUT_MS=20`, `Stub(429)`; inside `asyncio.timeout(5)`: raises "deadline"; 1 request.
- `test_query_deadline_spans_batches`: port (fake `loop.time`, `EMBED_BATCH_SIZE=1`, limit 1000 ms, 0.6 s a
  request): `embed(["a", "b"])` raises "deadline"; `embed_documents(["a", "b"])` succeeds.
- `test_document_batch_deadline`: hang handler, `EMBED_DOCUMENT_TIMEOUT_S=0.02`, inside `asyncio.timeout(5)`:
  `embed_documents` raises `EmbedUnavailable` "deadline".
- `test_dim_mismatch_raises`: `Stub(dim=1023)`: `embed` and `embed_documents` raise `EmbedDimMismatch`; nothing
  cached.
- `test_cache_hit_skips_call` (preload "bb": only `["a", "ccc"]` is sent, result order kept).
- `test_cached_per_batch` (`EMBED_BATCH_SIZE=2`, `Stub(200, 400)`: `EmbedUnavailable`; "a", "bb" cached, "ccc" not).
- `test_cache_failure_keeps_the_embedding` (get raises `ValueError`, put raises `OSError`).
- `test_corrupt_cache_entry_is_reembedded`, parametrised: `[0.0]*3`, `"not a list"`, `["x"]*DIM`, nan, bools,
  `[10**400]*DIM`.
- `test_empty_input_makes_no_call`: both methods return `[]`, no request.
- `test_batches_keep_input_order`: `EMBED_BATCH_SIZE=2`, three texts: `inputs == [["a","bb"],["ccc"]]`, results
  in input order.
- `test_key_not_leaked` (`capsys`): broken-put cache, then `Stub(401)`: `KEY` not in `str(exc)`, `repr(exc)`,
  `repr(client)`, `repr(build_settings())`, stdout, stderr.

A2. Delete `W/backend/tests/unit/test_voyage_embed.py` and `W/backend/tests/spikes/test_s_v1_script.py`.

A3. New `W/backend/tests/fixtures/cassettes/openai_embeddings.json`, generated by a throwaway script in the
scratchpad (format of `voyage_rerank.json`): top keys `note` ("HAND-MADE stand-in, not a recording: no real
OpenAI key exists. The shape follows the OpenAI /embeddings reply; the vectors are invented."), `version: 1`,
`interactions`: one `POST http://localhost:8000/llm/embeddings`, status 200, headers
`[["content-type","application/json"]]`, `body_encoding: "utf-8"`, body = compact JSON of
`{"object":"list","data":[{"object":"embedding","index":1,"embedding":[0.25]*1024},{"object":"embedding",
"index":0,"embedding":[0.5]*1024}],"model":"text-embedding-3-small","usage":{"prompt_tokens":6,
"total_tokens":6}}` (reverse order on purpose). The file must not contain `authorization` or `api-key`.

A4. `W/backend/tests/llm_gateway/test_cassettes.py:82`:
`== set(CASES) | {"openai_embeddings"}`, with a short comment that `tests/unit/test_embed.py` replays that one.

A5. `W/backend/tests/integration/test_retrieval_sql.py`
- `:23` drop `InputType`. `:40-52` `FakeEmbedder`: docstring "Stands in for EmbedClient, which costs money";
  `self.calls: list[list[str]]`; `async def embed(self, texts: list[str])`, appends `texts`.
- `:120` `assert embedder.calls == [["custody"]]`.
- `test_active_generation_only_and_hnsw_used` (`:158-185`): extra generation `(3, 'text-embedding-3-small', 1024,
  'building')`; `current` = `"custody gen two"`, `axis=1` (default gen 2); `half_built` =
  `"custody gen three"`, `embed_gen=3`; `retriever.statement(2, dense=True)`; index
  `chunks_embedding_gen2_hnsw`; `active_embed_gen = 3`; after the flip keep the result and assert
  `_ids(result) == {half_built}` **and `assert not result.degraded`** (N2).
- New `test_or_words_without_vector(world, conn, monkeypatch)`: `found = _chunk(conn, world.a, "custody rules",
  axis=None)`; `down = FakeEmbedder(fail=True)`. Inside one `_as_app`:
  - for `"custody zebra"` and `'-custody "rule'` with `down`: `result.degraded` and `_ids == {found}`;
  - `query=""` with `down`: no ids; `query="see example.com/a?x=1&y=2"` with `down`: just returns;
  - working embedder, `"custody zebra"`: `not degraded`, `passages == []`;
  - `"websearch_to_tsquery" in retriever.statement(2, dense=True)` and `"plainto_tsquery"` not in it;
  - then `_chunk(conn, world.a, "unrelated words")` (axis 0, so the slow dense leg has a row), patch `_DENSE` with
    the `pg_sleep(2)` replace of `:230-232`, `_retrieve(query="custody zebra", RETRIEVAL_TIMEOUT_MS="300")`:
    `degraded` and `passages == []` (all words stay after a dense timeout).
- New `test_other_model_is_full_text_only(world, conn, monkeypatch)`: `dense_only = _chunk(conn, world.a,
  "unrelated words")`; `by_word = _chunk(conn, world.a, "custody rules", axis=None)`; patch `retriever.log` with
  `structlog.get_logger()` (as `:289`). Working embedder: `_ids == {dense_only, by_word}`, not degraded. With
  `capture_logs()`, `_retrieve(..., EMBED_MODEL="text-embedding-3-large")`: `_ids == {by_word}`, `degraded`,
  `[e["reason"] for e in logs if e["event"] == "retrieval_degraded"] == ["embed_model_mismatch"]`.

A6. `W/backend/tests/test_service_gate.py:44`: `16` -> `18`. No other count changes: add no other integration test.

A7. `W/backend/tests/integration/test_v3_schema.py`
- `:329` `"tenants.active_embed_gen": "2"`. `:437` (`_row`) `"embed_gen": 2`.
- `:554-556` delete the generations assert from `test_all_tables_exist`. Add to `test_keys_checks_and_defaults`
  (`:575`):
  - `SELECT concat_ws('|', gen, model_id, dim, status) FROM embedding_generations ORDER BY gen`
    `== ["1|voyage-4|1024|retired", "2|text-embedding-3-small|1024|active"]`;
  - `SELECT indexname FROM pg_indexes WHERE indexname = 'chunks_embedding_gen2_hnsw'` returns that name;
  - `_execute(database, "INSERT INTO tenants (id, slug, kind) VALUES (gen_random_uuid(), 'new', 'firm')")`, then
    `SELECT active_embed_gen FROM tenants WHERE slug = 'new'` `== [2]`.
- `test_hnsw_and_gin_indexes` (after `:637`): the same three asserts for `indexes["chunks_embedding_gen2_hnsw"]`
  with `embed_gen = 2`; keep the gen 1 ones.
- `:750` `{"gen": 3, ...}`; `:752` `"embed_gen": 3`.

A8. `W/backend/tests/integration/test_leak_matrix.py:161`: `"UPDATE 1"` -> `"UPDATE 2"`.

A9. `W/backend/tests/integration/test_generations.py`: old generation 1 becomes 2, new 2 becomes 3, third 3
becomes 4; every `"voyage-4"` literal (`:60,75,101,204,213,228,253,372`) becomes `"text-embedding-3-small"`.

| Lines | Change |
|---|---|
| `:33` | `Validation(gen=3, ...)` |
| `:57, :68` | default `gen: int = 3` |
| `:75, :76, :101, :106, :372, :378` | generation argument `3` |
| `:86, :88` | docstring "(gen 2 ids, gen 3 ids)", `for gen in (2, 3)` |
| `:104, :128, :146, :156, :160, :176, :192, :196, :198, :287, :330, :347, :396` | pointer `1` -> `2` |
| `:109, :135` | `(2, "validating")` |
| `:108, :114` and `:120` first case | `Validation(3, ...)` |
| `:120` second case | `Validation(2, 0.0)` ("validation record") |
| `:112, :382` | `(3, "active")` |
| `:115, :322` | pointer `== 3` |
| `:127, :168, :174, :190, :195, :244` | `activate` generation `3` |
| `:147, :151, :152, :153, :157, :375` | `embed_gen=3` |
| `:383` | `WHERE embed_gen = 3` |
| `:159, :170, :237, :238, :257, :276, :320, :341, :395` | `rollback(..., 2)` |
| `:206, :213, :228, :229, :231, :236, :239, :253` | generation argument `3` |
| `:212` | `VALUES (3, 'm', 1, 'building')` |
| `:221, :226` | `chunks_embedding_gen3_hnsw` |
| `:243, :244` | `(3,)`, `(public, 3)` |
| `:264` | `WHERE gen = 3` (and `_status` calls of that test read gen 3 through the new default) |
| `:344, :346` | `_register(world, 4)`, `rollback(a, 4)` |
| `:391, :392` | `active_embed_gen = 3`, `gen = 3` |

- `test_rollback`: after the successful `rollback(a, 2)` add `with pytest.raises(GenerationError,
  match="retired"): await _run(world, a, generations.rollback, a, 1)`.
- `test_rebuild_embeds_only_cache_misses` (`:350-384`): handler `kong` replies `{"data": [...], "usage":
  {"prompt_tokens": 1}}`; `settings = build_settings()`; `transport = KongTransport(settings, http,
  FakeLedger())`; both embeds are `EmbedClient(settings, transport, cache).embed_documents(texts)`; comment "The
  old generation was embedded once". Import swap at `:24`; add imports of `KongTransport`, `build_settings`,
  `FakeLedger`.
- `test_downgrade_of_0005` (`:399-410`), extended. Import `_execute`, `_run_async`, `_settings_env` and
  `_run as _run_child` (this file has its own `_run`) from `tests.test_migrations`, `ROLES` from `src.db.rls`,
  `sys`. Steps:
  1. `_alembic(name, "upgrade", "0007")`, then `_run_async(_execute(name, "INSERT INTO tenants (id, slug, kind)
     VALUES (gen_random_uuid(), 'a', 'firm')"))`. No chunk.
  2. `fa_owner` env as `test_llm_ledger.py::test_backfill_as_owner`: `_settings_env(name)`, set `DB_USER`,
     `DB_PASSWORD=password("fa_owner")`, delete the four `<ROLE>_PASSWORD` keys; a local `owner(*args)` runs
     `[sys.executable, "-m", "alembic", *args]` and asserts returncode 0 with stdout+stderr.
  3. `owner("upgrade", "head")`, check; `owner("downgrade", "0004")`, check; `owner("upgrade", "head")`, check.
     Checks: pointer `SELECT active_embed_gen FROM tenants` is `[2]`, `[1]`, `[2]`; generations (ORDER BY gen) are
     the two rows, `["1|voyage-4|1024|active"]`, the two rows; `SELECT relforcerowsecurity FROM pg_class WHERE oid
     IN ('tenants'::regclass, 'embedding_generations'::regclass)` is `[True, True]` each time; keep the `found`
     asserts `["t|1"]`, `["f|0"]`, `["t|1"]`.

A10. `W/backend/tests/integration/test_embedding_cache_s3.py`: drop `VOYAGE_API_KEY` from the fixture;
`embed_in_a_new_process` builds `settings = build_settings()`, a `KongTransport` on `MockTransport` +
`FakeLedger`, `EmbedClient(settings, transport, S3EmbeddingCache(settings))`, `embed_documents([TEXT])`, then
`await drain(transport)`; reply `usage: {"prompt_tokens": 16}`; keys
`cache_key(TEXT, "text-embedding-3-small", 1024)` at `:62, :69`. Still exactly 3 tests.

A11. `W/backend/tests/unit/test_generations_sql.py:15-42`: every `"voyage-4"` -> `"text-embedding-3-small"`.

A12. `W/backend/tests/test_settings.py`: `:56` add `"EMBED_MODEL"` to the key list; in `test_valid_env_builds`
(`:42`) assert `settings.embed_model == "text-embedding-3-small"` and
`(settings.embed_max_attempts, settings.embed_backoff_ms) == (3, 100)`. Nothing else: no case exists for the
removed keys, and `EMBED_MODEL` is not in `KONG_ONLY_KEYS`.

A13. Head pins `0007` -> `0008`: `W/backend/tests/test_migrations.py:36`; `W/tests/compose/check_compose.sh:141,
:144`; `W/backend/tests/docker/check_image.sh:139` (both places), `:140`.

A14. `W/tests/compose/check_compose.sh`, after `:92`, before the `RUNTIME` exit:

```bash
# One EMBED_MODEL for api and kong. Prints the two values only: the config holds the key.
EMBED_MODEL=probe-embed-model docker compose -p "$PROJECT" --env-file "$ENV_FILE" config --format json | python3 -c '
import json, sys
services = json.load(sys.stdin)["services"]
got = {n: services[n]["environment"].get("EMBED_MODEL") for n in ("api", "kong")}
if set(got.values()) != {"probe-embed-model"}:
    sys.exit("EMBED_MODEL: %s" % got)
' || fail "api and kong do not share EMBED_MODEL"
echo "ok: api and kong share EMBED_MODEL"
```

A15. `W/tests/kong/test_render.py`
- `test_debug_log_level_refused` (`:154-160`): `self.config(KONG_LOG_LEVEL=level)` for `""`, `info`, `notice`,
  `warn`, `error`, `crit`, `alert`, `emerg`; then subtests `debug`, `"debug "`, `" debug"`, `DEBUG`, `verbose`:
  returncode != 0, `KONG_LOG_LEVEL` in stderr, neither `OPENAI` nor `PRIMARY` in stdout+stderr, no file.
- New `test_placeholder_in_value_refused`: `self.config()`; for `("EMBED_MODEL", "{}")` and
  `("OPENAI_UPSTREAM_URL", "http://{}")`, each with `__OPENAI_API_KEY__` and `__KONG_LLM_API_KEY__`: returncode
  != 0, stderr matches `\b<NAME>\b`, neither key in the output, no file.
- `test_compose_model_env` (`:230-237`): add `("EMBED_MODEL", "text-embedding-3-small")` to the loop; delete `:237`.

A16. `W/tests/ci/test_ci_workflow.py:227-229` replace the three `assertIn`:

```python
for job, command in (
    ("kong-config", 'python -m unittest discover -s tests/kong -p "test_*.py"'),
    ("kong-config", "bash tests/kong/check_kong.sh config"),
    ("kong-integration", "bash tests/kong/check_kong.sh http"),
):
    self.assertRegex(job_block(job), rf"(?m)^      - run: {re.escape(command)}$")
```

A17. Red run (before part B; command 1 of "Commands to prove it" first), report the output:
- `W -- python3 -m unittest discover -s tests/kong -p 'test_*.py'`: the two D16 tests and
  `test_compose_model_env` fail.
- `W --slot compose -- env RUNTIME=0 bash tests/compose/check_compose.sh`: must fail with "api and kong do not
  share EMBED_MODEL" (criterion 7).
- `W -- sh -c 'cd backend && poetry run pytest tests/unit/test_embed.py -q'`: import error on `EmbedClient`.

### B. Editor (product code, config, docs)

B1. New `W/backend/migrations/versions/0008_openai_embed_generation.py` (style of 0007: `revision = "0008"`,
`down_revision = "0007"`, one `op.execute` per statement). Docstring: what it does (arch 05-1 5.14, ADR-056,
E2-T8); the downgrade fails while generation 2 chunks exist; an api image rollback across it needs `alembic
downgrade 0007` first (the old image would search generation 2 with `voyage-4` vectors). (criterion 5)

`upgrade()`, in this order:
1. `# shortcut: a plain CREATE INDEX blocks writes to chunks until commit; fine while nothing writes them.`
   `CREATE INDEX chunks_embedding_gen2_hnsw ON chunks USING hnsw (embedding halfvec_cosine_ops) WITH (m = 16,
   ef_construction = 64) WHERE kind = 'child' AND embed_gen = 2`
2. `ALTER TABLE embedding_generations NO FORCE ROW LEVEL SECURITY`; the same for `tenants` (comment: no policy lets
   the owner write, a plain UPDATE matches 0 rows).
3. `INSERT INTO embedding_generations (gen, model_id, dim, status) VALUES (2, 'text-embedding-3-small', 1024,
   'active')`
4. `UPDATE tenants SET active_embed_gen = 2`
5. `ALTER TABLE tenants ALTER COLUMN active_embed_gen SET DEFAULT 2`
6. `UPDATE embedding_generations SET status = 'retired' WHERE model_id = 'voyage-4'`
7. `ALTER TABLE tenants FORCE ROW LEVEL SECURITY`; the same for `embedding_generations`.

`downgrade()`: `DROP INDEX chunks_embedding_gen2_hnsw`; NO FORCE on both (same order); `UPDATE
embedding_generations SET status = 'active' WHERE gen = 1`; `UPDATE tenants SET active_embed_gen = 1`; default 1;
`DELETE FROM embedding_generations WHERE gen = 2`; FORCE on `tenants`, then `embedding_generations`.
No `IF NOT EXISTS`, no `ON CONFLICT`, no `generations.owner_sql`.

B2. `W/backend/src/config.py`
- `:163-164` comment: Voyage is rerank only until E2-T9; the key is optional, without it rerank keeps the RRF order.
- Delete `:167-169` (`voyage_max_attempts`, `voyage_backoff_ms` and their comment).
- `:170` `embed_model` default `"text-embedding-3-small"`, comment "Embeddings through Kong /llm/embeddings
  (ADR-056); api and kong read the same EMBED_MODEL."
- After `embed_batch_size`: comment "Calls per request in total (429, 5xx, transport errors); backoff doubles, with
  jitter."; `embed_max_attempts: int = _env("EMBED_MAX_ATTEMPTS", default=3, ge=1, le=10)`;
  `embed_backoff_ms: int = _env("EMBED_BACKOFF_MS", default=100, ge=0)`.
- `:173-174` comment: remove "(spike S-V1)".
- `:214-226` add `"embed_model"` to the `_not_blank` field list.

B3. `W/backend/src/retrieval/interfaces.py`: `:3` `from typing import Protocol`; delete `:8` `InputType`; `:16`
`async def embed(self, texts: list[str]) -> list[list[float]]: ...`.

B4. `W/backend/src/retrieval/embeddings.py` (criteria 1, 2, 3, 6). No `text-embedding-` and no `kong_llm_base_url`
anywhere in it, comments included. Import `KongPost` from `src.llm_gateway.types` only (never `transport`); import
only `EmbedUnavailable` from `interfaces`.
- Module docstring: embeddings through Kong, Voyage rerank until E2-T9; document vectors cached by sha256, model
  and dim; an error text holds a status or a class name only.
- `EmbedDimMismatch` docstring: "An embedding vector's length is not EMBED_DIM."
- `voyage_post(http, settings, path, body, timeout_s) -> Any`: no `max_attempts`, no loop, one try:
  keep the key check, url and headers. All of this is inside one `try`: `async with asyncio.timeout(timeout_s):
  response = await http.post(...)`; `if response.status_code == 200: return response.json()`;
  `failure = f"HTTP {response.status_code}"`. `except TimeoutError` -> "deadline exceeded";
  `except httpx.RequestError` -> class name; `except ValueError` -> "response is not JSON". Then
  `raise VoyageError(f"Voyage {path} failed: {failure}")`. `test_rerank.py` stays unchanged.
- `cache_key(text: str, model: str, dim: int) -> str` returns `f"{sha256}:{model}:{dim}"`. (Do not touch the other
  `cache_key` in `src/cache/answer_cache.py`.)
- `VoyageClient`: same constructor and `rerank` (drop `max_attempts=1` at `:206`); delete `embed`, `_batches`,
  `_documents`, `_request`, `_usable`, `_read`, `_write`. Docstring: "Voyage rerank only; E2-T9 removes it."
- New `class EmbedClient`, docstring: the `Embedder`, through Kong; only document vectors are cached; the transport
  writes the ledger row.
  - `__init__(self, settings: Settings, transport: KongPost, cache: EmbeddingCache) -> None`.
  - `async def embed(self, texts: list[str]) -> list[list[float]]` (query path, not cached):
    `timeout_s = embed_query_timeout_ms / 1000`; **one** `async with asyncio.timeout(timeout_s)` around all
    batches, attempts and back-off: `return [v for b in self._batches(texts) for v in await self._request(b,
    timeout_s)]`; outside the block `except TimeoutError: raise EmbedUnavailable("embeddings failed: deadline
    exceeded") from None`. Comment: `# shortcut: a reply that lands during post_json's ledger wait (<= 0.1 s) is
    lost to the deadline; revisit if retrieval_degraded shows it.`
  - `async def embed_documents(self, texts: list[str]) -> list[list[float]]`: today's `_documents` with
    `cache_key(text, embed_model, embed_dim)`; each batch's `_request` in its own `asyncio.timeout(
    embed_document_timeout_s)` with the same `except`; cache reads and writes stay outside the limit; each batch
    is written at once.
  - `async def _request(self, texts: list[str], timeout_s: float) -> list[list[float]]`:

```python
body = {"model": self._settings.embed_model, "input": texts, "dimensions": self._settings.embed_dim}
failure = ""
for attempt in range(self._settings.embed_max_attempts):
    if attempt:
        delay = self._settings.embed_backoff_ms / 1000 * 2 ** (attempt - 1)
        await asyncio.sleep(delay * random.uniform(0.5, 1.5))
    try:
        reply = await self._transport.post_json("embeddings", body, timeout_s)
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        failure = f"HTTP {status}"
        if status != 429 and status < 500:
            break
    except httpx.TransportError as exc:
        failure = type(exc).__name__
    except (httpx.HTTPError, httpx.InvalidURL, ValueError, RecursionError) as exc:
        failure = type(exc).__name__
        break
    else:
        return self._vectors(reply, len(texts))
raise EmbedUnavailable(f"embeddings failed: {failure}")
```

  - `def _vectors(self, reply: dict[str, Any], count: int) -> list[list[float]]`: `data = sorted(reply["data"],
    key=lambda item: item["index"])`, indexes and `embedding`s inside `try/except (KeyError, TypeError)`; raise
    `EmbedUnavailable("embeddings failed: unexpected response")` for that, for `indexes != list(range(count))`,
    for any index with `type(i) is not int`, and for any vector that is not a `list` of `_finite` numbers; then,
    only for length, `EmbedDimMismatch(f"an embedding is not {dim} numbers long")`.
  - `_batches`, `_usable` (cache entries only), `_read`, `_write`: moved unchanged.
  - Never catch `CancelledError`; never put `str(exc)` of httpx in a message or log.

B5. `W/backend/src/retrieval/retriever.py` (criteria 3, 4, model guard)
- `:31`:
  `_ACTIVE_GEN = text("SELECT g.gen, g.model_id FROM tenants t JOIN embedding_generations g "
  "ON g.gen = t.active_embed_gen WHERE t.id = :tenant_id")`
- Above `_FTS` add:

```python
_ALL_WORDS = "websearch_to_tsquery('simple', :query)"
# Without a query vector any word matches (arch 12.2 stage 5).
# ' & ' with its spaces keeps a URL lexeme that holds '&' whole.
# shortcut: OR over common words ranks many rows; revisit if the leg hits RETRIEVAL_TIMEOUT_MS.
# Some 14k words overflow the SQL stack; the 16 KB body limit (E2-T16) keeps that out of reach.
_ANY_WORD = (
    "CAST(replace(CAST(plainto_tsquery('simple', :query) AS text), ' & ', ' | ') AS tsquery)"
)
```

- `_FTS` `:51`: `FROM chunks, {words} q` (the two validity predicates stay in the string).
- `statement(gen: int, *, dense: bool, any_word: bool = False)`:
  `leg.format(gen=int(gen), words=_ANY_WORD if any_word else _ALL_WORDS)`.
- `_read(self, gen, params, *, dense: bool, any_word: bool = False)`, passes `any_word` to `statement`.
- `retrieve` `:105`: `[vector] = await self._embedder.embed([query])`. Keep the embed call **before** the pointer
  read. Replace `:109`:

```python
result = await self._session.execute(_ACTIVE_GEN, {"tenant_id": principal.tenant_id})
gen, model_id = result.one()
if embedding is not None and model_id != self._settings.embed_model:
    # Vectors of two models never mix (arch 05-1 5.14): full text only.
    log.warning("retrieval_degraded", reason="embed_model_mismatch")
    embedding = None
```

- `:127`: `rows = await self._read(int(gen), params, dense=False, any_word=embedding is None)`. After a dense
  timeout `embedding` is set, so all words stay.

B6. `W/backend/src/retrieval/generations.py`, `owner_sql` docstring (after `:80`): add "Queries read this table too
(the retriever checks the model), so a waiting or running register step also holds them back."

B7. `W/.env.example:108-119`: rerank block (comment: Voyage rerank only until E2-T9; `VOYAGE_API_KEY` and
`PERSIST_BUCKET` optional, REPLACE_ME or empty reads as not set; without the key rerank keeps the RRF order;
`VOYAGE_API_KEY`, `VOYAGE_BASE_URL` stay). Delete `:113-114`. Embed block (comment "Embeddings through Kong
/llm/embeddings; api and kong both read EMBED_MODEL."): `EMBED_MODEL=text-embedding-3-small`, `EMBED_DIM=1024`,
`EMBED_BATCH_SIZE=64`, `EMBED_MAX_ATTEMPTS=3`, `EMBED_BACKOFF_MS=100` (comment as in config), the two timeouts.

B8. `W/docker-compose.yml`: delete `:36-37`; add `EMBED_MAX_ATTEMPTS:` and `EMBED_BACKOFF_MS:` after
`EMBED_BATCH_SIZE:` in `x-backend-env`; `:151` `EMBED_MODEL: ${EMBED_MODEL:-text-embedding-3-small}`. (criterion 7)

B9. `W/kong/entrypoint.sh` (D16). `__` is not added to `check_chars`: a real key may hold it.
- After `:41`: `case "$embed" in *__*) fail "EMBED_MODEL holds __, which marks a template placeholder" ;; esac`
- Inside `if [ -n "$upstream" ]`, after `:49`:
  `case "$upstream" in *__*) fail "OPENAI_UPSTREAM_URL holds __, which marks a template placeholder" ;; esac`
- Replace `:53` (keep the comment at `:52`):

```sh
case "${KONG_LOG_LEVEL:-notice}" in
  info | notice | warn | error | crit | alert | emerg) ;;
  *) fail "KONG_LOG_LEVEL is not info, notice, warn, error, crit, alert or emerg; debug would log the OpenAI key" ;;
esac
```

B10. Delete `W/backend/scripts/spikes/s_v1_voyage.py`. Keep `docs/spikes/S-V1.md`.

B11. `W/README.md:91`: "Rerank still calls Voyage directly. E2-T9 moves it to OpenAI through Kong."
`W/docs/testing.md`, after `:57`: "`openai_embeddings` (URL `/llm/embeddings`, hand-made vectors) is replayed by
`backend/tests/unit/test_embed.py`."

## Also touched

- Config and env: `config.py`, `.env.example`, `docker-compose.yml`. No change to `.env.integration`,
  `conftest.py::TEST_ENV` or workflow `env:` (all new keys have defaults). Developers set `EMBED_MODEL` in a local
  `.env` (say so in the PR).
- CI: no workflow change; only the assertions of `tests/ci/test_ci_workflow.py`.
- Pinned lists: `test_service_gate.py` (18), head pins (3 files), `test_cassettes.py` name set, `test_leak_matrix.py`.
- Unchanged on purpose: `main.py` (no `Retriever` is built there; E2-T11 wires `EmbedClient`), `transport.py`,
  `rerank.py`, `test_rerank.py`, `kong.yml.tmpl`, dependencies, `0002`.
- Callers checked: `embed` has one product caller (`retriever.py:105`); `VoyageClient` is used by `rerank.py`
  (rerank only) and tests; `cache_key` of embeddings only in the files above; `FakeEmbedder` only in
  `test_retrieval_sql.py`.

## Commands to prove it

From `/Users/keshav/Projects/sage`; `W` = `python3 -I factory/sde/scripts/worktree.py run E2-T8`. Bash timeout 600000;
exit 3 `PENDING` means run the same command again.

1. `W -- sh -c 'cd backend && poetry install --with dev'`
2. `W -- sh -c 'cd backend && poetry run pytest tests/unit/test_embed.py tests/unit/test_rerank.py tests/unit/test_generations_sql.py tests/unit/test_import_rules.py tests/unit/test_retrieval_static.py tests/llm_gateway tests/helpers tests/test_settings.py tests/test_service_gate.py tests/test_import_boundary.py tests/test_no_hardcoded_models.py -q'`
3. `W -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'`
4. `W -- make test-unit`
5. `W --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_retrieval_sql.py tests/integration/test_generations.py tests/integration/test_v3_schema.py tests/integration/test_embedding_cache_s3.py tests/integration/test_leak_matrix.py'`
6. `W --slot integration -- make test-integration`
7. `W -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'`
8. `W -- python3 -m unittest discover -s tests/ci -p 'test_*.py'`
9. `W -- python3 -m unittest discover -s tests/kong -p 'test_*.py'`
10. `W -- bash scripts/check_no_litellm.sh`
11. `W --slot compose -- bash tests/compose/check_compose.sh` (must print `ok: api and kong share EMBED_MODEL` and
    `alembic 0008`)
12. `W --slot compose -- bash tests/kong/check_kong.sh` (config and http, gzip case included)
13. `W -- git grep --untracked -nE 'VOYAGE_(MAX_ATTEMPTS|BACKOFF_MS)|s_v1_voyage\.py' -- backend/src backend/tests docker-compose.yml .env.example`
    prints nothing (exit 1 is the pass).
14. Coverage, after the commit:
    `W -- sh -c 'cd backend && COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" -q --cov --cov-fail-under=0 --cov-report='`;
    `W --slot integration -- env COVERAGE_FILE=.coverage.integration make test-integration PYTEST='poetry run pytest --cov --cov-fail-under=0 --cov-report='`;
    `W -- sh -c 'cd backend && poetry run bash scripts/coverage_gate.sh origin/master'` (80 total, 90 changed lines).

`check_image.sh` is not a gate (red on master, `follow-ups/E2-T10-check-image-red-on-master.md`); only its head
string changes.

## Out of scope

Rerank (E2-T9; `VoyageClient.rerank`, `voyage_post`, `VOYAGE_API_KEY`, `VOYAGE_BASE_URL` stay). Ingest and its
write-side model check (E4). Wiring in `main.py` (E2-T11). Calls that leave no ledger row (E2-T13). `KONG_NGINX_*`
logging (E7-T8). The `config.py` URL strictness follow-up. Quality or live checks (E5-T10, E9-T1).

## Decisions

1. Model guard in the retriever (research Decision 1). N1: it does not cover an old api image on a 0008 database;
   only the `alembic downgrade 0007` rule in the migration docstring does.
2. `test_service_gate.py` is 18: two new integration tests.
3. `replace(..., ' & ', ' | ')`, not the ticket's `'&'`, so URL lexemes stay whole.
4. Bool, NaN, string, base64 or non-list vectors are `EmbedUnavailable`; `EmbedDimMismatch` is for length only.
5. `DecodingError` is not retried (ticket: 429, 5xx, transport errors; a broken 2xx is paid with no ledger row).
6. No literal `Accept-Encoding` in code: httpx sends it and Kong sets it again; `test_gzip_reply` pins it.
7. A vector lost in the 0.1 s ledger wait is accepted (`shortcut:` comment).
8. Retire by `model_id = 'voyage-4'`; the index is built before the FORCE lift (lock order).
9. `embed_model` joins `_not_blank`: an empty value stops the boot instead of differing from kong.
10. N3 (OR chain stack depth) is a `shortcut:` comment; no code, the edge body limit keeps it unreachable.
11. Criterion 7's negative half is proven by the red run, not by a second self-test in the script.
