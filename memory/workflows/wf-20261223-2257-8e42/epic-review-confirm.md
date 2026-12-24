# Confirmation of the E1 verdict table (researcher:skeptic)

Result: **NOT CONFIRMED** as written: one row verdict (10b) is wrong. All other rows and findings 1-7 hold.

Counts: MET 21, DEFERRED 3 (3k, 7b, 12), NOT MET 2 (9b, 10b). Table says 21 / 4 / 1. Total 26.

## Checks
- R HEAD is 9fa323360e5ee5e3811839ef6cc6aa8b35f53c16; `git status --porcelain` is empty.
- unit.xml: 587 passed, 0 failed, 0 errors, 0 skipped. integration.xml: 124 passed, 0 failed, 0 errors, 0 skipped. Per-file integration counts match the table.
- Every test named in the rows is in its junit file as passed (all parametrised cases).
- Method: reading only; no suites, containers or mutation runs. Paths below are under R/backend. GitHub issue #409 state was not checked.

## Rows
- 1 CONFIRMED: tests/integration/test_v3_schema.py:534-554 (exact table and column set), test_rls_roles.py:107-119 (no table without forced RLS).
- 2 CONFIRMED: test_rls_roles.py:161-171 runs assert_role_safe on real logins of the three app roles; tests/test_probes_integration.py:30,41 goes through /readyz as fa_app only, as stated. tests/test_probes.py:144 stubs the check, so it proves the 503 mapping only.
- 3a CONFIRMED: test_leak_matrix.py:56-70 (B rows exist for admin, 0 for the role, own rows > 0).
- 3b CONFIRMED: :165-183 (refused again after write grants, so the policy holds).
- 3c CONFIRMED: :187-217, :220-232, :235-245.
- 3d CONFIRMED: :249-269.
- 3e CONFIRMED: :272-299, :302-324 (B's row fails like a missing row). fa_app and fa_worker only.
- 3f CONFIRMED: :328-350 (tier-2 row hidden at tier 1, visible at tier 2).
- 3g CONFIRMED: :328-350 (EU row hidden with US only).
- 3h CONFIRMED: :353-368, :372-383.
- 3i CONFIRMED: :387-416; test_principal.py:142-164.
- 3j CONFIRMED: test_wrong_cell.py:16-34 (421, only the principal lookup names a table); tests/unit/test_cell_directory.py:84-113 (cached principal).
- 3k CONFIRMED (DEFERRED): honeytoken is in arch 05-1 line 28, not in epic.md; E4-T11 line 30 accepts it.
- 4 CONFIRMED: tests/unit/test_retrieval_static.py:30-45, with planted bad SQL. Narrow, see finding 6.
- 5 CONFIRMED: test_v3_schema.py:657-669.
- 6 CONFIRMED (schema only): test_v3_schema.py:703-717, hand-inserted rows; no publish code.
- 7a CONFIRMED: test_v3_schema.py:681-689 rejects the same (doc_id, version_key, bronze_sha256); index pinned at :586.
- 7b CONFIRMED (DEFERRED): E4-T2 line 31 (identical bytes: no new rows, 0 embed calls).
- 8a CONFIRMED: test_rls_roles.py:186-212 with _check at :94-100; startup calls the same function, src/main.py:98.
- 8b CONFIRMED: test_rls_roles.py:173-179 (real lifespan as fa_owner raises).
- 9a CONFIRMED: test_generations.py:267-297. Overlap of a query with a flip is likely but not asserted, as stated.
- 9b CONFIRMED (NOT MET), neither too strict nor too soft: test_generations.py:300-314 is sequential. epic.md defers only the drill to E7-T13, not the no-downtime property. A test gap, not a seen defect.
- 10a CONFIRMED: tests/unit/test_fit_gate.py:196-199; .github/workflows/ci.yml:83; thresholds 0.68 / 0.38, demo_set true; bar 0.9 in scripts/fit_gate.py:28,:134.
- 10b **WRONG** (DEFERRED): the ticket named as receiver, E1-T8, is an E1 ticket (status review), so nothing left the epic. epic.md defers only E4-T2 pieces and the E7-T13 drill. E1-T8 line 31 requires the real golden set; no E5 ticket mentions the fit. Correct verdict: NOT MET (known, blocked on E5-T3). Softer reading: epic.md's own words do not say "real set", which would make it MET on the demo set; neither reading gives DEFERRED. test_fit_gate.py:49 uses invented scores; the committed demo thresholds are what :196 checks.
- 11 CONFIRMED: tests/unit/test_answer_cache_key.py:47-52 (11 fields, each changes the key); ADR-048 fields all present.
- 12 CONFIRMED (DEFERRED by epic.md), but the receiver does not really accept it: E4-T2 lines 29-32 have no rebuild criterion (line 31 is a no-op second run; "embeds only cache misses" is only in the summary, line 15). test_generations.py:317-351 writes the rows itself. Add a criterion to E4-T2, or the deferral has no proof point. No finding lists this gap.

## Exit criteria against the table
No criterion of epic.md is missing. 3k is extra (from arch). Made easier: 10b (label above) and, openly stated, 6 (schema only) and 12 (no receiving criterion).

## Findings
1. CONFIRMED: test_generations.py:300; rollback at src/retrieval/generations.py:176-180 uses the same lock and pointer UPDATE as activate; E7-T13 line 27 asks for flip and rollback in the report only.
2. CONFIRMED: run.log cases f1-f3, b, c, d and chain.py support each bullet. src/cache/answer_cache.py:116-130 (put has no degraded input); src/retrieval/retriever.py:109,:129 (generation not returned); interfaces.py Passage has no document id; E2-T4 line 21 says `list[Passage]` and parent expansion. The script supplies the caller order itself, so these are rules for E2-T4, not E1 defects.
3. CONFIRMED: E4-T2 line 24 says "as built in E1-T2"; no publish or range-merge code in src, migrations or scripts, and E1-T2 has no "range merge"; E4-T2 lines 29-32 have no changed-version criterion.
4. CONFIRMED: E7-T13 lines 21, 23; E1-T10 line 27; no "drill" in backend/src, scripts or Makefile.
5. CONFIRMED (reading only): src/entrypoint.py:42-47 redacts the password only, :71-80 logs str(exc); migrations/versions/0003_roles_rls.py:263-287 puts the SCRAM verifier in the statement (line 278). src/observability/logging.py:42-47. src/config.py:163 and the URL validator at :234 omits langfuse_host. src/main.py:144,:158,:184.
6. CONFIRMED: tests/unit/test_retrieval_static.py:15-33: regex needs from/join directly before chunks in one string constant, predicates counted as substrings, only src/retrieval scanned.
7. CONFIRMED: src/cache/answer_cache.py:38-42, :154-156 key by id only; run.log case h.

## Corrections to make in epic-review.md
1. Row 10b: DEFERRED -> NOT MET (known, waits E5-T3); result line becomes MET 21, DEFERRED 3, NOT MET 2; drop "1 (9b)" wording and the "Changed from part B" reason for 10b.
2. Row 12 / findings: add "E4-T2 needs a rebuild-embeds-only-misses criterion".

## Second check (corrected epic-review.md)

Result: **CONFIRMED**. 26 rows: MET 21, DEFERRED 3 (3k, 7b, 12), NOT MET 2 (9b, 10b). This replaces the "NOT CONFIRMED" above, which was about the first version.

- R HEAD still 9fa323360e5ee5e3811839ef6cc6aa8b35f53c16, clean.
- Rows: compared with the first version as read in this session (no saved diff). Changes are only 10b (verdict and limits), 12 (limits), and the finding numbers in rows 4 (now 7) and 6 (now 4), which point to the right findings.
- Finding 2 TRUE: E1-T8 criterion 3 asks for the real golden set; a search of E5 finds no ticket that fits the gate on it. E5-T10 only depends on E1-T8; E5-T11 line 20 asks for committed thresholds after a rerank-model change, not a fit on the real set. E1-T8 is status review, issue #409 by its frontmatter (GitHub state not checked).
- Finding 4 TRUE: E4-T2 line 24 says "as built in E1-T2" with no such code; lines 30-33 test neither a changed second version nor a rebuild that embeds only misses (line 31 is a second run on identical bytes).
- Findings 3 and 5-8 carry the text confirmed before as 2 and 4-7.
- Left to do: nothing required. The "Confirmation" section describes the first check only; it can add this second result.
