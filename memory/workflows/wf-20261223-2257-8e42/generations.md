# E1-T10 embedding generations: `backend/src/retrieval/generations.py` (branch feat/E1-T10-embedding-generations, 9fa3233 on origin/master 3dbbf08)
Order for a new gen N:
1. Owner (fa_owner): `register, index = owner_sql(N, model_id, dim)`; run each as its own command, outside a transaction. `register` lifts FORCE RLS inside its own tx (`lock_timeout_ms=2000` keyword: on a timeout ROLLBACK, rerun); `index` is CREATE INDEX CONCURRENTLY `chunks_embedding_gen<N>_hnsw` (if it fails, drop the invalid index, rerun).
2. Worker: `start_generation(s, N, model_id, dim)`: row is `building`, model/dim match, index valid.
3. Build each tenant's gen-N chunk rows (parents too). No builder exists in src; ingest / reindex-drill does it. Embed with VoyageClient + the same cache: unchanged text costs 0 calls.
4. `mark_validating(s, N)` (building -> validating); ladder rerun.
5. `activate(s, tenant_id, N, Validation(gen=N, recall_drop_points=old-new))`: PUBLIC tenant first, then others. First activate sets the gen `active`.
- `rollback(s, tenant_id, prev_gen)`: prev_gen must be `active`. No order guard.
- `retire(s, N)`: status only, no row deleted; refuses if a visible tenant (own or public) points to N. A tenant still on N is served but cannot roll back to it: check all tenants first.
Roles: all steps fa_worker with `scope_session` for that tenant; never commit (caller commits); each step is a savepoint.
Locks: every step locks all generation rows FOR NO KEY UPDATE until commit (READ COMMITTED). Keep the tx short.
Errors: `GenerationError` (refused, nothing changed); DBAPIError for a missing grant (fa_app).
Limits: `MAX_RECALL_DROP_POINTS = 2.0` (negative drop = better, passes; NaN/inf refused). `activate` refuses a tenant with chunks at its gen and no embedded one at N (chunks valid today and system-current only); partial builds pass.
Migration 0005: fa_worker SELECT(gen, model_id, dim, status) + policy `embedding_generations_select_worker`. Head is 0005.
- E1-T10 merged: PR #471 merge commit 64156f7b5803cadf3a0cff99bfba3f5b0f27102e, verifier aa09ce313850c7d34 (issue #388 closed, branch gone)
