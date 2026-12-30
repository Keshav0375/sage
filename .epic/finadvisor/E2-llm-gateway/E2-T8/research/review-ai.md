verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

Reviewed `f7d5395..eab32b2` (same stat as `origin/master...HEAD`). No blocker or fix finding. Both promises held under every listed case. Paths are relative to `backend/`.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | src/retrieval/retriever.py:120-121 | The `EmbedUnavailable` log drops the cause | Kong 400 `cannot use own model` (api and kong `EMBED_MODEL` differ), a 401 (wrong key) and an outage all log only `reason=embed_unavailable`; every query is full text and nothing says why | `except EmbedUnavailable as exc:` and log `error=str(exc)` (status or class name only, so no secret) |
| note | src/retrieval/retriever.py:115 | Older than this diff: only NUL is stripped | Query `"custody \ud800"`: the embed gives `EmbedUnavailable` (`UnicodeEncodeError`), then the FTS bind raises. Seen with plain asyncpg (`DataError ... surrogates`), not through `retrieve()` | Owner E2-T11 (input check), or `query.encode("utf-8", "replace").decode()` here |
| note | src/config.py:169 | Older than this diff: `EMBED_DIM` accepts values other than 1024 (the column is `halfvec(1024)`) | `EMBED_DIM=512`: the client accepts 512 numbers, then dense SQL should raise `different halfvec dimensions` (seen on pgvector with 2 and 3 numbers), not degrade | `Field(ge=1024, le=1024)` or a boot check |
| note | src/retrieval/embeddings.py:281 | `_request` lists exception types and does not catch everything | A transport that raises a bare `OSError` or `RuntimeError` escapes `embed()`. I injected these in `MockTransport`; on real sockets (drip, silent, cut body, garbage) httpx mapped everything, so I found no reachable input | none needed |

## Promise 1: vectors of two models are never compared

| Case | What the code does | Lines | Evidence | State |
|---|---|---|---|---|
| `EMBED_MODEL` changed, pointer not | Pointer read also returns `model_id`; on a mismatch the vector is dropped, OR-word FTS runs, `degraded=True` | retriever.py:122-127, 145 | `test_other_model_is_full_text_only` passed on real Postgres | closed |
| Active generation pointed at another model (e.g. back to gen 1) | Same check. `rollback` and `activate` also refuse the retired gen 1 | retriever.py:124; generations.py:167,181; migration 0008:39 | same test (mismatch); `test_generations.py` not run by me | closed |
| Two generations, same model | `gen` is inlined into both legs, so only the active generation is read | retriever.py:122, `statement(gen)` | `test_active_generation_only_and_hnsw_used` passed | closed |
| Pointer flips between the pointer read and the search | The search uses the `gen` whose model was checked | retriever.py:122-145 | read | closed |
| api and kong have different `EMBED_MODEL` | Kong does not rewrite the model; it answers 400, so the client degrades. No wrong vector can enter the cache | kong.yml.tmpl:53-58 | Ran the built Kong image with a local stub: `{"model":"text-embedding-3-large"}` gave 400 `cannot use own model - must be: text-embedding-3-small`; upstream was not called | closed (stub upstream) |
| Cache entry of the old model (`sha:voyage-4`, `sha:voyage-4:1024`) | Never read: the key is `sha256:model:dim` | embeddings.py:80-81, 242 | probe: both entries preloaded, one live call, new value returned | closed |
| Model changed with a warm cache | New key, new call | embeddings.py:242, 263 | probe: second call with `text-embedding-3-large` | closed |
| Dim changed with a warm cache | New key, new call | embeddings.py:242 | probe: 512 numbers, fresh call | closed |
| Wrong-length entry under the right key | Treated as a miss and embedded again | embeddings.py:314 | probe: 512-long entry gave a call and 1024 numbers | closed |
| Document path into a generation of another model | `embed_documents` uses `settings.embed_model`; nothing compares it with the target generation, and `activate` does not check how chunks were embedded | embeddings.py:241-263 | read; no product code writes chunks yet | open, owner E4 ingest (research.md "For later tickets") |
| Old api image on a 0008 database | The old code has no check | migration 0008 docstring | read | open, documented: `alembic downgrade 0007` first (decision.md E2-T8) |

## Promise 2: a failed or late query embedding gives full text

My probe ran the real `EmbedClient` over `KongTransport` with `httpx.MockTransport` and `FakeLedger`, at the default 350 ms / 3 attempts / 100 ms backoff. Below, U is `EmbedUnavailable`. Rows are ledger rows.

