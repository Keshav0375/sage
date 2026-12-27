# Split content, part B: E5 and E8 (planner, 2026-12-27)
All keys are FINAL keys. "Old text" = the main ticket file before this step. Old criteria are counted from 1, top to bottom.
Rule: move text word for word. Change only what this file names. Item lists are renumbered from 1 in each part; a reference to "item N" inside the ticket follows the new number.
Common for all pairs: `updated: "2026-12-27"`, `issue`, `branch`, `pr`, `status`, `key`, `epic`, `repo` and the file name stay. `arch_refs` below are given by anchor; keep the full string from the old list.

## A. Pairs

### A1. E5-T10 (main) and E5-T11 (new)
| | E5-T10 | E5-T11 |
|---|---|---|
| title | Run the retrieval ladder A0-A3 with paired stats | Add the per-tenant exact-scan check, the C3 run and the C5 arm |
| summary | as today | `eval run --suite ladder` also compares each firm's recall with an exact scan (C1), counts real quotes that do not support the sentence (C3) and has one exploratory arm with one extra retrieval after a gate refusal (C5). |
| text | all, except the block "RAG checks C1, C3 and C5" with its 3 items | that block, plus one line for each: the spend rule is the one of E5-T10 (`budget_usd`, spend file); the harness, the exploratory guard and the summary are those of E5-T10 |
| out of scope | the C4 arm (text search by language), the gate verdict (E7-T19), answer/judge metrics (full suite), C1, C3 and C5 (E5-T11) | a fix for a miss (this ticket measures), a new threshold or gate change, answer/judge metrics other than the C3 count |
| criteria | old 1 to 12 (heading "Part 1" removed) | old 13 to 18 (heading "Part 2" removed) |
| depends_on | as today | as today (stub) |
| arch_refs removed | adr-076 | 1312, adr-061 |
| size | M | M |

### A2. E8-T9 (main) and E8-T10 (new)
| | E8-T9 | E8-T10 |
|---|---|---|
| title | Create the prod AWS account stack, roles and image repos | Add the prod destroy guard and drift check |
| summary | Keshav has a separate paid AWS account with Terraform state, deploy roles and image repos. | No demo destroy tool can act in the prod account, and a drift run shows each difference between prod and the code. |
| text | For/Why line; Manual steps; Build 1 to 5 (with the explicit IAM Deny of item 4: the role never exists without it); Failure | For/Why line (the 14.4.1 quote on `env-down`, `sweep` and the reapers, and ADR-059 "without destroy tools"); Build 6 and 7 |
| failure | as today | a wrong account id stops the workflow before any AWS write; a difference makes the drift job red and changes nothing |
| out of scope | as today, plus the account id guard and the drift check (E8-T10) | the account, roles, IAM Deny and image repos (E8-T9); fixing a difference |
| criteria | old 1, 2, 3, 4, 5; old 8 first half (`aws freetier get-account-plan-state` shows a paid plan; output in the PR) | old 6, 7; old 8 second half (`env-down` dispatched with prod credentials stops at the guard; output in the PR) |
| depends_on | E7-T3 (E7-T4 and E7-T16 were only for the drift and the guard) | E8-T9, E7-T4, E7-T16 |
| arch_refs | 1441, 144, 145a, 153, 154, 83, 162, 164, adr-059, adr-077, adr-073 | 1441, 145a, 146, 147, 162, adr-059, adr-077 |
| size | M | S |
In E8-T9 item 2, `events.amazonaws.com` `sns:Publish` is for E8-T13 (was E8-T16).

