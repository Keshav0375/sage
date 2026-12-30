# E2-T8 How EmbedClient must work over KongTransport

Paths: `W/` = `context/.runtime/sde/worktrees/E2-T8/`. `httpx/`, `httpcore/` = site-packages of
`~/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12` (httpx 0.28.1, httpcore 1.0.9, the
versions of `W/backend/poetry.lock`). `py/` = the venv's CPython 3.12.16 `lib/python3.12/`.
Nothing was run: every behaviour below is from reading source.

## Answer

1. **Injection.** `EmbedClient(settings, transport: KongPost, cache)`, with `from src.llm_gateway.types import
   KongPost`. The border test rejects `KongTransport` in `retrieval` (also under `TYPE_CHECKING`). The app
   has no transport, ledger, model HTTP client or `Retriever` today: `main.py` builds none, only tests do. So
   this ticket wires nothing in `main.py`; E2-T11 builds the objects.
2. **Time limit.** `post_json`'s `timeout_s` is per socket operation. The total is our `asyncio.timeout`:
   one around all query batches, attempts and back-off; one per document batch (cache I/O outside it). Catch
   `TimeoutError` outside the block and raise `EmbedUnavailable`.
3. **Retries.** Only `HTTPStatusError` 429 or >= 500, and `httpx.TransportError`. `EMBED_MAX_ATTEMPTS` calls
   in total, `EMBED_BACKOFF_MS` doubling with jitter. Everything else fails at once.
4. **Gzip.** Already works; no code is missing. httpx sends `Accept-Encoding: gzip, deflate` by default and
   decodes in `aread`. Kong overwrites the header with `gzip` anyway. Only a test is missing. A broken gzip
   body raises `httpx.DecodingError`, which is **not** a `TransportError`, and leaves **no ledger row**.
5. **Bad bodies.** All become `EmbedUnavailable`; only a finite number list of the wrong length is
   `EmbedDimMismatch`. This changes today's code, which raises `EmbedDimMismatch` for bools, NaN, strings and
   base64 too, and the retriever does not catch that one.
6. **Ledger.** The client writes nothing. The transport writes one row per 2xx whose body arrived whole; none
   for non-2xx, the local 413, transport errors, broken gzip, or a cancel before the full body.
7. **Batch size.** 64 chunks of <= 512 tokens fit the 1 MiB cap. A batch over it gets a local 413: not sent,
   not retried, not split, `EmbedUnavailable`, no row.
8. **Trap.** Adding `openai_embeddings.json` breaks all 7 cases of
   `W/backend/tests/llm_gateway/test_cassettes.py:82` unless that line changes.

## Evidence

### Protocol and import border
`W/backend/src/llm_gateway/types.py:146-151`:
```python
class KongPost(Protocol):
    """One non-streamed call to a Kong route (embeddings, rerank); implemented by the transport."""

    async def post_json(
        self, role: Role, body: dict[str, Any], timeout_s: float
    ) -> dict[str, Any]: ...
```
- `Role` includes `"embeddings"` (`types.py:11`). `KongTransport.post_json` adds only optional keyword ids
  (`transport.py:146-156`), so it satisfies the Protocol.
- `W/backend/tests/unit/test_import_rules.py:46-47`: `public = (f"src.{other}.interfaces",
  f"src.{other}.types")`; any other `src.llm_gateway.*` import from `src/retrieval/` fails. Line 74/91 pins
  `from src.llm_gateway.transport import KongTransport` in retrieval as bad. Line 44 also bans
  `src.chat_pipeline`; line 39 bans `src.api`. `src.config`, `src.db`, `src.auth` and third-party are free.
- `W/backend/tests/test_import_boundary.py:17`: the string `kong_llm_base_url` may appear only in `config.py`
  and `transport.py`. Do not write it in `embeddings.py`, not even in a comment.
