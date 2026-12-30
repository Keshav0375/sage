verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

Reviewed `f7d5395..eab32b2`, database part. `git diff --stat f7d5395 eab32b2 -- backend/migrations` shows one new file, `versions/0008_openai_embed_generation.py` (53 lines); 0001-0007 are unchanged, single head 0008. Probes ran on a private `pgvector/pgvector:0.8.5-pg17` container (removed afterwards) from a `git archive` copy of the sha. The worktree was not edited.

No blocker and no fix. Three notes.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/retrieval/retriever.py:63 (policies from 0003, older than this diff) | The GIN index cannot serve full text for `fa_app`: `ts_match_vq.proleakproof = f`, so RLS does not allow `@@` as an index condition. | As `fa_app`, `SELECT id FROM chunks, <OR tsquery> q WHERE kind='child' AND tsv @@ q AND embed_gen=2 AND <validity>` on 20,000 rows filters `tsv @@` after a tenant/btree index scan, even with every competing GiST/identity index dropped. As superuser the same query uses `chunks_tsv_gin`. Same for the old all-words query. Harmless at 2.5k chunks; the OR query ranks more rows. | Nothing in E2-T8. Record it beside the partition/index triggers (arch 05-1 5.12) and measure against `RETRIEVAL_TIMEOUT_MS` later. |
| note | backend/src/retrieval/retriever.py:122 | The pointer query now takes ACCESS SHARE on `embedding_generations` and runs before the retrieval `statement_timeout` is set (:161). | `fa_app` transaction A holds the lock; `fa_owner` runs `owner_sql(3,...)[0]` and waits for ACCESS EXCLUSIVE; `fa_app` query B waited 1.70 s behind it (register gave up at 2.00 s, `LockNotAvailableError`), far over the 350 ms stage budget. Rare operator step, documented at generations.py:80-81. | None needed. If it matters, lower `lock_timeout_ms` in the operator step. |
| note | backend/migrations/versions/0008_openai_embed_generation.py:37,39 | By design (ticket), but existing generation-1 chunks become invisible to both legs, and `rollback` cannot return to the retired generation 1. | After upgrade a database holding only gen 1 chunks returns no passages until re-ingest. No rows are lost (7 gen 1 chunks still present); `alembic downgrade 0007` restores them. No ingest writer exists yet. | None. |

## Locks: the new join against `owner_sql`
- Retriever transaction holds AccessShareLock on `tenants`, `tenants_pkey`, `tenants_slug_key`, `embedding_generations`, `embedding_generations_pkey` (from `pg_locks`), until the caller's transaction ends, not just the statement.
- `owner_sql` register needs AccessExclusiveLock on `embedding_generations` (NO FORCE / FORCE). It conflicts with AccessShare: seen ungranted in `pg_locks` while the reader transaction was open; later readers queued behind it; after `ROLLBACK`, `relforcerowsecurity = t`.
- Flip (`FOR NO KEY UPDATE`, RowShare) does not conflict with the reader.
- A later chat pipeline must end this transaction before the model stream, or register steps will time out.

## Checked and fine

Integration run (`worktree.py run E2-T8 --slot integration -- make test-integration PYTEST='poetry run pytest tests/integration/test_v3_schema.py tests/integration/test_generations.py tests/integration/test_leak_matrix.py tests/integration/test_retrieval_sql.py'`): **`69 passed in 50.90s`**, exit 0. Two earlier attempts failed (`62 passed, 8 errors`, connection refused; then exit 2 at stack start) because another reviewer's run of the same ticket shared the compose project `sde-e2-t8-it` and tore it down. That is a factory problem, not a code defect: `worktree.py` names the project per ticket while allowing two integration slots.

Migration, from 0007 with 4 tenants and 7 gen 1 chunks (state read after each step):

