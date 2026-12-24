# E1 epic review B: can each exit-criterion test fail? (commit 9fa3233)

Method: read code and tests; suites NOT run (another agent does that), so "MET" means "the test asserts it", not "it passed". One probe was run: a copy of the static-test `_scan` against planted strings (row 4). "Caught" answers come from reading, not from mutation runs. Paths are under R/backend/. LM = tests/integration/test_leak_matrix.py, RR = tests/integration/test_rls_roles.py.

Verdicts: MET 21, DEFERRED 3, NOT MET 2.

## Rows

| # | Criterion | Test (file:line) and what it asserts | CAN FAIL: concrete change | Verdict |
|---|---|---|---|---|
| 1 | migrate: all tables, FORCE RLS | tests/integration/test_v3_schema.py:534 `test_all_tables_exist` (the job exits 0, exact table and column set); RR:107 `test_roles_and_force_rls` (no public table lacks ENABLE+FORCE) | yes: add a table without FORCE, or drop one FORCE in 0003; `unforced == []` fails | MET |
| 2 | readyz role assertions per role | RR:161 runs `assert_role_safe` on real logins for fa_app, fa_worker, fa_eval (owner and superuser must raise). Only fa_app goes through `/readyz` on real Postgres (tests/test_probes_integration.py:41); tests/test_probes.py:144 is the 503 case with a stub | yes: give fa_worker a membership or BYPASSRLS in 0003, RR:161 fails. Through the endpoint only fa_app, which is the role the API runs as | MET |
| 3a | cross-tenant read | LM:56: per role, B has rows (admin) but the role sees 0 of them, sees its own, and `tenants` shows own + public only (extra: LM:73, LM:88) | yes: drop `tenant_id =` from chunks_select_app | MET |
| 3b | cross-tenant insert | LM:165: insert of B's row refused by grant or policy, then by policy after granting all writes (extra: LM:107) | yes: `WITH CHECK (true)` on a worker policy | MET |
| 3c | update in public | LM:187: moving own rows into public refused; updating public rows gives UPDATE 0; also LM:220, LM:235 | yes: add `OR tenant_id = PUBLIC` to an update policy's USING | MET |
| 3d | delete in public | LM:249: after grant, DELETE of public and B rows gives DELETE 0 and the rows remain | yes: add public to chunks_worker USING | MET |
| 3e | FK probes | LM:272, LM:302: a reference to B's row fails like a reference to nothing | yes: make an FK single-column (without tenant_id), the insert succeeds or the constraint differs | MET |
| 3f | tier filter | LM:328: tier 1 sees no tier-2 chunk or document, own and public; tier 2 sees them | yes: remove `tier_required <=` from the policy | MET |
| 3g | jurisdiction filter | LM:328, same test, separate EU row | yes: remove the `jurisdiction = ANY` clause | MET |
| 3h | self-escalation | LM:353, LM:372: advisor UPDATE of tier/role refused or UPDATE 0; admin changes only own tenant | yes: drop `app.role = 'admin'` from users_update_admin | MET |
| 3i | pooled connection reuse | LM:387 (same connection, settings are '' after commit, every table raises); tests/integration/test_principal.py:142 (app pool size 1, nothing left after a request) | yes: `set_config(..., false)` in src/auth/principal.py `_SET`: caught by test_principal.py:142 (not by LM:387, which has its own helper) | MET |
| 3j | wrong-cell 421 | tests/integration/test_wrong_cell.py:16: 421, stub handler not called, only the tenant lookup was sent | partly: removing the check is caught. Moving the check inside `if principal is None:` (src/auth/principal.py, `get_principal`) lets the second, cached request of a wrong-cell tenant pass; the test sends one request only. Small fix: call `api.get` twice | MET |
| 3k | honeytoken (listed in 5.11) | NO TEST in E1 (no match in E1 tests). Not in the epic.md exit line | n/a | DEFERRED E4-T11, line 30: "no chunk containing firm B's honeytoken is visible (`.../test_synthetic_leak.py::test_no_cross_tenant_honeytoken`)". Answer level: E5-T11 line 20 "leaks = 0 (honeytokens)" |
| 4 | `valid_range @>` in every retrieval SQL (static) | tests/unit/test_retrieval_static.py:30: every string constant in every .py under src/retrieval that has `FROM/JOIN chunks` holds both predicates at least as often; at least 3 reads; 4 planted bad strings are reported | partly. Caught: a new plain string, f-string literal or `text("...")` in any file of src/retrieval. NOT caught (probe run, all return no finding): `FROM tenants t, chunks c`; `"SELECT ... FROM " + "chunks"`; `f"... FROM {TABLE}"`; `FROM "chunks"`; predicates only in a SQL comment; `WHERE true OR (...)`. Files outside src/retrieval are not scanned (src/cache/answer_cache.py `_CHUNKS` reads chunks; its behaviour is covered by tests/integration/test_answer_cache.py:295, :304) | MET (all current SQL has the predicates; the guard is narrow) |
| 5 | overlapping version insert rejected | tests/integration/test_v3_schema.py:650: ExclusionViolation `document_versions_no_overlap` on real Postgres, for active and superseded | yes: drop the EXCLUDE (0002_v3_schema.py:90) | MET |
| 6 | A-B-A gives two rows (constraint level) | test_v3_schema.py:650: three current chunk rows at one position A, B, A are accepted; 2 rows carry hash A | yes: remove `lower(valid_range)` from chunks_identity (0002:134), the second A raises. This proves the SCHEMA allows it, not that any publish code produces it (none exists) | MET. Gap: see finding F1 |
| 7a | identical bytes: the constraint | test_v3_schema.py:650: same (doc_id, version_key, bronze_sha256) rejected by `document_versions_idem`; :574 pins the index | yes: drop the index. It only rejects the same version_key: other version_key with the same bytes is accepted, so "one row" depends on how ingest derives version_key | MET |
| 7b | identical bytes: the ingest does it | NO TEST (no ingest code) | n/a | DEFERRED E4-T2, line 31: "Given a second run on identical bytes, then no new rows are written and the embed client is called 0 times" |
| 8a | startup refuses BYPASSRLS | RR:197: real throwaway role, `ALTER ROLE ... BYPASSRLS`, `assert_role_safe` raises "role has BYPASSRLS". Helper only; the lifespan path is exercised with fa_owner (RR:161) | yes: drop BYPASSRLS from `_ATTRIBUTES` (src/db/rls.py) is caught. Not caught only if lifespan filtered problems by kind (it does not) | MET |
| 8b | startup refuses owner role | RR:161: real `lifespan(create_app())` as fa_owner raises UnsafeRoleError; as fa_app starts | yes: remove `await _check_db_role` from lifespan (src/main.py) | MET |
| 9a | flip with no query downtime | tests/integration/test_generations.py:267: fa_app retrieval loop while public then tenant A flip; no degraded or failed query; each result is all gen 1 or all gen 2 | partly: read public chunks with the public tenant's gen (mixed result) or delete old-gen rows in `activate` is caught. No assertion that a query actually ran between flip start and commit; a lock shorter than the retrieval timeout passes | MET |
| 9b | rollback with no query downtime | test_generations.py:300 `test_rollback` is sequential: retrieve, roll back, retrieve. NO TEST with queries running | no: a `rollback` that locked or emptied chunks for its duration would pass. Fix: call `rollback` inside the loop of :267 | NOT MET. E7-T13 line 27 takes "the report shows the flip and the rollback" but says nothing about queries during it |
| 10a | gate thresholds committed | tests/unit/test_fit_gate.py:197: `fit_gate.py --check` on the committed files exits 0; CI ci.yml:83 and :86 | yes: edit the set file (hash differs) or weaken the thresholds | MET. src/retrieval/gate_thresholds.json: score 0.68, gap 0.38, precision 1.0, demo_set true |
| 10b | fitted at precision >= 0.9 | test_fit_gate.py:49, :197. Data is SYNTHETIC: scripts/gate_demo_set.json, "Questions and rerank scores are invented". I recomputed: 16 items, 8 to refuse, 7 refusals, all 7 correct | yes for the code (lower the precision bar: the overlap case in :49 fails). no for quality: invented scores always fit | NOT MET on real data (E1-T8 criterion 3, known, waits for E5-T3). Not DEFERRED because no E5 ticket line accepts it: see F2 |
| 11 | cache key changes per field | tests/unit/test_answer_cache_key.py:47: each of 11 fields changed alone gives a new key; whitespace/case do not | yes: delete any entry from `fields` in src/cache/answer_cache.py. A new optional parameter left out of the hash would not be caught | MET |
| 12 | rebuild embeds only cache misses (end to end; epic.md gives it to E4) | test_generations.py:317 writes the vectors itself; no build function exists in src | partly: only a broken VoyageClient cache fails it | DEFERRED E4-T2 (epic.md line; E4-T2 line 16: "embeds only cache misses"). E4-T2 criteria test the identical-bytes rerun, not a rebuild after env-down |

