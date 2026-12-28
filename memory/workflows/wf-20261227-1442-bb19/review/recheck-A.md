FAIL

# Recheck A: E2 to E6, arch 08 8.8, arch 17 17.13

Accepted findings: 54. Closed 53, open 0, wrong 1. New defects: 2 fix, 5 nit. No blocker.
Checkers (researcher:skeptic, sonnet): `a00bbaa5ace013108` (E2, E3, arch 17; report `recheck-A1.md`), `a407618e29a581013` (E4, E5, E6, arch 08; report `recheck-A2.md`).
The reviewer scope read the text behind W1, N1 and most of F1 again and agrees with all three. For F1 it did not open the migration `0002_v3_schema.py`; that part is from checker 2.
For PASS: correct W1, N1 and F1. The nits can go in the same round.

## To correct (exact text)

Paths are relative to `context/finadvisor/`.

### W1 (wrong, fix) `epic/E5-evaluation-llmops/epic.md:38`
E5-T2 has no git writer (its line 22: job summary, S3, Langfuse). The git commit is E7-T19, checked live in E9-T4.
- Old: `- The report writer writes the versioned report to git, moto S3 and a stub Langfuse (E5-T2 tests). A full run on a live environment is E9-T4.`
- New: `- The report writer writes the Markdown job summary and the versioned report to moto S3 and a stub Langfuse (E5-T2 tests). A full run on a live environment, with the report committed in git, is E9-T4.`

### N1 (new, fix) E3-T12:32, a fixed 9100 publish on `api` stops the second compose project
`FinAdvisor/tests/compose/check_compose.sh:119-128` starts a second project while the first is up and changes only `*_HOST_PORT` values. Both `api` services would bind `127.0.0.1:9100`, so the second fails, also without the profile. The port stays 9100; only the place of the publish changes. This changes the text of ruling E3.1, so **the boss decides**.
- `epic/E3-spa/tickets/E3-T12-frontend-container-and-compose.md:32`
  - Old: ``The `api` service publishes `127.0.0.1:9100:9100`; nothing listens there without the profile.``
  - New: ``Only the override file `docker-compose.local-auth.yml` adds the publish `127.0.0.1:9100:9100` to the `api` service (`docker-compose.yml` does not have it). Every `local-auth` run uses `-f docker-compose.yml -f docker-compose.local-auth.yml --profile local-auth`, so two stacks without the profile still run side by side (`tests/compose/check_compose.sh`).``
- `arch/deep-dive/17-frontend.md:237`
  - Old: ``listens on port 9100, which `api` publishes on `127.0.0.1`.``
  - New: ``listens on port 9100, which the override file `docker-compose.local-auth.yml` publishes on `127.0.0.1` for the `api` container.``
- `epic/E9-end-to-end-demo/tickets/E9-T1-full-stack-local-run.md:29`
  - Old: ``Start the stack with the `local-auth` profile of E3-T12.``
  - New: ``Start the stack with the `local-auth` profile of E3-T12 (`-f docker-compose.yml -f docker-compose.local-auth.yml --profile local-auth`).``

### F1 (new, fix) E4-T10:21 and :39, a second seed adds users again after E7-T15
E7-T15 replaces `idp_sub` with the Cognito `sub`. `users` is unique only on `(tenant_id, id)` and `(tenant_id, idp_sub)` (`0002_v3_schema.py:50-58`), and the ticket gives no fixed user id. A seed that finds users by `idp_sub` then inserts 9 more.
- Line 21, old: ``has `idp_sub` `seed-firm-<n>-user-<m>` (ASSUMPTION). The seed writes `idp_sub` only when it inserts the row``
- Line 21, new: ``has `idp_sub` `seed-firm-<n>-user-<m>` (ASSUMPTION) and the fixed id `00000000-0000-7000-8000-000000000<1nm>` (for example `...000000000123` for firm 2, user 3; ASSUMPTION). The seed upserts a user on `(tenant_id, id)`. The seed writes `idp_sub` only when it inserts the row``
- Line 39, old: ``and a second seed does not overwrite a changed `idp_sub` ``
- Line 39, new: ``and a second seed does not overwrite a changed `idp_sub` and leaves 9 users``