### A3. E8-T12 (main) and E8-T13 (new)
| | E8-T12 | E8-T13 |
|---|---|---|
| title | Terraform prod core: network, RDS Multi-AZ and Valkey | Terraform prod core: secrets, roles, jobs and the schema-check schedule |
| summary | The `core` stack with `profile=prod` creates the prod network, a Multi-AZ database with backups and a replicated Valkey. | The prod `core` stack has the secrets and the task roles, and the `jobs` stack has the erasure jobs and a daily `schema-check` that reports a failure. |
| text | For/Why line; `load_step` table; Build 1, 2, 3, 5; Failure; the re-plan trigger | For line, Why (08 8.4 and 14.8.2 as cited in the old text, no new quote); Build 4, 6, 7; the block "Daily schema check" of E8-T16 with its run role (item 6) |
| changes | item 1: the ALBs are those of E7-T10. Item 2 and 3: the RDS master password and the Valkey password are sensitive inputs and never `random_password`; E8-T13 writes them to SSM and tests it | item 6 last sentence: the schedule is in this ticket. Schedule: `jobs schema-check` (E7-T15), SNS topic of E8-T9 |
| failure | as today | a failed daily `schema-check` changes nothing and sends one message to the SNS topic |
| out of scope | the secrets, roles, jobs and schedule (E8-T13), the services (E8-T15), alias records, HTTPS listeners and the workflow that applies this (E8-T14) | the database and Valkey (E8-T12), the services (E8-T15), the workflow that applies `core` (E8-T14), restore grants and the drill (E8-T23) |
| criteria | old 1, 2, 3 (without "and `VALKEY_URL` is a SecureString"), 4, 5 | old 6 (plus "`VALKEY_URL` is a SecureString"), 7, 8, and `test_schema_check_schedule` of E8-T16 |
| last line | The real apply checks run in E8-T14. | The real apply checks of `core` run in E8-T14. E8-T18 applies `jobs` for the first time; the real failure message is checked in E8-T21. |
| depends_on | E7-T6, E7-T10, E8-T9 | E7-T7, E7-T9, E7-T15, E8-T12 |
| arch_refs | 1441, 144, prod-topology, database-size-and-connections, backup-restore-and-tombstone-replay, 1482, 83, 413, adr-058, adr-059, adr-065 | 1441, 144, 145a (string in E8-T9), 162 (string in E8-T16), backup-restore-and-tombstone-replay, 83, 84, 163, adr-059, adr-065 |
| size | M | M |

E8-T16 loses the block "Daily schema check" and its last-but-one criterion (`test_schema_check_schedule`). Its depends_on becomes E8-T3, E8-T4, E8-T5, E8-T12, E8-T15: E7-T15 and E8-T13 were only for the schedule; the RDS and Valkey ids come from E8-T12.

### A4. E8-T20 (main) and E8-T21 (new)
| | E8-T20 | E8-T21 |
|---|---|---|
| title | Add the ops-prod workflow with tenant, user and ingest jobs | Run the first prod deploy from a runbook |
| summary | An approved `ops-prod` run creates prod tenants and users and loads the public corpus. | The first prod deploy follows a written runbook, passes its smoke check and writes the baseline manifest. |
| text | For/Why line; Build 1 to 7; Failure, first sentence | For line; Why: 14.4.1, the order of the first deploy; block "First prod deploy" (steps 2 to 4; step 1 = E8-T14); Failure, second sentence. The jobs and the workflow of step 3 are E8-T20 |
| out of scope | the first real run (E8-T21), `restore` (E8-T23), the job behind `index-flip` (E7-T24) | the cutover (E8-T22), `restore` (E8-T23), the workflows (E8-T14, E8-T18, E8-T20) |
| criteria | old 1 to 8 | old 9 to 14 |
| depends_on | as today | E8-T20 |
| arch_refs | as today | 1441, 145, 145a, 156, adr-077 |
| size | M | M |
In E8-T20 item 6, "if E7-T9 and E8-T12 did not" becomes "if E7-T9 and E8-T13 did not".

### A5. E8-T25 (main) and E8-T26 (new)
| | E8-T25 | E8-T26 |
|---|---|---|
| title | Load test prod with a stub OpenAI (launch gate) | Run the rollback drill (launch gate) |
| summary | Each load step is proven at 1.5x its peak, with failures, before real users get it. | A rollback drill brings `api`, `worker`, `kong` and the SPA back to the last good version in the written time, before real users get the product. |
| text | For/Why line; Build 1 to 8; pass thresholds; when to run | For line; Why: 15.6, "a rollback drill is part of the prod launch gate"; Build 9, with its quote replaced by plain text: this ticket decides the objects and the pass rule |
| failure | - | an object that does not come back in time fails the gate: no launch; the fix is a new ticket and the drill runs again |
| out of scope | tuning work after a fail (new tickets), the rollback drill (E8-T26), the restore drill (E8-T23) | the load test (E8-T25), the restore drill (E8-T23) |
| criteria | old 1 to 9 | old 10 |
| depends_on | as today | as today (stub) |
| arch_refs removed | 155, adr-074 | 1481, 70, 83, 86 |
| size | M | S |
`docs/runbooks/launch-gate.md`: E8-T25 creates it, E8-T26 adds the drill.

