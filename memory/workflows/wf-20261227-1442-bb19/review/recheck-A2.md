FAIL

# Recheck A2: E4, E5, E6 and arch 08 8.8

Counts: 18 accepted findings: 17 closed, 0 open, 1 wrong. New defects: 1 fix, 4 nit. I did not write these tickets.
Paths are relative to `context/finadvisor/`. E4/ = `epic/E4-data-platform/tickets/`, E5/ = `epic/E5-evaluation-llmops/tickets/`, E6/ = `epic/E6-safety/tickets/`.

## Accepted findings

| # | source and finding | verdict | file:line now |
|---|---|---|---|
| 1 | E4-E6 blocker + ruling: six licence classes, same names in E6-T7, E3-T9, E4-T2/4/5/6/10, arch 8.8; new strings identical | closed | E6/E6-T7:24,36; `epic/E3-spa/tickets/E3-T9`:32; E4/E4-T10:21; E4-T6:21; E4-T2:26; E4-T4:21; E4-T5:21; arch/deep-dive/08-security-and-privacy.md:167 |
| 2 | E5-T1 depends on E2-T2, E3-T1; adds side `eval-smoke` | closed | E5/E5-T1:8,29 |
| 3 | E4-T9 depends on E2-T2 | closed | E4/E4-T9:8 |
| 4 | E4-T9 quarantine row of a failing gold test, with `app.tenant_id` (columns match migration 0002) | closed | E4/E4-T9:31 |
| 5 | E5-T12 injected `unit_budget_ok()`; agrees with E8-T5 (:25, :41, depends on E5-T12) | closed | E5/E5-T12:22,35 |
| 6 | E5-T12 thumbs score, depends on E2-T17. The arch gives the api the Langfuse SDK and keys (14 line 76; E7-T11:30) | closed | E5/E5-T12:8,21 |
| 7 | E5-T13 restamp `eval/replay/` | closed | E5/E5-T13:25 |
| 8 | E6-T2 depends on E5-T1, E5-T13 (no cycle) | closed | E6/E6-T2:8 |
| 9 | E6-T4 one Presidio engine in the process pool (test name: nit N1) | closed | E6/E6-T4:22,31,37 |
| 10 | E6-T5 `scan_diff_count` column | closed | E6/E6-T5:22 |
| 11 | E5 epic exit criterion needs no live run | **wrong** | `epic/E5-evaluation-llmops/epic.md`:38 |
| 12 | E5-T10 says who builds `context_prefix` | closed | E5/E5-T10:19 |
| 13 | E6-T1 depends on E2-T10; merge-order sentence removed (none left elsewhere) | closed | E6/E6-T1:8,48 |
| 14 | E4-T10 integration list; E4-T2 depends on E2-T8 | closed | E4/E4-T10:33; E4-T2:8 |
| 15 | E3 row: seed sets `llm_egress_ack` | closed | E4/E4-T10:21,40 |
| 16 | E3 row: fixed firm ids and `idp_sub` (applied as ruled; the ruled text has a gap, see F1) | closed | E4/E4-T10:21,39 |
| 17 | E9 ruling: seed command `python -m src.seed` | closed | E4/E4-T10:21 |
| 18 | E9 ruling: "Live run" pointers | closed | E4/E4-T10:27; E4-T7:34; E6/E6-T5:27 |

### Row 11: why wrong (severity fix)
The new line says the report writer writes to git and that the E5-T2 tests prove it. E5-T2 has no git writer and no git test: its writers are the Markdown job summary, S3 and Langfuse (E5-T2, "Writers:" line). The report is committed to git by `report.yml` of E7-T19 (:25) and checked live by E9-T4 AC3 (:49).
- File: `epic/E5-evaluation-llmops/epic.md:38`
- Old: `- The report writer writes the versioned report to git, moto S3 and a stub Langfuse (E5-T2 tests). A full run on a live environment is E9-T4.`
- New: `- The report writer writes the Markdown job summary and the versioned report to moto S3 and a stub Langfuse (E5-T2 tests). A full run on a live environment, with the report committed in git, is E9-T4.`

