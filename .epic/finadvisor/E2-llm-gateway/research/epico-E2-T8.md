# E2-T8 and E2-T9 facts on origin/master
Base: `git show origin/master:<path>` and `git grep ... origin/master`. No worktree exists for E2-T8 (`context/.runtime/sde/worktrees/E2-T8` absent). `backend/src/llm_gateway/` does not exist on origin/master (E2-T6/T7 not merged).

## (1) backend/src/retrieval/
Files (`git ls-tree origin/master backend/src/retrieval/`): `__init__.py`, `embeddings.py`, `gate.py`, `gate_thresholds.json`, `generations.py`, `interfaces.py`, `rerank.py`, `retriever.py`, `schema/passage.v1.json`.

- embeddings.py:24 `PROVIDER = "voyage"`
- embeddings.py:28 `SpendCallback = Callable[[str, str, int], None]`
- embeddings.py:33 `class EmbedDimMismatch(Exception)`
- embeddings.py:37 `class RerankUnavailable(Exception)` (defined here, not in rerank.py; rerank.py:12 imports it)
- embeddings.py:41 `class VoyageError(Exception)`
- embeddings.py:45 `async def voyage_post(`
- embeddings.py:87 `def cache_key(text: str, model: str) -> str:` (no dim argument today)
- embeddings.py:96 `class EmbeddingCache(Protocol):`
- embeddings.py:102 `class InMemoryEmbeddingCache:`
- embeddings.py:115 `class S3EmbeddingCache:` with 121 `def __init__(self, settings: Settings) -> None:`
- embeddings.py:154 `class VoyageClient:`; 157 `__init__(...)`, 162 `on_spend: SpendCallback | None = None`
- embeddings.py:169 `async def embed(self, texts: list[str], input_type: InputType) -> list[list[float]]:`
- embeddings.py:191 `async def rerank(self, query: str, docs: list[str]) -> list[tuple[int, float]]:`
- interfaces.py:8 `InputType = Literal["query", "document"]`
- interfaces.py:11 `class EmbedUnavailable(Exception):`
- interfaces.py:15-16 `class Embedder(Protocol):` / `async def embed(self, texts: list[str], input_type: InputType) -> list[list[float]]: ...`
- interfaces.py:19 `class Passage(BaseModel):`; 34 `class RetrievalResult(BaseModel):`
- retriever.py:48 `_FTS = """fts AS (` with `FROM chunks, websearch_to_tsquery('simple', :query) q` (line 50 of the same string)
- retriever.py:77 `def statement(gen: int, *, dense: bool) -> str:`
- retriever.py:92 `class Retriever:`; 95 `def __init__(self, session, embedder: Embedder, settings: Settings)`; 100 `async def retrieve(self, principal: Principal, query: str, as_of: date) -> RetrievalResult:`
- rerank.py:18 `class RerankResult(BaseModel):`
- rerank.py:25-26 `async def rerank_passages(query: str, passages: list[Passage], client: VoyageClient, settings: Settings) -> RerankResult:`
- gate.py:70 `def decide(passages: Sequence[Passage], score_min: float, gap_min: float) -> GateDecision:`
- gate.py:89 `def gate(passages: Sequence[Passage], config: GateConfig | None = None) -> GateDecision:`

Names from the tickets that are missing on origin/master: `SpendCallback` exists, but `EmbedClient`, `LunaRerankClient`, `RerankUnavailable` in rerank.py, `cache_key(text, model, dim)` (today 2 args) are not there (EmbedClient and LunaRerankClient are new per the tickets). `VoyageClient` must shrink in T8 and be deleted in T9.

