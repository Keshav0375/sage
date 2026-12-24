# Arch fixes after E1 (step arch-fixes, 2026-12-24)

Checked by skeptic afd5cd83efde93374: PASS (first verdict FAIL with 5 findings, fixed in round 3).
Totals: 72 items = 37 corrected, 20 open with an owner ticket, 5 covered, 10 no owner.

Status values: `corrected`, `open -> <ticket>`, `covered` (the arch or ticket already says it), `no owner`.
Code (C) = /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review/backend. DD = arch/deep-dive.
Group A = writer 1, B = writer 2, T = ticket writer, N = no file edit. Source: R = rules.md, H = HANDOFF.md, Tn = arch-check.md of E1-Tn, ER-n = finding n of epic-review.md, boss = later message of the boss, S = the skeptic.

## Round 1: lists of rules.md, HANDOFF.md and the arch checks

| # | Group | File and section | Correction | Source | Status |
|---|---|---|---|---|---|
| 1 | A | DD/05 5.3 `turn_events` | add `user_id` (composite FK to users); 5.11 needs it | R | corrected |
| 2 | A | DD/05 5.3 `embedding_generations` | "written by migrations only" becomes: by migrations or by the owner step `owner_sql` (5.14) | H-T10, T10 | corrected |
| 3 | A | DD/05 5.4 `fa_worker` | add column SELECT on `tenants` (id, corpus_epoch, active_embed_gen), on `answer_cache` (tenant_id, cache_key, source_document_ids, expires_at), on `embedding_generations` (gen, model_id, dim, status); SELECT on content tables; no INSERT on `ingest_jobs`, `quarantine_items`, `outbox` and no SELECT on `erasure_ledger` yet (link 10) | R, H-T10, T10 | corrected |
| 4 | A | DD/05 5.4 `fa_owner` and seed line | `fa_owner` is NOCREATEROLE, so the first migrate runs as the RDS admin (0003 docstring); FORCE RLS binds `fa_owner`, so seed needs its own policy (link 10) | R | corrected |
| 5 | A | DD/05-1 5.11 | add policy `users_lookup` (0004, `app.idp_sub`) | R, T4 | corrected |
| 6 | A | DD/05-1 5.11 | add: RLS on tables without tenant_id (policy only for the roles with a grant); TEMPORARY revoked from PUBLIC | R | corrected |
| 7 | A | DD/05-1 5.11 leak matrix line | "empty DB query log" becomes: the tenant lookup is the only query | H-T11, T11 | corrected |
| 8 | A | DD/05-1 5.12 | config keys RRF_K, HNSW_EF_SEARCH, RETRIEVAL_TIMEOUT_MS, RETRIEVAL_LEG_LIMIT, RETRIEVAL_CANDIDATE_LIMIT; a parent not valid at `as_of` falls back to the child's text | T6 | corrected |
| 9 | A | DD/05-1 5.13 | chunk identity gains `kind`, and is partial WHERE upper_inf(system_range) (columns from 0002 `chunks_identity`) | R | corrected |
| 10 | A | DD/05-1 5.14 | rows by migrations or by `owner_sql`, which lifts and restores FORCE RLS in one transaction; the public tenant flips first; `retire` sees only the own and the public tenant, so the operator checks all; `activate` refuses only a tenant with nothing built, a partial build passes; `rollback` has no order guard. From the code: `retire` sets the status only and deletes no rows | H-T10, T10 | corrected |
| 11 | A | DD/04 `auth`/`principal`, DD/04-1 line 20, DD/06 6.1, DD/08 8.8 | role comes from `users`, `custom:role` never authorizes | R, T4 | corrected |
| 12 | A | DD/08 (the two wrong-cell table rows) | 421: the tenant lookup is the only query before it, no content query. DD/07 lines 73 and 161 (cell hint, zero DB reads) keep their text: they are in blocks marked superseded v2 | H-T11, T11 | corrected |
| 13 | A | DD/08 8.11 | config keys are COGNITO_*, JWKS_*, PRINCIPAL_CACHE_* (names from C/src/config.py); JWKS unusable gives 503, not 401 | T4 | corrected |
| 14 | A | DD/08 8.2 | `iat` is not checked; `exp` is required, no leeway | T4 | corrected |
| 15 | A | DD/08 8.5 and DD/09 9.2 | `user_hash` = SHA-256 of users.id, first 16 hex, unsalted | T4 | corrected |
| 16 | A | DD/08 line 68 | cache key row: epochs of the own and of the public tenant, `jurisdictions`; no history in the key | H-T9, T9 | corrected |
| 17 | B | DD/11 | add httpx, boto3, moto (test only), PyJWT[crypto], cryptography (imported directly, but only a transitive dependency) | H-T5, H-T11, T4, T5, T11 | corrected |
| 18 | B | DD/12 12.1 | `retrieve` returns `RetrievalResult`; `Passage` adds parent_id and retrieval_degraded; `put` signature of the code | T6, T8, T9 | corrected |
| 19 | B | DD/12 12.2 stage 5 | retry: 3 calls in total with 100 ms doubling backoff inside the 350 ms limit, configurable; the limit is an assumption (S-V1) | H-T5, T5 | corrected |
| 20 | B | DD/12 12.2 stage 6 | EmbedDimMismatch as in the code; on a double timeout the retriever raises and the chat caller maps it to 503 | H-T5, H-T6, T5, T6 | corrected |
| 21 | B | DD/12 12.6 | key has the epochs of the own and the public tenant, and `jurisdictions`; no conversation history, so the cache is only for a turn without history | H, T9 | corrected |
| 22 | B | DD/12 12.10 | add VOYAGE_*, EMBED_*, PERSIST_BUCKET, S3_*, RERANK_MODEL, RERANK_TOP_N, ANSWER_CACHE_TTL_S, HOME_CELL and the 5.12 keys | H-T5, H-T7, T5, T6, T7, T8 | corrected |
| 23 | B | DD/12 12.11 | gate reason LOW_CONFIDENCE maps to NO_FIRM_DOCUMENTATION in E2-T4; all scores None gives DEGRADED and no score check (open, link 10); a partly scored result refuses; with fewer than 6 passages the gap uses the last one; refusal precision counts only threshold-decided items; paths of thresholds, fit and check scripts | T8, H-T7 | corrected |
| 24 | B | decision-logs ADR-048 | dated addendum: two epochs, `jurisdictions`; no history in the key | H-T9, T9 | corrected |
| 25 | B | decision-logs ADR-042 | dated addendum: role from `users`; `iat` not checked | R, T4 | corrected |
| 26 | B | decision-logs S-V1 addendum | 350 ms is not measured (the S-V1 line says it; not edited) | T5 | covered |
| 27 | B, T | DD/10 10.3 | text search: OR query or keywords (measure on the golden set) | H-T6 | open -> E5-T10 |
| 28 | B, T | DD/10 10.3 | gate accepts without a score check while Voyage is down | H-T7, T8 | open -> E5-T10 |
| 29 | B, T | DD/10 10.3 | children of one parent can fill several of the 6 rerank places | H-T7 | open -> E5-T10 |
| 30 | B, T | DD/10 10.3 | doc_version can be later than as_of | H-T6 | open -> E2-T4 (E6-T1 re-reads by doc_version) |
| 31 | B, T | DD/10 10.3 | fa_worker INSERT on `ingest_jobs`, `outbox` | R, H | open -> E4-T2 |
| 32 | B, T | DD/10 10.3 | fa_worker INSERT on `quarantine_items` | R, H | open -> E4-T8 |
| 33 | B, T | DD/10 10.3 | fa_worker SELECT on `erasure_ledger` | R | open -> E4-T10 |
| 34 | B, T | DD/10 10.3 | seed policy for fa_owner under FORCE RLS | R, H | open -> E4-T11 |
| 35 | B, T | DD/10 10.3 | role creation on RDS: 0003 must run as an admin with CREATEROLE that owns the database | R, H | open -> E7-T5 |
| 36 | T | E2-T4 | cache only for a turn without history | H, T9 | corrected |
| 37 | T | E2-T4 | the caller redacts with Presidio and checks `llm_egress_ack` before the question goes to Voyage and before the LLM call | H-T5 | corrected |
| 38 | T | E2-T4 | LOW_CONFIDENCE maps to `refusal NO_FIRM_DOCUMENTATION` | H, T8 | corrected |
| 39 | T | E2-T4 | double timeout: 503 `UNAVAILABLE`; limit the query length; do not log driver exception text | H-T6, T6 | corrected |
| 40 | T | E5-T10 | format adapter from the golden set to fit_gate.py; no floor on the number of refusals in `fit_gate --check` | H | open -> E5-T10 |
| 41 | T | E7-T13 | reindex drill: owner steps first; public tenant first; check that the build is complete and that no tenant uses the old generation before retire; rollback has no order guard; no test proves that activate is one transaction | H-T10, T10 | open -> E7-T13 |
| 42 | T | E4-T10 | no delete for the S3 embedding cache exists | H-T5 | open -> E4-T10 |
| 43 | N | E7-T5 item 4 | immutable `custom:role` | H | covered |
| 44 | N | E8-T7 | /readyz "verifier initialised, JWKS loaded" is not in the code | T4 | covered |
| 45 | N | guard for public passages | `activate` refuses a tenant that flips before public (generations.py and item 10) | H-T6 | covered |
| 46 | N | E8-T8 | access and unhandled-error log lines have no `request_id`. E8-T8 requires the key on every line. No criterion tests these two lines | T4 | covered |

