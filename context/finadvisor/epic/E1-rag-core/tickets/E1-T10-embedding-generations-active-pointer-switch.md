---
key: "E1-T10"
title: "Add embedding generations with active-pointer switch and rollback"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E1-T5"]
arch_refs: ["deep-dive/05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#516-failure-modes-and-done-checks","deep-dive/05-data-model-and-storage.md#54-roles-d13"]
issue: {"repo":"Keshav0375/FinAdvisor","number":388,"id":7043467941,"node_id":"I_kwDOSfd6OM8AAAABo9LKpQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/388"}
branch: "feat/E1-T10-embedding-generations"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/471"
updated: "2026-12-24"
---
## Summary
A worker-side API builds a new generation beside the old one, flips `tenants.active_embed_gen` in one transaction only after `validating` passed, and can roll back with no query downtime.

## Description
Quote 5.14: "Flow: build, validate (ladder rerun, recall@10 within 2 points), flip the pointer in one transaction, keep the old generation for rollback, retire and delete it after verification." 5.16: "Active generation half-built: queries use the old pointer; flip refused unless status `validating` passed."

Build `backend/src/retrieval/generations.py` (runs as `fa_worker`, which may UPDATE `embedding_generations(status)` and `tenants(active_embed_gen)`):
- `start_generation(gen, model_id, dim)`: insert `building`; creates the partial HNSW index `WHERE kind='child' AND embed_gen = <gen>` (`m=16, ef_construction=64`) via `CREATE INDEX` with the integer inlined (owner-created: if `fa_worker` cannot, the index creation is a documented `migrate` step and `start_generation` asserts it exists; ASSUMPTION, reported as a question).
- `mark_validating(gen)`, `activate(tenant_id, gen)`: refuses unless status is `validating` and a validation record (recall@10 delta <= 2 points, supplied by the caller from the ladder rerun) is passed; flips the pointer and sets old gen status stays `active`->`retired` only on `retire(gen)`; `rollback(tenant_id, prev_gen)` flips back in one transaction.
- Re-embedding uses the E1-T5 client and the sha256+model cache, so unchanged chunks cost no calls.
- Retrieval (E1-T6) already reads the pointer; nothing here changes it.

Out of scope: the `reindex-drill` workflow (E7-T23), ladder rerun itself (E5), deleting retired generation rows beyond `retire`.

## Acceptance criteria
- [ ] Given gen 2 in `building`, when `activate` is called, then it raises and `active_embed_gen` stays 1; with status `validating` and recall delta 1.5 points, `activate` succeeds; with delta 2.5 points it raises: `backend/tests/integration/test_generations.py::test_activate_gate`.
- [ ] Given a retrieval loop running during `activate`, when the pointer flips, then no query errors and each query sees exactly one generation (all chunks of gen 1 or all of gen 2): `test_generations.py::test_flip_no_downtime`.
- [ ] Given gen 2 active, when `rollback(tenant, 1)` runs, then retrieval returns gen-1 chunks again: `test_generations.py::test_rollback`.
- [ ] Given gen 2 built from chunks whose `chunk_hash`+model are cached, when built, then 0 Voyage calls: `test_generations.py::test_rebuild_embeds_only_cache_misses`.
- [ ] Given `fa_app`, when it tries to update `tenants.active_embed_gen`, then permission denied: `test_generations.py::test_app_cannot_flip`.
