# E1-T6 retriever: what later tickets build on (branch feat/E1-T6-hybrid-retriever, fdd23aa, rebased on master with E1-T4)

`from src.retrieval.retriever import Retriever`; types in `src.retrieval.interfaces`.
- `Retriever(session, embedder: Embedder, settings)`, one per request.
- `await retriever.retrieve(principal, query, as_of: date) -> RetrievalResult(passages, degraded)`.
- `session` must carry the principal settings (`get_principal_session`, or `scope_session` first). The retriever never commits.
- At most RETRIEVAL_CANDIDATE_LIMIT passages, rrf descending, `rerank_score=None`. Passage ids are unique per tenant only: the same chunk_id can appear twice (own and public), and Passage has no tenant_id.
- `degraded=True`: EmbedUnavailable or a dense statement timeout. A timeout of the FTS leg, and other DB errors, raise DBAPIError.
- `text` is the parent chunk's text, else the child's own. `doc_version` = chunks.version_last_id.
- Schema: `src/retrieval/schema/passage.v1.json` (tests/unit/test_passage_schema.py).
- Static rule (tests/unit/test_retrieval_static.py): every string in src/retrieval/ that reads chunks needs `valid_range @>` and `upper_inf(system_range)` per read.

Settings (default): RRF_K 60, HNSW_EF_SEARCH 40, RETRIEVAL_TIMEOUT_MS 400, RETRIEVAL_LEG_LIMIT 30, RETRIEVAL_CANDIDATE_LIMIT 30.

`backend/ruff.toml` ignores N818 for interfaces.py (frozen name `EmbedUnavailable`): any branch that copies interfaces.py needs the same block (byte-equal to the E1-T8 one), or CI lint fails.

Reusable in tests/integration/test_retrieval_sql.py (with the `world` and `conn` fixtures):
- `FakeEmbedder(fail=False, dim=1024)`: always the unit vector of axis 0.
- `_chunk(conn, world.a, content, axis=0|None, **columns) -> id`: child chunk under the seeded parent (valid 2020).
- `_as_app(world, world.a)`: real fa_app AsyncSession scoped to `_principal(ids)`; `_retrieve(session, ids, query, as_of, embedder, **env_knobs)`.