## (2) config.py (backend/src/config.py)
- EMBED_MODEL default `voyage-4` (config.py:148 `embed_model: str = _env("EMBED_MODEL", default="voyage-4")`)
- EMBED_DIM default 1024 (:149)
- EMBED_BATCH_SIZE default 64, ge=1 le=1000 (:150)
- EMBED_QUERY_TIMEOUT_MS default 350 (:153)
- EMBED_DOCUMENT_TIMEOUT_S default 30.0 (:154)
- EMBED_MAX_ATTEMPTS: MISSING (new in T8)
- EMBED_BACKOFF_MS: MISSING (new in T8)
- RERANK_MODEL default `rerank-3-lite` (:113)
- RERANK_TIMEOUT_MS default 700, le=60000 (:115)
- RERANK_TOP_N default 6, ge=6 le=100 (:117)
- RERANK_CANDIDATES: MISSING (new in T9)
- GATE_SCORE_MIN default None (:118); GATE_GAP_MIN default None (:119)
- RETRIEVAL_TIMEOUT_MS default 400 (:89); RETRIEVAL_LEG_LIMIT default 30 (:90); RETRIEVAL_CANDIDATE_LIMIT default 30 (:91)
- VOYAGE_API_KEY default None (:143); VOYAGE_BASE_URL default `https://api.voyageai.com/v1` (:144); VOYAGE_MAX_ATTEMPTS default 3 (:146); VOYAGE_BACKOFF_MS default 100 (:147)
- AUX_MODEL: does not exist. grep `AUX_MODEL` over backend/src and test_settings.py has no hit. Only `llm_model_aux: str = _env("LLM_MODEL_AUX", default="claude-haiku-5-5")` (config.py:104).
- `_check_cross_field_rules`: exists, config.py:256 `def _check_cross_field_rules(self) -> Settings:` (checks LLM_MODEL_JUDGE vs LLM_MODEL_ANSWER and Langfuse keys). It has no RERANK_MODEL vs AUX_MODEL check.
- `_header_safe`: exists, config.py:227 `def _header_safe(cls, value: SecretStr | None) -> SecretStr | None:`, applied only to `voyage_api_key` (config.py:225 `@field_validator("voyage_api_key", mode="after")`).

## (3) generations.py and the status CHECK
- generations.py:73 `def owner_sql(gen: int, model_id: str, dim: int, *, lock_timeout_ms: int = 2000) -> tuple[str, str]:`
- Status CHECK, 0002_v3_schema.py:36 `status    text NOT NULL CHECK (status IN ('building', 'validating', 'active', 'retired'))`. So `retired` is allowed.
- tenants.active_embed_gen default: 0002_v3_schema.py:47 `active_embed_gen  smallint NOT NULL DEFAULT 1 REFERENCES embedding_generations (gen),` (default 1).

## (4) Seed row and HNSW index (0002_v3_schema.py)
- Seed row, 0002_v3_schema.py:38-39: `INSERT INTO embedding_generations (gen, model_id, dim, status) VALUES (1, 'voyage-4', 1024, 'active')`
- HNSW index, 0002_v3_schema.py:140-141: `CREATE INDEX chunks_embedding_gen1_hnsw ON chunks USING hnsw (embedding halfvec_cosine_ops) WITH (m = 16, ef_construction = 64) WHERE kind = 'child' AND embed_gen = 1`
- The gen 2 name `chunks_embedding_gen2_hnsw` is referenced by test_generations.py:221 and :226, so the name pattern comes from generations.py `_index_name(gen)` (generations.py:69).

## (5) Tests and scripts
- tests/unit/test_voyage_embed.py: EXISTS (to delete in T8)
- tests/unit/test_rerank.py: EXISTS
- tests/unit/test_gate.py: EXISTS (rerank_model literals at :22 and :103)
- tests/unit/test_generations_sql.py: EXISTS
- tests/unit/test_embed.py: MISSING (new in T8)
- tests/integration/test_retrieval_sql.py: EXISTS; `test_degrades_to_fts_only` at :216. `test_or_words_without_vector`: not found (grep `def test_(degrades_to_fts_only|or_words_without_vector)`).
- tests/integration/test_v3_schema.py: EXISTS (seed assertion `"1|voyage-4|1024|active"` at :558)
- tests/integration/test_generations.py: EXISTS; `test_downgrade_of_0005` at :399.
- tests/integration/test_embedding_cache_s3.py: EXISTS, 3 tests: :51 `test_second_run_zero_calls`, :67 `test_corrupt_object_is_reembedded`, :77 `test_cache_needs_a_bucket`.
- tests/spikes/test_s_v1_script.py: EXISTS
- scripts/spikes/s_v1_voyage.py: EXISTS (backend/scripts/spikes/s_v1_voyage.py, `URL = "https://api.voyageai.com/v1/embeddings"` at :19)
- test_rerank_stub_kong.py, openai_embeddings.json, openai_rerank.json: MISSING (new per tickets)