Row 11 field lists: ADR-048 = question, tenant, tier set, acl_version, corpus_epoch, as_of, embed_gen, prompt_version, model. Arch 12.6 = the same, with corpus_epoch for user tenant and public. Code = all of these plus `jurisdictions` and a key version `v`. Nothing missing. ("tier set" is `tier` + `jurisdictions`.)

## New findings (not in the HANDOFF open lists as far as I read them)

- F1. Publish-time range merge (05-1 5.13: same hash extends `valid_range`, changed chunk closes the old row, silent edit closes system_range) has no owner. I grepped E4 tickets for valid_range, supersede, "range merge", chunk_hash, version_key, A-B-A: only E4-T5 (valid_range from the in-force date) and E4-T2 (cache key on chunk hash) match. E4-T2 accepts identical bytes and one-transaction publish, not a changed second version. UNSURE whether a ticket says it in other words.
- F2. No E5 ticket accepts the real-data gate fit: grep of E5 for "E1-T8", "gate_thresholds", "fit_gate", "refusal precision" finds only E5-T10 `depends_on` and E5-T11 line 20 ("gate thresholds committed after any rerank-model change"), and neither asks for a fit on the golden set. Add a criterion to E5-T3 or E5-T10, or the demo thresholds can ship.
- F3. E7-T13 line 21 runs "the commands E1-T10 (`reindex-drill`) ... provide". No such command exists: src/entrypoint.py has only `api` and `jobs migrate`, and `grep reindex src` is empty. E1-T10's description does not ask for one (it puts the workflow in E7-T13). Fix the E7-T13 text or add the command there.

## Ticket acceptance criteria not met, or without a test, at 9fa3233

Every test named in the 12 tickets exists (checked by name).

| Ticket | Criterion | State |
|---|---|---|
| E1-T8 | 3 (real golden set, precision >= 0.9) | NOT MET (known; see F2) |
| E1-T10 | 4 (gen 2 "built" from cached chunks, 0 Voyage calls) | test exists but is weak: there is no build code (row 12) |
| E1-T1 | 3 (Addendum S-V1 in decision-logs.md) | no test; grep finds it at arch/decision-logs.md:153 |
| E1-T12 | 4 (Addendum S-C2) | no test; grep finds it at arch/decision-logs.md:227 |
| E1-T4 | 6 (pyjwt >= 2.15.1, lock check) | no pytest; pin in pyproject.toml:23, `poetry check --lock` in ci.yml:63. `poetry show` not run |

Known and not repeated: real Voyage key, Cognito pool, RDS; E1-T8 criterion 3 waiting for E5-T3; HANDOFF open lists.