| Stub | Calls | ms | Result | Rows |
|---|---|---|---|---|
| 429 x3 (also with `retry-after: 60`) | 3 | 242 (293) | U, HTTP 429 | 0 |
| 500 | 2 | 350 | U, deadline | 0 |
| 400 / 302 / 101 | 1 | 0 | U | 0 |
| hang; slow body after headers | 1 | 350, 351 | U, deadline | 0 |
| ReadTimeout; RemoteProtocolError; ProxyError | 3 | 272, 167, 307 | U | 0 |
| broken gzip; bad deflate | 1 | 0 | U, DecodingError | 0 |
| truncated gzip; empty body; 204; non-UTF-8 | 1 | 0 | U, JSONDecodeError | 1 |
| `{}`, `null`, number, string | 1 | 0 | U | 1 |
| data null, object, `{}`, `[]`, string, int, `[null]` | 1 | 0 | U | 1 |
| index missing, duplicate, negative, bool, string, float, null, list, mixed | 1 | 0 | U | 1 |
| base64; embedding null, missing, object; element null, string, list | 1 | 0 | U | 1 |
| NaN, Infinity, `1e400`, +/-65505, `10**400`, 5000-digit int | 1 | 0 | U | 1 |
| 100k-deep JSON | 1 | 1 | U, RecursionError | 1 |
| 65504; `1e-50`; huge `usage`; bogus charset | 1 | 0 | vector returned | 1 |
| length 1023; length 0 | 1 | 0 | `EmbedDimMismatch` (by design) | 1 |
| ledger write raises; ledger write hangs | 1 | 1, 102 | vector returned | 0 at return |
| ledger raises on a bad body | 1 | 0 | U | 0 |
| lone surrogate in the query | 0 | 0 | U | 0 |
| real TCP: drip body, silent server, cut body | n/a | 351-352 | U, deadline | 0 |
| real TCP: garbage status line | n/a | 311 | U, RemoteProtocolError | 0 |
| 20 deadline cancels on a pool of 2, then a good call | n/a | 2 | vector returned (no pool leak) | 1 |
| injected bare `OSError`, `RuntimeError` | 1 | 0 | same type escapes (note above) | 0 |

`65504` and `1e-50`, the values that pass the client, are accepted by `halfvec` on pgvector 0.8.5 (`1e-50` and `1e-320` become 0).

Retriever on real Postgres, `worktree.py run E2-T8 --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_retrieval_sql.py -v'`:

```
collected 18 items
tests/integration/test_retrieval_sql.py ..................               [100%]
============================= 18 passed in 19.21s ==============================
```

(The repo config prints dots, not test names.) The 18 include `test_degrades_to_fts_only`, `test_or_words_without_vector` and `test_other_model_is_full_text_only`.

## Checked and fine
- One way out: the grep for `api.openai.com|anthropic|OPENAI_API_KEY` in `src` has no hit. Embeddings go only through `post_json("embeddings")`. The Voyage URL in `config.py` is the old rerank path, E2-T9.
- Model ids: `gpt-*` and `text-embedding-*` appear only in `config.py` and `llm_gateway/prices.py`.
- Request body is exactly `model`, `input`, `dimensions`. Mutation on a temp copy: adding `input_type` fails `test_request_body` (1 failed, 41 passed; unmutated 42 passed).
- Cache key: dropping `dim` in a temp copy fails `test_cache_key_and_hit`. The query path never reads or writes the cache.
- Config defaults equal arch 12.10: `text-embedding-3-small`, 1024, 3, 100, 64, 350, 30.
- Money: a 2xx gives one row (estimated when `usage` is unusable); a non-2xx or transport error gives none; a bad ledger does not fail the call. A deadline during the body gives a 2xx with no row (accepted in research.md, owner E2-T13).
- OR-word SQL: the cast of the OR query worked up to 14,000 distinct words (138 ms, no stack error).
- Verifier, refusal, injection, prompt version, gate thresholds, eval: the diff changes none of these.

## Not checked
- Real OpenAI (reply shape, gzip, latency against 350 ms, retrieval quality): no live call. UNVERIFIED.
- Budget reservation before the embed (arch 12.2 stage 5): no caller exists yet; owner E2-T11 / E2-T13.
- OR-word leg time against `RETRIEVAL_TIMEOUT_MS` on a full corpus: no corpus. If it times out, `retrieve` raises (arch stage 6: 503). There is a `shortcut:` comment. UNVERIFIED.
- Migration, compose, `test_generations.py`, `test_v3_schema.py`, the S3 cache integration test, lint and mypy: outside this lens, not run.