## (6) Alembic head pins
- backend/tests/test_migrations.py:36 `HEAD = "0005"`
- tests/compose/check_compose.sh:114 `[ "$version" = "0005" ] || fail ...` (and :117 echo `alembic 0005`)
- backend/tests/docker/check_image.sh:139 `[ "$version" = "0005" ] || fail ...` (and :140 echo `at revision 0005`)
- No other pin found in backend/tests, tests/, docs/ or .github (grep for `"0005"` and `0005`; only the migration files and the rls.py:3 comment mention it).
- Head revision today: 0005 (files 0001 to 0005 in backend/migrations/versions/).

## (7) git grep -niE 'voyage|rerank-3' origin/master (196 lines)
- .env.example:63 `RERANK_MODEL=rerank-3-lite`; :91-97 `VOYAGE_*` and `EMBED_MODEL=voyage-4`
- backend/pyproject.toml:24 `# Voyage is called over its REST API: the voyageai package needs pillow`
- backend/scripts/gate_demo_set.json:4 `"rerank_model": "rerank-3-lite",`
- backend/scripts/spikes/s_v1_voyage.py: many (:1, :3, :19-21, :50-108)
- backend/src/config.py:113, :141-148, :217, :225, :234
- backend/src/retrieval/embeddings.py: many (:1, :24, :34, :41-45, :57-84, :154-273, :295)
- backend/src/retrieval/gate_thresholds.json:4 `"rerank_model": "rerank-3-lite",`
- backend/src/retrieval/rerank.py:12, :26
- backend/migrations/versions/0002_v3_schema.py:39 `VALUES (1, 'voyage-4', 1024, 'active')`
- backend/tests/fixtures/cassettes/voyage_rerank.json:2, :6, :10
- backend/tests/integration/test_embedding_cache_s3.py, test_generations.py, test_retrieval_sql.py:41, test_v3_schema.py:558
- backend/tests/spikes/test_s_v1_script.py:14, :16, :38, :49, :76
- backend/tests/test_settings.py:252-291
- backend/tests/unit/test_gate.py:22, :103
- backend/tests/unit/test_generations_sql.py:15-42
- backend/tests/unit/test_rerank.py: many (:1, :19-295)
- backend/tests/unit/test_voyage_embed.py: many (:1-315)
- docker-compose.yml:31-34 `VOYAGE_API_KEY`, `VOYAGE_BASE_URL`, `VOYAGE_MAX_ATTEMPTS`, `VOYAGE_BACKOFF_MS`
- docs/spikes/S-V1.md: many (spike doc, kept by T8)
- README.md, CLAUDE.md, other docs/: no hit in the grep output.
Note: the grep list was read in two parts (head 150 and tail 46 of 196 lines); lines in the middle of the list are summarised by file, not each one listed.

## (8) Gate files
- backend/scripts/fit_gate.py: EXISTS
- backend/scripts/check_gate_committed.py: EXISTS
- backend/scripts/gate_demo_set.json: EXISTS, `"rerank_model": "rerank-3-lite"` at :4, `"demo": true` at :2
- backend/src/retrieval/gate_thresholds.json: EXISTS, `"rerank_model": "rerank-3-lite"` at :4, `"demo_set": true` at :6, GATE_SCORE_MIN 0.68 at :2

## (9) RetrievalResult and Passage (interfaces.py)
- Passage (:19-31): `chunk_id: UUID` (:24), `doc_version: UUID` (:25), `section_path: str` (:26), `text: str` (:27), `rrf: float` (:28), `rerank_score: float | None = None` (:29), `parent_id: UUID | None` (:30), `retrieval_degraded: bool = False` (:31). Model is frozen, extra="forbid".
- RetrievalResult (:34-38): `passages: list[Passage]` (:37), `degraded: bool` (:38).

