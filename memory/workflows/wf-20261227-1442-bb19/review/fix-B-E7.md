# Fix log, writer E7

| report:row or line | severity | file | applied / not applied | what changed, or the reason |
|---|---|---|---|---|
| 7a:E7-T5:47 | blocker | E7-T5 | applied | no-Kafka grep excludes tests/infra/test_workflows.py |
| 7a:E7-T4:26 (ruling E7-2) | blocker | E7-T4 | applied | import bullet, mocked-test criterion, next criterion replaced; marked ASSUMPTION |
| 7a:E7-T4:26 (16.4 step 15) | blocker | arch 16 | applied | "imports the rules" -> "takes over the rules" |
| 7a:E7-T3:26 + 7b ruling | fix | E7-T3 | applied | environment: demo rule, test name, sub condition in test_oidc_roles |
| 7a:E7-T12:43 | fix | E7-T12 | applied | item 7 reads security-headers.json; depends_on +E3-T12 |
| 7a:E7-T5:31 | fix | E7-T5 | applied | workflows job installs pytest and pinned Terraform |
| 7a:E7-T3:8 | fix | E7-T3 | applied | depends_on +E2-T2 |
| 7a:E7-T5:8 | nit | E7-T5 | applied | depends_on +E2-T4 |
| 7a:E7-T6:8 | nit | E7-T6 | applied | depends_on +E4-T9 |
| 7a:E7-T8:8 | nit | E7-T8 | applied | depends_on +E2-T15 |
| 7a:E7-T9:8 | nit | E7-T9 | applied | depends_on +E4-T2, E2-T10 |
| 7a:E7-T11:8 | nit | E7-T11 | applied | depends_on +E4-T7 |
| 7a:E7-T5:23 | nit | E7-T5 | applied | two files added to the starting point |
| 7a:E2-T2:45 | nit | E2-T2 | not applied | E2 writer file (ruling E8-3) |
| 7a:E7-T9:72 | nit | E7-T9 | applied | "(output in the PR)" |
| 7a:E7-T12:67 | nit | E7-T12 | applied | criterion deleted; "Unit: none. Terraform only." |
| 7a:E7-T12:31 (ruling E7-1) | nit | E7-T12 | applied | fallback sends the headers; test test_api_sends_security_headers in item 6 and the callback criterion |
| 7b:E7-T15:22/36/38 | blocker | E7-T15 | applied | six manifest values, two parts |
| 7b:E7-T14:30 + ruling E7-3 | fix | E7-T14 | applied | job register; register, report-env, write-manifest declare environment: demo |
| 7b:E7-T14:34 (+E7-T23:22) | fix | E7-T14 | applied | job report-env; no change in E7-T23 asked |
| 7b:E7-T14:48 (ruling) | fix | E7-T14 | applied | merged order sentence |
| 7b:E7-T13:30 | fix | E7-T13 | applied | inputs sha and zip_only; criterion |
| 7b:E7-T22:27 | fix | E7-T22 | applied | two rollback rules and new criterion |
| 7b:E7-T23:35 | fix | E7-T23 | applied | iac job |
| 7b:E7-T23:8 | fix | E7-T23 | applied | depends_on +E2-T15 |
| 7b:E7-T25:8 | nit | E7-T25 | applied | depends_on +E7-T9, E7-T11 |
| 7b:E7-T19:59 | nit | E7-T19 | applied | eval-run needs write-manifest |
| 7b:E7-T17:31 | nit | E7-T17 | applied | sweep.yml input and triggers |
| 7b:epic.md:66 | nit | E7 epic.md | applied | "called; by hand" |
| 7b:E7-T21:40 | nit | E7-T21 | applied | Unit line |
| 7b:E7-T23:3 | nit | E7-T23 | applied | title without 80- |
| 7b:epic.md:44 | nit | E7 epic.md | applied | out of scope wording |
| 7b:note on arch 16.3 (ruling E7-4) | nit | arch 16 | applied | skip_destroy proof owner E9-T5 (line 67) |
| 7b:note on arch 14.3 (ruling E7-4) | nit | arch 14 | applied | ci-infra row: E7-T3, E7-T5 |
| part-E2:22 | nit | E7-T4 | applied | "step 4" -> "section 3" |
| part-E3:18 (ruling E3-3, E7-5) | fix | E7-T13 | applied | maps left out of zip and stored; test_build_once |
| part-E3:18 (E3-T11 part) | fix | E3-T11 | not applied | not my file |
| part-E8 T10 row (ruling E7-5) | fix | E7-T13 | applied | "E9-T7 fills it" |
| part-E8 T14 row | fix | E7-T12 | applied | "(E8-T14)" added for the WAF rate rule |
| ruling E9-2 | - | arch 14 | replaced in round 2 | see the round 2 row for 1f |
| round 2: part-E9 "New defects", arch 14:117 | fix | arch 14 | applied | row 1f inputs: `manifest`, `scope`; `frontend_sha` (frontend side); round 1 text removed |
| round 2: part-E9 last row, E7-T5:39 | nit | E7-T5 | applied | "Live run: none (tests of this ticket)." |
| round 2: ruling E7-4, arch 14.6 step 3 | consequence | arch 14 | applied | skip_destroy live proof owner E9-T5 (16.3 done in round 1) |

Counts: 40 rows applied (1 round 1 row replaced), 2 not applied (both belong to other writers).

## Open, no row asks for it (not changed)
- arch 16.3 (line 73, "test it in E7-T23") still names E7-T23; E9-T5 AC4 holds that live proof.
- E7-T3 still says "E2-T2 step 4" and "E2-T2 step 2" (the E2 row names only E7-T4).
- E7-T14 still says env-up "ONLY calls other workflows"; register, report-env, write-manifest have own steps.
- E7-T14 and E7-T22 do not say that they pass the new `sha` input to _build.yml.
- E7-T23 title changed: GitHub issue #492 needs the same title (publish step).
