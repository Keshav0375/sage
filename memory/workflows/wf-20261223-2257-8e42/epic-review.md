# E1 epic review at 9fa323360e5ee5e3811839ef6cc6aa8b35f53c16

Result: 26 rows: MET 21, DEFERRED 3, NOT MET 2 (9b, a missing test, no defect seen; 10b, only a demo fit exists, known). Tests: unit 587 passed, integration 124 passed, 0 failed, 0 skipped. No blocking security defect found.

"MET" = the test asserts the behaviour (part B, by reading) and the test passed in the run of part A. No mutation runs were done: "can fail" answers come from reading.

## How to repeat
R = /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review, W = /Users/keshav/Projects/sage/memory/workflows/wf-20261223-2257-8e42
- UNIT: `cd R/backend && ANTHROPIC_API_KEY=ci-unused-anthropic-key ANTHROPIC_BASE_URL=https://api.anthropic.com poetry run pytest -m "not integration" -v`: 587 passed, 124 deselected
- INT: `cd R && PYTEST_ADDOPTS="-rA" make test-integration ENV_FILE=W/env/E1-review.env INTEGRATION_PROJECT=fa-e1-review`: 124 passed, 587 deselected (REQUIRE_SERVICES=1, PostgreSQL 17.10, pgvector 0.8.5, containers created by the run)
- "Deselected" is only the other suite: 587 + 124 = 711 = all collected tests. One run of each suite, so flakiness is not measured.

Integration counts, all with 0 skipped and 0 failed: test_leak_matrix 29, test_rls_roles 23, test_retrieval_sql 16, test_answer_cache 14, test_generations 14, test_principal 6, test_v3_schema 6, test_wrong_cell 2; others: test_migrations 5, test_embedding_cache_s3 3, test_probes_integration 2, test_kafka_stopped_fixture 2, test_kafka_reachable 1, test_race_harness 1.

## Exit criteria
Paths are under R/backend/tests. LM = integration/test_leak_matrix.py, RR = integration/test_rls_roles.py, VS = integration/test_v3_schema.py, TG = integration/test_generations.py.

| # | Criterion | Verdict | Test and suite | Result and limits |
|---|---|---|---|---|
| 1 | `migrate` creates all tables with FORCE RLS | MET | INT VS:534 test_all_tables_exist; RR:107 test_roles_and_force_rls | passed |
| 2 | readyz role assertions pass for each role | MET | INT RR:161 (`assert_role_safe` on real logins of fa_app, fa_worker, fa_eval); test_probes_integration.py:41; UNIT test_probes.py:144 | passed. Only fa_app goes through the `/readyz` endpoint; the API runs only as fa_app |
| 3a | leak: cross-tenant read | MET | INT LM:56 | passed |
| 3b | leak: cross-tenant insert | MET | INT LM:165 | passed |
| 3c | leak: update in `public` | MET | INT LM:187, :220, :235 | passed |
| 3d | leak: delete in `public` | MET | INT LM:249 | passed |
| 3e | leak: FK probes | MET | INT LM:272, :302 | passed |
| 3f | leak: tier filter | MET | INT LM:328 | passed |
| 3g | leak: jurisdiction filter | MET | INT LM:328 | passed |
| 3h | leak: self-escalation | MET | INT LM:353, :372 | passed |
| 3i | leak: pooled reuse | MET | INT LM:387; test_principal.py:142 | passed |
| 3j | leak: wrong-cell 421 | MET | INT test_wrong_cell.py:16; UNIT test_cell_directory.py test_cached_principal_of_another_cell_gets_421 | passed |
| 3k | leak: honeytoken (arch 5.11 only, not in epic.md) | DEFERRED E4-T11 | none in E1 | E4-T11 line 30 accepts it |
| 4 | `valid_range @>` in every retrieval SQL | MET | UNIT unit/test_retrieval_static.py:30 | passed. All present SQL has it; the guard is narrow, see finding 7 |
| 5 | overlapping version insert rejected | MET | INT VS:650 test_bitemporal_constraints | passed |
| 6 | A-B-A text gives two rows | MET (schema) | INT VS:650 | passed. Shows that the schema accepts it; no publish code exists yet, see finding 4 |
| 7a | identical bytes twice give one row: constraint | MET | INT VS:650, :574 | passed. Holds for the same `version_key` |
| 7b | identical bytes twice give one row: ingest | DEFERRED E4-T2 | no ingest code in E1 | E4-T2 line 31, and epic.md |
| 8a | startup refuses a BYPASSRLS role | MET | INT RR:197 (real role with BYPASSRLS, `assert_role_safe`) | passed. The startup path calls this same function; the path itself is run with the owner role (8b) |
| 8b | startup refuses an owner role | MET | INT RR:161 (real `lifespan` as fa_owner raises UnsafeRoleError) | passed |
| 9a | generation flip with no query downtime | MET | INT TG:267 test_flip_no_downtime (fa_app queries in a loop during two flips) | passed. It does not assert that a query ran between start and commit of a flip |
| 9b | generation rollback with no query downtime | NOT MET | INT TG:300 test_rollback | passed, but it is sequential: no query runs during the rollback. See finding 1 |
| 10a | gate thresholds committed | MET | UNIT unit/test_fit_gate.py:197; `python backend/scripts/fit_gate.py --check` in ci.yml:83 | passed. score 0.68, gap 0.38, `demo_set: true` |
| 10b | gate fitted at precision >= 0.9 | NOT MET (known: E1-T8 criterion 3 waits for E5-T3) | UNIT unit/test_fit_gate.py:49 on invented scores | passed on the demo set only (precision 1.0, 7 refusals in 16 items). Says nothing about real quality. See finding 2 |
| 11 | answer cache key changes with each field | MET | UNIT unit/test_answer_cache_key.py:47 (11 fields); INT test_answer_cache.py | passed. All ADR-048 fields are in the key |
| 12 | rebuild embeds only misses, end to end | DEFERRED E4-T2 | INT TG:317 shows only the client cache | by epic.md, but no criterion in E4-T2 tests it, see finding 4 |