| step | run as | result | pointers | default | generations | FORCE on tenants / embedding_generations |
|---|---|---|---|---|---|---|
| at 0007 | - | - | 1 (x4) | 1 | 1 active | t/t, t/t |
| upgrade | non-superuser CREATEROLE db owner (RDS-like) | ok | 2 (x4) | 2 | 1 retired, 2 active | t/t, t/t |
| upgrade | fa_owner | ok | 2 (x4) | 2 | 1 retired, 2 active | t/t, t/t |
| upgrade with gen 2 pre-registered | fa_owner | UniqueViolation | 1 | 1 | unchanged; no gen2 index | t/t, t/t |
| upgrade failing at the alembic_version write (test trigger) | fa_owner | rolled back | 1 | 1 | 1 active only; no gen2 index | t/t, t/t |
| downgrade with one gen 2 chunk | owner admin, and fa_owner | ForeignKeyViolation `chunks_embed_gen_fkey` | 2 (x4) | 2 | unchanged; gen2 index still valid; chunks 7 + 1 | t/t, t/t |
| downgrade after removing that chunk | fa_owner | ok | 1 | 1 | 1 active; gen2 index gone | t/t, t/t |
| upgrade again | fa_owner | ok | 2 | 2 | 1 retired, 2 active | t/t, t/t |

`relrowsecurity` was true everywhere too; no public table was left unforced; the hash of all `pg_policies` rows was identical in every state. The migration adds no grant.

Isolation, the new query `SELECT g.gen, g.model_id FROM tenants t JOIN embedding_generations g ON g.gen = t.active_embed_gen WHERE t.id = $1`:

| role | settings | $1 | result |
|---|---|---|---|
| fa_app | A | A | `(2, text-embedding-3-small)` |
| fa_app | A | B | `[]` |
| fa_app | A | public | `(2, ...)` (shared tenant by policy) |
| fa_app | A | no WHERE (control) | A and public only, never B |
| fa_eval | A | A, B | `[]` (eval_pin); public only |
| fa_app, fa_eval | none, fresh connection | A | error 42704 `unrecognized configuration parameter "app.tenant_id"` |
| fa_app | all but tenant_id, fresh connection | A | error 42704 |
| fa_app, fa_eval | unset on a reused connection | A, B | error 22P02 `invalid input syntax for type uuid: ""` (fails closed) |

`fa_app` UPDATE on `tenants` and on `embedding_generations`: 42501 permission denied.

Plans (`enable_seqscan=off`):
- Dense, generation 2: `Index Scan using chunks_embedding_gen2_hnsw`, as superuser and as `fa_app`.
- OR-word full text: `Bitmap Index Scan on chunks_tsv_gin` with `Index Cond: tsv @@ '''custody'' | ''rule'''` as superuser, after dropping competing indexes inside a rolled-back transaction (the planner otherwise prefers `chunks_no_overlap`). Not as `fa_app`, see note 1.
- Text of `statement(2, ...)`: dense+FTS has 3 `valid_range @>`, 3 `upper_inf(system_range)`, 2 `embed_gen = 2` (both legs, plus the parent join's validity); FTS alone has 2, 2, 1. Both predicates and the generation filter are in every leg.

OR-word expression (retriever.py:56-57), run as `fa_app`:

| input | OR result |
|---|---|
| `custody rule fees` | `'custody' \| 'rule' \| 'fees'` |
| `-custody "rule` | `'custody' \| 'rule'` |
| `custody` | `'custody'` |
| empty, `?!.,;:` | empty tsquery |
| `o'brien \ back\slash "q"` | `'o' \| 'brien' \| 'back' \| 'slash' \| 'q'` |
| `http://ex.com/p?a=1&b=2` | `'ex.com/p?a=1&b=2' \| 'ex.com' \| '/p?a=1&b=2'` (lexemes keep `&`) |
| `client-money` | `'client-money' \| 'client' \| 'money'` |
| `custody & rule`, `custody \| rule`, `!custody <-> (rule):*` | `'custody' \| 'rule'` |

Plus 100,000 random strings built from operators, quotes, backslashes, URLs, entities, non-ASCII and whitespace: no error, and 0 cases where the result differed from `plainto_tsquery` with only its operators turned into `|`. Operators typed by the user are dropped, so `-word` no longer excludes on this fallback path; the ticket asks for that.

Also: old-code compatibility (nothing dropped or renamed; the old image searching gen 2 with voyage vectors is stated in the migration docstring, with downgrade first); composite keys (no new foreign key); no `SECURITY DEFINER` added.

## Not checked
- Deadlock between a running 0008 upgrade or downgrade and live retriever transactions (they lock `tenants`/`embedding_generations`/`chunks` in a different order): read from code only, not run. Either side would roll back cleanly; compose migrates before the api starts.
- Real RDS: the non-superuser owner is a simulation.
- CREATE INDEX build time and recall on a large `chunks` table: no such data exists.
- A generation-2 query with a real OpenAI vector: no key; test vectors only.