### Nits (new)
| id | file:line | old text | new text |
|---|---|---|---|
| N2 | E3-T2:67, the new CORS rule has no named test | `::test_drop_then_resume_from_last_event_id` and `::test_mock_login_token_verifies_with_jwks` pass | `::test_drop_then_resume_from_last_event_id`, `::test_mock_login_token_verifies_with_jwks` and `::test_token_and_revoke_answer_cors` pass |
| N3 | E6-T4:37, there is now one pool, not one engine | `Given the shared engine, then`; `test_pii_out.py::test_shared_engine` | ``Given `guard_in` and `guard_out`, then`` (and delete the second "`guard_in` and `guard_out`": `they submit to one pool`); `test_pii_out.py::test_one_presidio_pool` |
| N4 | arch 08:167, firm documents are not public corpus | `Classes in the public corpus (D10):`; `(wording in the v2 text, ADR-026;` | `Licence classes (D10):`; `(wording of the first four is in the v2 text, ADR-026;` |
| N5 | E4-T10:45, the stored class is not checked | `and a second run writes no new row (` | ``every one of those documents has `licence_class` `synthetic`, and a second run writes no new row (`` |
| N6 | E5-T12:43, no failure test for the best-effort send | `the judge score and the thumbs score are both sent to Langfuse` | `the judge score and the thumbs score are both sent to Langfuse; with a stub that raises, the feedback route still returns 204` |

## Accepted findings, one row each

E2 and E3 rows: `epic/E2-llm-gateway/`, `epic/E3-spa/`.

| # | source | finding | verdict | file:line now |
|---|---|---|---|---|
| 1 | part-E2 | E2-T4 depends on E2-T2 | closed | E2-T4:8 |
| 2 | part-E2 | E2-T10 depends on E2-T2 | closed | E2-T10:8 |
| 3 | part-E2 (a) | ci-kong jobs `kong-config`, `kong-integration` | closed | E2-T4:50 |
| 4 | part-E2 (b) | `test_ci_workflow` checks both jobs | closed | E2-T4:52 |
| 5 | part-E2 (c) | `check_kong.sh` argument `config` or `http` | closed | E2-T4:59 |
| 6 | part-E2 (d) | CI-green list | closed | E2-T4:83 |
| 7 | part-E2 (e) | job `kong-plugin` | closed | E2-T15:50 |
| 8 | part-E2 (f) | `kong-plugin` criterion | closed | E2-T15:74 |
| 9 | part-E2 | unique job names, sentence and criterion | closed | E2-T2:58, :73 |
| 10 | part-E2 | user and assistant rows, stage 7 and criterion | closed | E2-T11:68, :124 |
| 11 | part-E2 | pipeline bullet | closed | E2-T17:57 |
| 12 | part-E2, part-E9 | live run E9-T3 | closed | E2-T13:62 |
| 13 | part-E9 ruling | live run none, alarm E8-T16 | closed | E2-T14:38 |
| 14 | part-E9 ruling | live run none | closed | E2-T16:39 |
| 15 | part-E2 | live run E9-T6, E9-T4 | closed | E2-T17:60 |
| 16 | part-E2, D12 | timings owner E9-T4 | closed | E2 epic.md:92 |
| 17 | part-E2 | exit criteria, GitHub settings | closed | E2 epic.md:74 |
| 18 | part-E2 | kong path rule ASSUMPTION | closed | E2-T4:50 |
| 19 | part-E7a | constant: E7-T3 | closed | E2-T2:45 |
| 20 | ruling E3.1 | mock login on `localhost:9100`, env file, criterion (text as ruled; its effect is N1) | closed | E3-T12:32, :33, :49 |
| 21 | ruling E3.1 | arch 17.13 | closed | 17-frontend.md:237 |
| 22 | part-E3 | `.int.test.tsx` names | closed | E3-T5:37, T6:33, T7:43, T8:32, T9:38, T10:40, T11:45 |
| 23 | part-E3 | 204 routes have no response model | closed | E3-T2:32, :61 |
| 24 | part-E3 | mock login CORS | closed | E3-T2:51 |
| 25 | ruling E3.2 | `MOCK_LOGIN_TENANT_ID`, `MOCK_LOGIN_SUB` | closed | E3-T12:32 |
| 26 | part-E3 | new `Idempotency-Key` after an HTTP error | closed | E3-T7:34, :53 |
| 27 | part-E3 | source maps: E7-T13 | closed | E3-T11:40 |
| 28 | part-E3 | saved query: E8-T3 | closed | E3-T11:40 |
| 29 | part-E3 | `apiFetch` owner E3-T5 | closed | E3-T2:47, :53; E3-T4:44 |
| 30 | part-E3 | "If E3-T2 ..." sentences removed | closed | E3-T5:29, :31 |
| 31 | part-E3 | depends on E3-T9; web-vitals 6.2.3 | closed | E3-T11:8, :33 |
| 32 | part-E3 | `--side frontend`, `/callback` | closed | E3-T1:45, :63 |
| 33 | part-E3 | epic depends on E0, E1, E2 | closed | E3 epic.md:8 |
| 34 | part-E4-E6 ruling | six licence classes in `licence.ts` | closed | E3-T9:32, :51 |
| 35 | Update 19:25, 2 | `E2E_QUESTION` | closed | E3-T13:29 |
| 36 | part-E9 ruling | live run none | closed | E3-T11:41 |
| 37 | part-E4-E6 blocker, ruling | six licence classes, the same names and new strings in all files | closed | E6-T7:24, :36; E3-T9:32; E4-T10:21; E4-T6:21; E4-T2:26; E4-T4:21; E4-T5:21; arch 08:167 |
| 38 | part-E4-E6 | E5-T1 depends on E2-T2, E3-T1; side `eval-smoke` | closed | E5-T1:8, :29 |
| 39 | part-E4-E6 | E4-T9 depends on E2-T2 | closed | E4-T9:8 |
| 40 | part-E4-E6 | quarantine row with `app.tenant_id` | closed | E4-T9:31 |
| 41 | part-E4-E6 | injected `unit_budget_ok()`, agrees with E8-T5 | closed | E5-T12:22, :35 |
| 42 | part-E4-E6 | thumbs score, depends on E2-T17 | closed | E5-T12:8, :21 |
| 43 | part-E4-E6 | restamp `eval/replay/` | closed | E5-T13:25 |
| 44 | part-E4-E6 | E6-T2 depends on E5-T1, E5-T13 | closed | E6-T2:8 |
| 45 | part-E4-E6 | one Presidio engine in the process pool | closed | E6-T4:22, :31, :37 |
| 46 | part-E4-E6 | `scan_diff_count` column | closed | E6-T5:22 |
| 47 | part-E4-E6 | E5 exit criterion needs no live run | **wrong** (W1) | E5 epic.md:38 |
| 48 | part-E4-E6 | who builds `context_prefix` | closed | E5-T10:19 |
| 49 | part-E4-E6 | E6-T1 depends on E2-T10 | closed | E6-T1:8, :48 |
| 50 | part-E4-E6 | integration list; E4-T2 depends on E2-T8 | closed | E4-T10:33; E4-T2:8 |
| 51 | part-E3 blocker | seed sets `llm_egress_ack` | closed | E4-T10:21, :40 |
| 52 | part-E3, ruling E3.2 | fixed firm ids and `idp_sub` (text as ruled; its gap is F1) | closed | E4-T10:21, :39 |
| 53 | Update 19:25, 2 | seed command `python -m src.seed` | closed | E4-T10:21 |
| 54 | part-E9 ruling | "Live run" pointers | closed | E4-T10:27; E4-T7:34; E6-T5:27 |

## Open points of the writers
- The arch gives the api the Langfuse client and keys (arch 14:76, E7-T11:30): no defect.
- `unit_budget_ok()` agrees in E5-T12 and E8-T5: no defect.
- `test_shared_engine`: N3.

## Old defects, not made by the corrections (not counted)
- E2-T17:36 wants a question before its answer, but both rows of a turn can get the same `created_at`; no tie-break is stated. E2-T11 reads "the last 4 turns" before E2-T17 adds `messages.created_at`.
- E6-T7:24 and E3-T9:32 have different wording for `us_gov`; E6-T7 gives no literal string for the other three old classes.
- `depends_on` of the E4, E5 and E6 `epic.md` files does not list every epic that their tickets depend on.
- E6 `epic.md:18-19` still says "(slice 1)", but E6-T2 now waits for E5-T13.

## Not checked
- Nothing was run: no compose, no tests, no `check_plan.py`, no `links.py`. N1 comes from the script text.
- Files of E7 to E9 (only the quoted lines), `plan.md`, `epic/README.md`, `ticket-renumber.md`, GitHub issues.
- Whether a later deploy or env workflow repeats a job name and breaks `test_job_names_unique`.