## Findings, worst first
No E1 code defect found that blocks. Findings 1 and 2 are open exit criteria; the boss decides if they stop the close.

1. **Exit criterion 9b has no proof.** backend/tests/integration/test_generations.py:300. From reading, `rollback` (backend/src/retrieval/generations.py:176-180) makes the same pointer UPDATE under the same lock as `activate`, so a defect is not expected. Fix: call `rollback` for both tenants inside the query loop of test_flip_no_downtime (:267). E7-T13 line 27 asks for a rollback in the report, not for queries during it.
2. **Exit criterion 10b holds only for the demo set (known).** The open work is criterion 3 of E1-T8 itself, so nothing outside E1 accepts it. E5-T3 gives the golden set, but no E5 ticket mentions the fit on it. If E1 closes, only E1-T8 (issue #409) keeps this work; add a criterion to an E5 ticket, or the demo thresholds can ship.
3. **Rules that E2-T4 must get in its ticket** (part C, shown by a script on a real database; E1 code does what its tickets ask):
   - Read the cache key inputs once, before retrieval. Read at `put` time, an answer from old passages was stored and served under the new key (backend/src/cache/answer_cache.py:58-72). A flip between key read and retrieval, then a rollback, also serves the wrong generation; `RetrievalResult` does not return the generation (backend/src/retrieval/retriever.py:109, :129), so the caller cannot see it.
   - Do not cache a degraded turn: `put` cannot know it (answer_cache.py:116-130), and the weak answer was served after recovery (entry life up to 24 h).
   - Degraded = `RetrievalResult.degraded` OR `RerankResult.degraded`. With only embedding down, the gate says OK and `RerankResult.degraded` is False.
   - Store a gate refusal as `refused` or not at all.
   - `Passage` has no document id (backend/src/retrieval/interfaces.py:19-31), but `put` needs `source_document_ids`, which erasure uses.
   - E2-T4 line 21 still says `retrieve -> list[Passage]` and a later parent expansion; both are old.
4. **Plan gaps in E4-T2.** Line 24 uses "the range merge ... as built in E1-T2", but E1 has only the constraints, no publish code. Its criteria (lines 30-33) test neither a changed second version (A-B-A, closed ranges, silent edit) nor "a rebuild embeds only misses", which epic.md gives to it. Add both.
5. **Plan gap: `reindex-drill` command.** E7-T13 lines 21 and 23 expect it from E1-T10. It does not exist, and E1-T10 line 27 puts the drill out of scope, so no ticket owns the drill code.
6. **Minor security, can happen now** (part D):
   - backend/src/entrypoint.py:72-80: a failed `migrate` can log the SCRAM verifier of a role (statement text from backend/migrations/versions/0003_roles_rls.py:263-285).
   - backend/src/observability/logging.py:42-47: `X-Request-Id` of the client goes to each log line with no length or format check.
   - backend/src/config.py:163, :234: `LANGFUSE_HOST` has no https or userinfo check (operator setting only).
   - The known "driver exception text in logs" item is in handlers that exist now (backend/src/main.py:144, :158, :184), not only in future API code.
7. **Narrow static guard (row 4).** Not found by the scan: comma join, `"FROM " + "chunks"`, `f"FROM {TABLE}"`, `FROM "chunks"`, predicates in a comment, and files outside src/retrieval (backend/src/cache/answer_cache.py reads chunks; integration tests cover it).
8. **Low, theoretical.** backend/src/cache/answer_cache.py:155 keys re-read chunks by id only; the same UUID in the own tenant and in `public` would check the wrong row. Shown only with a forced id.

## Security result (part D, code reading, no live database)
Grants of the four roles agree with arch 5.4 (table in epic-review-D.md); tenant and user come from the verified token and the role from `users`; SQL strings have no request values; the cache key and RLS keep tenant, tier and jurisdiction apart; gitleaks found nothing.

## Single-ticket criteria that are not met yet
| Ticket | Criterion | State |
|---|---|---|
| E1-T8 | 3, real golden set | not met, known, waits for E5-T3 (row 10b, finding 2) |
| E1-T10 | 4, generation 2 built from cache | test passes, but the test writes the rows itself: no build code exists |
| E1-T1 #3, E1-T12 #4, E1-T4 #6 | addenda S-V1 and S-C2; pyjwt pin | met by inspection, no test |

## Not checked, and process notes
- No mutation runs; no repeat runs; lint and type checks not run. Real Voyage, Cognito and RDS: known. State of issue #409 on GitHub: taken from HANDOFF.md.
- Part C migrated as a superuser, used mocked Voyage replies, and did not run the JWT path.
- Local tools differ from CI (Poetry 2.5.1 and psql 18.6; CI has 2.1.2 and 17). From ci.yml, CI does not run the 2 compose_only tests of test_kafka_stopped_fixture; they passed here.
- The boss plugin accepts builder agents only for one ticket. A general-purpose agent ran the tests in place of builder:runner, and researcher:skeptic did the security part in place of builder:security-reviewer.
- Left behind: R/backend/.venv, and possibly one anonymous Docker volume of the removed container fa-e1-review-c.
- Raw logs are in a temporary folder: /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/ and /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-C/.

## Sources
epic-review-A.md (tests, a2ed446ebd7fff8f9), epic-review-B.md (criteria, a8d182a7c8abc884d), epic-review-C.md (chain, ac8576459d6a9f41f), epic-review-D.md (security, ac7f6e944a832f914).
Changed from part B: 3j is no longer called weak, because test_cached_principal_of_another_cell_gets_421 covers the cached case; finding 4 corrects B's "no ticket mentions the range merge".

## Confirmation
Checker a467bf96f7b423d8b (made none of the parts), report epic-review-confirm.md. On the first version it confirmed 25 of 26 rows and all findings, and refuted 10b, which was DEFERRED. This version takes its ruling (10b NOT MET) and adds the gap on row 12 to finding 4; findings after 1 moved down by one number.

## Update after the review (2026-12-24, by the boss)
- Row 9b is now MET: PR #472 (2f68949) calls rollback inside the query loop of test_flip_no_downtime. GREEN by a66bb65e514164bd5 at 3509efd, whose files equal master 2f68949. Finding 6, first bullet, is fixed in the same PR.
- Tests there: unit 589, integration 127, 0 failed, 0 skipped.
- Final count: MET 22, DEFERRED 3, NOT MET 1 (10b, waits for E5-T10, issue #409).