## Round 2: epic review and later messages

| # | File | Change | Source | Status |
|---|---|---|---|---|
| 57 | E2-T4 | interface line 21 corrected (RetrievalResult, no later parent expansion); rules (f) to (i); 5 new criteria on the cache | ER-3 | corrected |
| 58 | E2-T4 | generation used and source document ids are not in the retriever result | ER-3 | open -> E2-T4 |
| 59 | E5-T10, pointer in E5-T3, line in E1-T8 | criterion: gate fit on the real golden set, precision >= 0.9, `demo_set: false`; closes E1-T8 criterion 3 (#409). In E5-T10 because the verified set is merged by E5-T5, which depends on E5-T3 | ER-2, boss | open -> E5-T10 |
| 60 | E4-T2 | the ticket writes the publish and range-merge code; new criteria for A-B-A, the silent edit, and a rebuild that embeds only misses | ER-4 | corrected |
| 61 | E7-T13 | owns the `reindex-drill` command, new criterion; size S to M | ER-5, boss | corrected |
| 62 | DD/10 10.3, E8-T8 | client `X-Request-Id` has no length or format check | ER-6 | open -> E8-T8 |
| 63 | DD/10 10.3, E8-T8 | handlers in main.py log exception text | ER-6 | open -> E8-T8 (E2-T4 for its own route) |
| 64 | DD/10 10.3, E2-T8 | `LANGFUSE_HOST` has no https or userinfo check | ER-6 | open -> E2-T8 |
| 65 | DD/10 10.3, E6-T1 | the static `valid_range @>` guard is narrow | ER-7 | open -> E6-T1 |
| 66 | DD/10 10.3, E6-T1 | `refetch_cited_chunks` keys chunks by id only (theoretical) | ER-8 | open -> E6-T1 |
| 67 | E8-T8 | `bind_request_context` takes request_id only; X-User-Id is not read; tenant_id and user_hash are bound in principal.py | boss | corrected |

Skipped as told: bullet 1 of ER-6 (SCRAM verifier in a log) is fixed in code; ER-1 is a test, not a ticket.

## Round 3: findings of the skeptic

| # | File | Change | Source | Status |
|---|---|---|---|---|
| 68 | DD/12 12.2 stage 8, DD/04 line 25 | no parent expansion after rerank: the parent text comes from the stage 6 SQL | S | corrected |
| 69 | DD/05-1 5.11 | the policy allows UPDATE on `users` only by admin, but no role has the UPDATE grant today | S | corrected |
| 70 | E1-T8 | does not block E5-T10; #409 stays open until E5-T10 closes it. The frontmatter of E5-T10 still lists E1-T8 in `depends_on`, so a tool that reads only frontmatter can hold E5-T10 while E1-T8 is not done | S | corrected |
| 71 | E8-T8 | a processor replaces a `user_id` key with `user_hash` (criterion 3 needs it) | S | corrected |
| 72 | E7-T13 | how does the drill get a login as `fa_owner`? | S | open -> E7-T13 |

## Changed ticket files (update their GitHub issues)

E1-T8, E2-T4, E2-T8, E4-T2, E4-T8, E4-T10, E4-T11, E5-T3, E5-T10, E6-T1, E7-T5, E7-T13 (also size M on the board), E8-T8.

## No owner (code or tooling; accepted by the boss, no new tickets)

| # | Point | Source |
|---|---|---|
| 47 | 0002 accepts an empty `valid_range` | H |
| 48 | tests/docker/check_image.sh fails 9 tests, also on master | H |
| 49 | T4: JWKS wait about 10 s; unknown kid gives 401 while JWKS is down; a DB error in the user lookup gives 500 | H |
| 50 | compose with docker-compose.override.yml fails: "invalid choice: 'uvicorn'" | H-T5 |
| 51 | `new_id()` defaults to the constant `use1-a`, not HOME_CELL | H-T11, T11 |
| 52 | `cryptography` is imported but not declared in pyproject.toml | H-T11, T11 |
| 53 | check_compose.sh does not rebuild stale images | H, H-T10 |
| 54 | rerank accepts a score outside 0..1 | H-T7 |
| 55 | `owner_sql` accepts a dim other than 1024; `activate` does not compare model_id with EMBED_MODEL | T10 |
| 56 | UNVERIFIED without accounts: Voyage latency, real rerank reply shape and latency, real Cognito pool | H, H-T7 |

Not arch, for the boss at close: board_set.py maps done to "Done" and does not know "Dev complete"; headOf in the boss plugin; worktrees and the stopped container t11v-verify-pg.