## B. Changed mentions in other files
| File | Where | Old | New |
|---|---|---|---|
| E5 epic.md | Scope | E5-T3, E5-T10, E7-T19 spend on | E5-T3, E5-T10, E5-T11, E7-T19 spend on |
| E5 epic.md | Scope, v3.3 | E5-T10 adds the per-tenant recall check | E5-T11 adds the per-tenant recall check |
| E5-T2 | unsupported-quote class | E5-T10 fills it | E5-T11 fills it |
| E8 epic.md | list, E8-T9 | prod account stack and blocked destroy tools | prod account stack, roles and image repos |
| E8 epic.md | list, E8-T12 | prod data: RDS ... | prod network and data: RDS ... |
| E8-T8 | api task role needs read on `erasure/replay-done/` | (role: E8-T12 | (role: E8-T13 |
| E8-T8 | Out of scope | task definition and roles are E8-T12 | task definition and roles are E8-T13 |
| E8-T14 | depends_on | E7-T12, E8-T11, E8-T13 | E7-T12, E8-T10, E8-T11, E8-T13 (reads `infra/accounts.json`) |
| E8-T14 | Build 1 | (write-only, E8-T12) | (write-only, E8-T13) |
| E8-T14 | Build 2 | default fixed 404 of E7-T11 | default fixed 404 of E7-T10 |
| E8-T14 | demo criterion | plan tests of E7-T11 and E7-T12 | plan tests of E7-T10 and E7-T12 |
| E8-T15 | Build 1 | `core` outputs (E8-T12, E8-T14) | `core` outputs (E8-T12, E8-T13, E8-T14) |
| E8-T15 | last line | E8-T20 | E8-T21 |
| E8-T16 | last line | E8-T20 | E8-T21 |
| E8-T18 | Build 5 | in the smoke hook of `_deploy` (15.6) | in the smoke check step of `_deploy` (15.6, E7-T22) |
| E8-T18 | Build 5 | (made by E8-T20) | (job: E8-T20; first real run: E8-T21) |
| E8-T18 | Out of scope | tenants and users (E8-T20) | tenants and users (E8-T20), the first full deploy (E8-T21) |
| E8-T18 | Out of scope | forced bad image test (E7-T21, demo) | forced bad image test (E7-T22, demo) |
| E8-T18 | Out of scope | the rollback drill (E8-T25) | the rollback drill (E8-T26) |
| E8-T22 | Build 5 | baseline deploy of E8-T20 | baseline deploy of E8-T21 |
| E8-T23 | depends_on | E8-T8, E8-T12, E8-T15, E8-T21 | E8-T8, E8-T12, E8-T13, E8-T15, E8-T21 (runs `erase` and `erasure-replay`) |

Checked and correct as they are: E5-T3 and E5-T8 (E5-T10); E8-T11, E8-T17, E8-T19 (E8-T9: account, repos, signing, scan right); E8-T15 and E8-T16 (E8-T9: bucket, SNS topic); E8-T23 (E8-T9: IAM Deny; E8-T20: workflow and `fixture`; E8-T12: backups); E8-T15 (E8-T25: `open_streams` target; E7-T11: the demo `app` stack); E8-T2, E8-T3, E8-T7 (E7-T11); E8-T6 (E7-T13); E8-T17, E8-T18 other lines (E7-T21); E8-T24 (E8-T13).

## C. For the planner of arch/ and the other epics
- arch 16.3 (line 70): the prod secrets are E8-T13, item 1 (was "E8-T12 item 4").
- arch 15.6 (line 71): the drill objects and the pass rule are E8-T26.
- depends_on that differ from split-map.md: E8-T9, E8-T10, E8-T13, E8-T14, E8-T16, E8-T23. Sizes: E8-T10 and E8-T26 are S.