## Not found
- `EmbedClient`, `LunaRerankClient`, `cache_key(text, model, dim)`, `EMBED_MAX_ATTEMPTS`, `EMBED_BACKOFF_MS`, `RERANK_CANDIDATES`, `AUX_MODEL` (only LLM_MODEL_AUX exists), RERANK_MODEL vs AUX_MODEL check, `chunks_embedding_gen2_hnsw` (name only referenced in tests), `test_or_words_without_vector`, `backend/tests/unit/test_embed.py`, `backend/tests/fixtures/cassettes/openai_embeddings.json`, `backend/tests/fixtures/cassettes/openai_rerank.json`, `backend/tests/integration/test_rerank_stub_kong.py`, `backend/src/llm_gateway/` (directory absent; KongTransport from E2-T6 and E2-T7 not on origin/master), `backend/src/llm_gateway/transport.py`.
- Searched: `git ls-tree -r --name-only origin/master backend/src/llm_gateway` (empty), `git grep` on origin/master for each name, `git cat-file -e origin/master:<path>`.
- Ticket names that the tickets mark as new are not counted here, but the list above is what they still need.

## Files changed per ticket
E2-T8 (exists = on origin/master now):
- backend/src/retrieval/embeddings.py: EXISTS (change)
- backend/src/retrieval/interfaces.py: EXISTS (change)
- backend/src/retrieval/retriever.py: EXISTS (change)
- backend/src/config.py: EXISTS (change)
- .env.example: EXISTS (change)
- docker-compose.yml: EXISTS (change)
- backend/tests/test_settings.py: EXISTS (change)
- backend/tests/test_service_gate.py: EXISTS (ADDED_INTEGRATION at :39; change if counts move)
- backend/migrations/versions/<NNNN>_openai_embed_generation.py: MISSING (new; head is 0005 today, so the next file would be 0006 if nothing else lands first)
- backend/scripts/spikes/s_v1_voyage.py: EXISTS (delete)
- backend/tests/spikes/test_s_v1_script.py: EXISTS (delete)
- backend/tests/unit/test_voyage_embed.py: EXISTS (delete)
- backend/tests/unit/test_embed.py: MISSING (new)
- backend/tests/fixtures/cassettes/openai_embeddings.json: MISSING (new)
- backend/tests/test_migrations.py: EXISTS (HEAD at :36)
- tests/compose/check_compose.sh: EXISTS (change :114, :117; plus new probe check)
- backend/tests/docker/check_image.sh: EXISTS (change :139, :140)
- backend/tests/integration/test_v3_schema.py: EXISTS (change)
- backend/tests/integration/test_generations.py: EXISTS (change)
- backend/tests/integration/test_retrieval_sql.py: EXISTS (change)
- backend/tests/unit/test_generations_sql.py: EXISTS (change)
- backend/tests/integration/test_embedding_cache_s3.py: EXISTS (rewrite)
- docs/ (embedding lines), README.md, CLAUDE.md: docs/ EXISTS; no embedding hit in README.md or CLAUDE.md in the grep output
- docs/spikes/S-V1.md: EXISTS (kept)

E2-T9 (exists = on origin/master now):
- backend/src/retrieval/rerank.py: EXISTS (change)
- backend/src/retrieval/embeddings.py: EXISTS (delete VoyageClient parts, voyage_post, VoyageError, PROVIDER, SpendCallback, RerankUnavailable)
- backend/src/retrieval/gate_thresholds.json: EXISTS (rerun fit_gate.py)
- backend/scripts/gate_demo_set.json: EXISTS (change :4)
- backend/scripts/fit_gate.py: EXISTS
- backend/scripts/check_gate_committed.py: EXISTS
- backend/src/retrieval/gate.py: EXISTS (ticket says do not edit)
- backend/src/config.py: EXISTS (change)
- backend/tests/fixtures/cassettes/voyage_rerank.json: EXISTS (delete)
- backend/tests/fixtures/cassettes/openai_rerank.json: MISSING (new)
- backend/tests/unit/test_rerank.py: EXISTS (rewrite)
- backend/tests/unit/test_gate.py: EXISTS (change :22, :103)
- backend/tests/test_model_lifecycle.py: EXISTS (change)
- backend/tests/test_probes.py: EXISTS (change)
- backend/tests/test_settings.py: EXISTS (change)
- backend/tests/test_service_gate.py: EXISTS (count)
- backend/tests/integration/test_rerank_stub_kong.py: MISSING (new)
- backend/pyproject.toml: EXISTS (delete the Voyage comment at :24)
- .env.example, docker-compose.yml: EXISTS (change)
- backend/src/llm_gateway/transport.py: MISSING (KongTransport, from E2-T6/T7; both tickets depend on it)