- `W/backend/src/main.py:44-83` (lifespan) builds db, auth, redactor, valkey, tracer. Grep over `W/backend`
  finds `KongTransport(` and `Retriever(` only in tests. E2-T6 follow-up: "use the `post_json` Protocol in
  `llm_gateway/types.py`, never `KongTransport` in `retrieval`. It never retries."; "wrap `post_json` in
  `asyncio.timeout`; its `timeout_s` is per socket operation, not a total (measured: 4.5 s with 0.7)."

### Gzip
- `httpx/_client.py:120-122` `ACCEPT_ENCODING` = every supported decoder but identity; `:305-316` puts it in
  the client's default headers. No brotli or zstandard package in the venv, so it is `gzip, deflate`.
- `transport.py:249-255`: `build_request(... headers={"apikey": ...})` merges those defaults;
  `build_http_client` (`:31-33`) sets only `trust_env=False`.
- `W/kong/kong.yml.tmpl:52`: embeddings removes the caller's `Accept-Encoding` and adds `gzip`.
- Decode: `transport.py:259` `send(stream=False)` -> `httpx/_client.py:1637` `response.aread()` ->
  `_models.py:979` `aiter_bytes` -> `:994-1005` decoder picked by `Content-Encoding` (`:699-722`).
  `response.json()` (`transport.py:163`, `_models.py:831-832`) reads decoded bytes, so `usage` is read too.
- Broken gzip: `httpx/_decoders.py:95-99` `raise DecodingError(str(exc))`. `_exceptions.py:243`
  `class DecodingError(RequestError)`; `:123` `class TransportError(RequestError)`. Siblings. It is raised
  inside `send`, before `raise_for_status` (`transport.py:160`) and before the ledger `try` (`:162`), so the
  status is never seen (a broken 503 too) and no row is written.

### Timeout and cancel, by phase of `post_json`
| Phase when the deadline fires | Connection | Ledger | Vector |
|---|---|---|---|
| before the reply headers | closed: `httpcore/_async/http11.py:132-136` shielded `_response_closed`, `:238-250` closes unless h11 is DONE | no row (never passes `transport.py:159`); OpenAI may still bill | none |
| during the body | closed: `httpx/_client.py:1641-1643` `aclose`, `http11.py:336-342` | no row, although a 2xx | none |
| during the <= 0.1 s ledger wait (`transport.py:169`) | unaffected: body fully read and response closed (`_models.py:1063`), back in the pool | row is written: the write is its own task (`:180`), and `asyncio.wait` does not cancel it (`py/asyncio/tasks.py:549-563`) | **lost** |

- Third row: `CancelledError` leaves the `finally` and replaces the return value;
  `py/asyncio/timeouts.py:112-115` turns it into `TimeoutError`. `test_cancel_during_append_keeps_one_row
  [post_json]` (`test_transport_ledger.py:327-357`) already pins the cancel and the one row.
- So of the 350 ms, a slow ledger can take up to 100 (`LEDGER_WAIT_S`, `transport.py:25`). A reply after
  ~250 ms can then end as full-text search. The spend is still recorded.

