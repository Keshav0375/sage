# E1-T5 embed client (for E1-T7, E1-T10): `backend/src/retrieval/embeddings.py`
- `VoyageClient(settings, http: httpx.AsyncClient, cache: EmbeddingCache, on_spend: Callable[[str, str, int], None] | None = None)` implements `Embedder` of interfaces.py. The caller owns `http`.
- `await client.embed(texts, "query"|"document")`: input order; `[]` makes no call; only documents are cached.
- Errors: `EmbedUnavailable` (provider, deadline, no key) -> FTS only. `EmbedDimMismatch` (not a subclass) = config error, do not swallow.
- Caches: `InMemoryEmbeddingCache()` (unbounded, tests/local) or `S3EmbeddingCache(settings)` (ValueError without PERSIST_BUCKET). Protocol: async `get(key)`, `put(key, vector)`; key `cache_key(text, model)`.
- Rerank (T7): `await voyage_post(http, settings, "rerank", body, timeout_s)` returns decoded JSON; retries 429/5xx/transport/decoding errors with backoff; `timeout_s` bounds all tries; raises `VoyageError` (map it yourself).
- Settings: VOYAGE_API_KEY (optional; placeholder/blank = None), VOYAGE_BASE_URL, VOYAGE_MAX_ATTEMPTS=3, VOYAGE_BACKOFF_MS=100, EMBED_MODEL=voyage-4, EMBED_DIM=1024, EMBED_BATCH_SIZE=64, EMBED_QUERY_TIMEOUT_MS=350, EMBED_DOCUMENT_TIMEOUT_S=30, PERSIST_BUCKET, S3_TIMEOUT_S=5, S3_MAX_ATTEMPTS=2. New optional keys also go in docker-compose `x-backend-env`.
- httpx is now a main dependency (0.28.1); no voyageai.
- ruff.toml has `per-file-ignores` N818 for interfaces.py: any branch copying it needs the same lines (copy them exactly).
- Stub: `VoyageClient(settings, httpx.AsyncClient(transport=httpx.MockTransport(handler)), InMemoryEmbeddingCache())`, VOYAGE_API_KEY set to any ASCII; reply `{"data":[{"index":i,"embedding":[...1024]}],"usage":{"total_tokens":n}}`. Or fake the `Embedder` protocol.
