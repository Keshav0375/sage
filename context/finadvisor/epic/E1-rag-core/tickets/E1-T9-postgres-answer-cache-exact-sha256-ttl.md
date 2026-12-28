---
key: "E1-T9"
title: "Add Postgres answer cache with exact sha256 key and 24 h TTL"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E1-T6"]
arch_refs: ["deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048","deep-dive/05-data-model-and-storage.md#53-tables","decision-logs.md#adr-048"]
issue: {"repo":"Keshav0375/FinAdvisor","number":392,"id":7043471815,"node_id":"I_kwDOSfd6OM8AAAABo9LZxw","url":"https://github.com/Keshav0375/FinAdvisor/issues/392"}
branch: "feat/E1-T9-postgres-answer-cache"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/469"
updated: "2026-12-24"
---
## Summary
`AnswerCache.get/put` stores completed answers in `answer_cache` under an exact sha256 key that changes with every field in the arch key, with a 24 h TTL.

## Description
Quote 12.6: "Postgres table `answer_cache` (exact only) | `sha256(normalized redacted question, tenant, tier set, acl_version, corpus_epoch of the user's tenant and of the public tenant, as_of, embed_gen, prompt_version, model)` | 24 h (`ANSWER_CACHE_TTL_S=86400`) | hit re-fetches cited chunks under RLS and re-runs verifiers; turns that failed or were interrupted are not cached; exact-only".

Build `backend/src/cache/answer_cache.py`:
- `cache_key(...) -> str`: sha256 over a canonical JSON of the 9 fields above (question normalised: trim, collapse whitespace, case-fold, redacted by the caller; tier set = sorted list of the principal's tier-relevant values `tier` and `jurisdictions`).
- `get(session, key) -> CachedAnswer | None`: miss if `expires_at <= now()`. On a hit it returns `answer`, `citations`, `source_document_ids` and the cited chunk ids; a helper `refetch_cited_chunks(session, chunk_ids)` re-reads them under RLS (the caller, E2-T10, re-runs the verifiers; a chunk no longer visible means the entry is treated as a miss).
- `put(session, key, answer, citations, source_document_ids, status)`: refuses to write unless `status == "complete"` (failed, refused, interrupted are not cached). `expires_at = now() + ANSWER_CACHE_TTL_S`.
- A new corpus version bumps `tenants.corpus_epoch`, which is in the key, so the old entry can no longer be hit.
- Uses `fa_app` grants (SELECT/INSERT/UPDATE on `answer_cache`).

Out of scope: semantic cache, retrieval cache, prompt cache, the verifier re-run (E2/E6), DELETE on erasure (E7-T22).

## Acceptance criteria
- [ ] Given a base key, when each of the 9 fields changes one at a time (question, tenant, tier set, acl_version, user corpus_epoch, public corpus_epoch, as_of, embed_gen, prompt_version, model), then 10 distinct keys result, and a whitespace/case-only change of the question gives the same key: `backend/tests/unit/test_answer_cache_key.py::test_each_field_changes_key`.
- [ ] Given a stored entry and a clock 24 h + 1 s later, when `get` runs, then it returns None: `backend/tests/integration/test_answer_cache.py::test_ttl_expiry`.
- [ ] Given a stored entry, when `tenants.corpus_epoch` is bumped (new version published) and the key is recomputed, then `get` misses: `test_answer_cache.py::test_miss_after_new_version`.
- [ ] Given `status` in `failed`, `refused`, `interrupted`, when `put` is called, then 0 rows are written: `test_answer_cache.py::test_incomplete_turns_not_cached`.
- [ ] Given tenant B and a key computed by tenant A, when B calls `get`, then None (RLS): `test_answer_cache.py::test_cross_tenant_miss`.