### Every exception of `post_json`, and its mapping
| Raised | Where from | Row | Client does |
|---|---|---|---|
| `HTTPStatusError` 413, local | `transport.py:257-258` | none | fail at once |
| `HTTPStatusError` 429, >= 500 | `:160` | none | retry, then `EmbedUnavailable` |
| `HTTPStatusError` other (1xx, 3xx, 400, 401, 404) | `:160` (`_models.py:820-829`) | none | fail at once |
| `TransportError` (connect, read, write, pool timeouts, protocol) | `:259` | none | retry, then `EmbedUnavailable` |
| `DecodingError` | `:259` | none | fail at once (`httpx.HTTPError`) |
| `httpx.InvalidURL` (**not** an `HTTPError`, `_exceptions.py:271`) | `:249`; e.g. `http://kong:abc/llm` boots (follow-ups/E2-T6-kong-url-strictness.md) | none | fail at once |
| `ValueError` (bad JSON or UTF-8; also a lone surrogate in the input while the request is built) | `:163`, or `:249` | estimated row (`:167-169`); none for the surrogate | fail at once |
| `RecursionError` (deep JSON; not a `ValueError`) | `:163` | estimated row | fail at once |
| `TimeoutError` (ours) | the `asyncio.timeout` exit | by phase, above | `EmbedUnavailable` |
| no exception, result not a dict | `:163-166` | estimated row | `TypeError` on `["data"]` -> `EmbedUnavailable` |
| `CancelledError` (caller's) | anywhere | by phase | never catch |

`RuntimeError` from a closed client (`_client.py:1615-1616`) is a wiring bug; leave it.

### Bad shapes (2xx, valid JSON; row already written with the reply's `usage`)
| Shape | Caught as |
|---|---|
| no `data`; item without `index` or `embedding` | `KeyError` |
| `data` null, number, string, object; item not an object; mixed index types | `TypeError` |
| empty `data`, too few, too many, repeated, shifted index | index list check |
| bool or float index | passes `== range(n)` today (`True == 1`); add `type(i) is int` as rerank does (`embeddings.py:223`) |
| NaN, Infinity, bool, string, huge int inside the vector | `_finite` (`embeddings.py:91-93`) -> `EmbedUnavailable` |
| `embedding` a base64 string, null, object | not a list -> `EmbedUnavailable` |
| list of finite numbers, wrong length | `EmbedDimMismatch` |

- Ticket line 26: "a bad body ... raises `EmbedUnavailable` ... A wrong vector length raises
  `EmbedDimMismatch`". Today `embeddings.py:272-281` (`_usable`) raises the latter for every unusable vector.
- `12-ai-system.md` 12.2 stage 6: "a wrong embed length (`EmbedDimMismatch`) is not caught by the retriever
  and does not degrade to FTS"; stage 5: "3 calls in total ... all inside the 350 ms limit".

### Batch size
- Cap: `transport.py:23` `KONG_MAX_BODY_BYTES = 1_048_576`, checked on the encoded body. httpx encodes compact
  UTF-8 (`httpx/_content.py:177-179`, `ensure_ascii=False`).
- `05-data-model-and-storage.md:36` and `:89`: "chunk <= 512 tokens". 64 x 512 = 32,768 tokens. Passing 1 MiB
  needs 16 KiB per chunk, 32 bytes per token. Real text is far below (ESTIMATE ~128 KiB a batch).
- OpenAI (https://developers.openai.com/api/reference/resources/embeddings/methods/create, read 2026-12-30):
  8,192 tokens per input, 2,048 inputs, "300,000 tokens per request"; `encoding_format` default `float`.
- `config.py:172` allows `EMBED_BATCH_SIZE` up to 1000; an operator who raises it can meet the 413.
- D13 ("cap ... must let one full T8 document batch through") holds.

### Ledger rows
`transport.py:158` takes ids from contextvars (the Protocol passes none); ingest and tests get NULL tenant and
turn. `:101` `tokens_out` 0 for embeddings; `tokens_in` = `usage.prompt_tokens`, else bytes/3 with
`estimated=True`. `prices.py:28` prices `text-embedding-3-small`. A 429 writes nothing, so retries add no rows.
`on_spend` stays with rerank only.

### Cassette and test patterns
- No embeddings cassette exists: `W/backend/tests/fixtures/cassettes/` has `demo_quotes`, `voyage_rerank` and
  7 `openai_answer_*`/`openai_degrade_cited`. E2-T7 added none.
- `test_cassettes.py:82`: `assert {path.stem for path in CASSETTE_DIR.glob("openai_*.json")} == set(CASES)`.
- Format: `{"version":1,"interactions":[{"request":{"method","url"},"response":{"status","headers","body",
  "body_encoding"}}]}` (`docs/testing.md:31-32`); an extra `"note"` key is allowed (`voyage_rerank.json:2`).
  Replay drops `content-encoding` (`http_replay.py:48`), so a cassette cannot test gzip.

## For the plan

### `backend/src/retrieval/embeddings.py`
Keep `cache_key` (add `dim`: `f"{sha}:{model}:{dim}"`), the three caches, `_finite`, `_batches`, `_read`,
`_write`, `_usable` (cache entries only).

```python
async def embed(self, texts):
    timeout_s = self._settings.embed_query_timeout_ms / 1000
    try:
        async with asyncio.timeout(timeout_s):
            return [v for b in self._batches(texts) for v in await self._request(b, timeout_s)]
    except TimeoutError:
        raise EmbedUnavailable("embeddings failed: deadline exceeded") from None

# embed_documents: today's _documents, each _request inside its own
# asyncio.timeout(embed_document_timeout_s) with the same except; writes stay outside it.

async def _request(self, texts, timeout_s):
    body = {"model": ..., "input": texts, "dimensions": ...}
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

def _vectors(self, reply, count):
    try:
        data = sorted(reply["data"], key=lambda item: item["index"])
        indexes = [item["index"] for item in data]
        vectors = [item["embedding"] for item in data]
    except (KeyError, TypeError):
        raise EmbedUnavailable("embeddings failed: unexpected response") from None
    if indexes != list(range(count)) or not all(type(i) is int for i in indexes):
        raise EmbedUnavailable("embeddings failed: unexpected response")
    if not all(isinstance(v, list) and all(_finite(x) for x in v) for v in vectors):
        raise EmbedUnavailable("embeddings failed: unexpected response")
    if any(len(v) != self._settings.embed_dim for v in vectors):
        raise EmbedDimMismatch(...)
    return vectors
```
- Error text: status or class name only. `str(exc)` of httpx errors holds the URL, and the exception holds the
  request with the `apikey`.
- At `embed`: `# shortcut: a reply that lands during post_json's ledger wait (<= 0.1 s) is lost to the
  deadline; revisit if retrieval_degraded shows it.`
- `transport.py`: no change. `main.py`: no change.

### `backend/tests/unit/test_embed.py`
Reuse `FakeLedger`, `build_settings`, `drain` (`tests.llm_gateway.support`), `replay`
(`tests.helpers.http_replay`), `build_http_client`. Helper: `EmbedClient(settings, KongTransport(settings,
httpx.AsyncClient(transport=httpx.MockTransport(handler)), ledger), cache)`: the real transport, so body,
headers, statuses and rows are the real ones. Port the `Stub` and `delays` fixtures of `test_voyage_embed.py`.

| Criterion | Test | Proves |
|---|---|---|
| 1 | `test_request_body` | both methods: body equals exactly the 3 keys; path `/llm/embeddings`; `"gzip" in` accept-encoding |
| 1 | `test_replay` | `replay("openai_embeddings")` + `build_http_client()`, `embed_documents` of 2 texts; `data` stored in reverse order, vectors distinct; `len(handle.served) == 1`; one ledger row |
| D11, D13 | `test_gzip_reply` | handler returns `content=<async gen of gzip.compress(...)>`, header `content-encoding: gzip`: vectors and a non-estimated row |
| 2 | `test_cache_key_and_hit` | two runs, one request; key is `sha256:text-embedding-3-small:1024` |
| 2 | `test_query_not_cached` | two calls, two requests, cache empty |
| 3 | `test_failures_are_unavailable` | parametrised (with call count): 429 x3, 500 x3, `ConnectError`, `ReadTimeout` (3 calls); 400, 307, broken gzip (async body `b"not gzip"`), non-JSON, `[]`, `{}`, bad index, base64, bool, NaN, deep JSON (1); over-cap input, `KONG_LLM_BASE_URL=http://kong:abc/llm` (0); hang (1) |
| 3 | `test_retries_then_succeeds` | 429, 429, 200 = 3 calls, jitter bounds, one row |
| 3 | `test_deadline_covers_attempts_and_backoff` | see below |
| 3 | `test_dim_mismatch_raises` | 1023 numbers: `EmbedDimMismatch`, nothing cached |
| 3 | `tests/integration/test_retrieval_sql.py::test_degrades_to_fts_only` (`:216-228`) | exists; only `FakeEmbedder.embed(texts)` changes |
| 6 | `tests/integration/test_embedding_cache_s3.py::test_second_run_zero_calls`, `::test_corrupt_object_is_reembedded` | `KongTransport` over `MockTransport` + `FakeLedger`; key `embeddings/{sha}:text-embedding-3-small:1024`; drop `VOYAGE_API_KEY`; still 3 tests |

Also port: corrupt cache entry, cached per batch, cache failure, empty input, key not leaked
(`unit-kong-llm-key`), query deadline spans batches.

**Timeouts without a slow test** (patterns at `test_voyage_embed.py:170-208`):
- Hang: `EMBED_QUERY_TIMEOUT_MS=20`, handler `await asyncio.Event().wait()`, outer `asyncio.timeout(5)` guard;
  assert one call and no ledger row. Same with `EMBED_DOCUMENT_TIMEOUT_S=0.02`.
- Back-off inside the limit: handler returns 429, `EMBED_BACKOFF_MS=60000`, timeout 20 ms, real sleep: ends at
  once with "deadline", 1 call.
- Spans attempts and batches: patch `loop.time` to add 0.6 s per request, limit 1000 ms.
- Trap: the `delays` fixture patches `asyncio.sleep` globally, and `FakeLedger.append` calls `sleep(0)`, so
  zeros appear in the list; assert only on the first entries, and do not use it in the back-off test.

### Also change
- `backend/tests/llm_gateway/test_cassettes.py:82`: `== set(CASES) | {"openai_embeddings"}`.
- `backend/tests/fixtures/cassettes/openai_embeddings.json`: hand-made, with a `"note"` saying so; no text
  matching `authorization|api-key`. Generate the 1024-number vectors with a script.
- `docs/testing.md:49-57`: list the cassette.
- For the SQL part (shared guard): a new `test_or_words_without_vector` moves
  `test_service_gate.py:44` `test_retrieval_sql.py` from 16 to 17.

## Decisions

1. Bool, NaN, string, base64 or non-list vectors are `EmbedUnavailable`; `EmbedDimMismatch` is for length only
   (ticket line 26, 12.2 stage 6).
2. `DecodingError` is not retried: the ticket and 12.2 retry 429, 5xx and transport errors only, and a broken
   2xx is paid for with no row, so three tries could mean three unrecorded charges. Today's test
   `test_undecodable_body_retried_then_unavailable` is not ported as a retry.
3. No explicit `Accept-Encoding` in code: the httpx default already sends gzip, and Kong sets it upstream.
   D11/D13 are met and pinned by the test. If a reviewer wants the literal header, it is one line in
   `transport._send` for role `embeddings`.
4. The vector lost in the ledger wait is accepted (safe fallback, spend recorded). No change to the transport.
5. The query path keeps batching under one deadline, as today.
6. `httpx.InvalidURL` is caught by the client; the `config.py` URL fix stays with its follow-up.

## Unverified

- No code was run (no shell in this part).
- A gzip stream cut short may decode to partial bytes without `DecodingError`; then it ends as `ValueError`.
  Both map to `EmbedUnavailable`.
- Real OpenAI reply shape and the compressed reply through Kong: stub only (E9-T1). The cassette is hand-made.
- How long a normal ledger write adds to the 350 ms budget is not measured.
- Text with a lone surrogate on the document path fails at `cache_key` (`embeddings.py:88`) with
  `UnicodeEncodeError`, before any call. The retriever never uses that path; left for E4 ingest.