## New defects

### F1 (fix): a second seed cannot find a user after the Cognito `sub` is stored
- File: E4/E4-T10:21 (and criterion :39).
- Evidence: `FinAdvisor/backend/migrations/versions/0002_v3_schema.py:50-58`: `users` has only `PRIMARY KEY (tenant_id, id)` and `UNIQUE (tenant_id, idp_sub)`. E7-T15:23 replaces `idp_sub` with the Cognito `sub`. The ticket gives no fixed user id, so a second seed that looks up by `idp_sub` inserts 9 more users.
- Old: `has `idp_sub` `seed-firm-<n>-user-<m>` (ASSUMPTION). The seed writes `idp_sub` only when it inserts the row`
- New: `has `idp_sub` `seed-firm-<n>-user-<m>` (ASSUMPTION) and the fixed id `00000000-0000-7000-8000-000000000<1nm>` (for example `...000000000123` for firm 2, user 3; ASSUMPTION). The seed upserts a user on `(tenant_id, id)`. The seed writes `idp_sub` only when it inserts the row`
- Criterion :39, old: `and a second seed does not overwrite a changed `idp_sub``
- New: `and a second seed does not overwrite a changed `idp_sub` and leaves 9 users`

### N1 (nit): E6-T4 criterion and test name still speak of a shared engine
- File: E6/E6-T4:37. With `PRESIDIO_POOL_SIZE` above 1 there are several engines; the criterion now tests one pool.
- Old: `Given the shared engine, then` -> New: `Given `guard_in` and `guard_out`, then` (and delete the second "`guard_in` and `guard_out`": `they submit to one pool`)
- Old: `test_pii_out.py::test_shared_engine` -> New: `test_pii_out.py::test_one_presidio_pool`

### N2 (nit): arch 8.8 calls the firm documents part of the public corpus, and places the new wording in v2
- File: `arch/deep-dive/08-security-and-privacy.md:167`.
- Old: `Classes in the public corpus (D10):` -> New: `Licence classes (D10):`
- Old: `(wording in the v2 text, ADR-026;` -> New: `(wording of the first four is in the v2 text, ADR-026;`

### N3 (nit): no criterion checks the stored `licence_class` of the firm documents
The blocker was that they had none. `test_three_docs_per_firm` checks "marked synthetic" on the files, not the column.
- File: E4/E4-T10:45.
- Old: `and a second run writes no new row (` -> New: `every one of those documents has `licence_class` `synthetic`, and a second run writes no new row (`

### N4 (nit): the new "best-effort" Langfuse send of the feedback route has no failure test
- File: E5/E5-T12:43.
- Old: `the judge score and the thumbs score are both sent to Langfuse` -> New: `the judge score and the thumbs score are both sent to Langfuse; with a stub that raises, the feedback route still returns 204`

## Old defects seen (not made by the corrections)
- `footer_for` (E6-T7:24) says `us_gov` is "unofficial compilation, not an authentic legal text"; `licence.ts` (E3-T9:32) says "Unofficial compilation, not authentic." E6-T7 gives no literal string for the other three old classes.
- `depends_on` in the E4, E5 and E6 `epic.md` files does not list every epic their tickets depend on (E2, E3, E5).
- E6 `epic.md`:18-19 still says "(slice 1)"; E6-T2 now formally waits for E5-T13, which waits for the calibration work by hand. Number order already put E5 first.

## Checked by script
Every `depends_on` of E4 to E6 exists and has a lower number. No unbalanced code fence in the three epics' files (no hit from the fence, backtick and bracket check).

## Not checked
- E2, E3 (except `licence.ts` and the mock login lines), E7 to E9 files (only the lines quoted above), arch 17.
- `check_plan.py`, `links.py`, GitHub issues, plan.md, README.md, ticket-renumber.md.
- No tests run, no web.
