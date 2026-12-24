# E1-T9 answer cache: backend/src/cache/answer_cache.py (commit 5d098a2)
All DB calls: AsyncSession as fa_app, inside a transaction with the principal settings set; caller commits.
- `cache_key(*, question: str, tenant: UUID, tier: int, jurisdictions: Iterable[str], acl_version: int, user_corpus_epoch: int, public_corpus_epoch: int, as_of: date, embed_gen: int, prompt_version: str, model: str) -> str`
  (question already redacted; a datetime as `as_of` raises TypeError)
- `async get(session, key: str) -> CachedAnswer | None`
- `async put(session, key: str, answer: str, citations: list[dict[str, Any]], source_document_ids: Sequence[UUID], status: str, *, ttl_s: int) -> None`
- `async refetch_cited_chunks(session, chunk_ids: Sequence[UUID], *, as_of: date) -> dict[UUID, CitedChunk] | None`
`CachedAnswer(answer: str, citations: list[dict], source_document_ids: list[UUID], chunk_ids: list[UUID])`
`CitedChunk(content: str, parent_id: UUID | None)`: the cited row's own text, not its parent's.
Miss: `get` returns None (absent, expired, other tenant). `refetch_cited_chunks` returns None (test `is None`)
when any id is hidden by RLS, outside `as_of`, superseded, or when no id is given.
Caller (E2-T4): redact question and answer; pass `ttl_s=settings.answer_cache_ttl_s` and the real turn status
(only "complete" writes). Each citation is `{"chunk_id": "<uuid str>", ...}` (assumed shape; put raises without it).
On a hit: refetch `hit.chunk_ids` with the same as_of; None means run the turn as a miss; else re-run the
verifiers (parent text: refetch the parent_ids). `build_engine` hides bound values in errors.
Merged: PR https://github.com/Keshav0375/FinAdvisor/pull/469, merge commit 02c7e7138d5f87032d50658cea31f59aca5410fb, verifier afd7d2f92b1fd5029 (GREEN at 78931de).
