# Split map: today's key to final key (planner, 2026-12-27)
Source: ticket-split.md (binding). "Today" = key on disk before this pass. Keys not listed do not change (E0, E1, E2, E3, E4, E6, E5-T1 to T9, E7-T1 to T5, E8-T1 to T8).
Count: E0 to E4 and E6 as today, E5 13, E7 24, E8 27. Total 130.

## 1. Keys
"main" = the part that keeps the file and the issue; the script maps every mention of a split key to "main" first, and a worker then corrects each mention that means the other part.

| Today | Final | Part | Content |
|---|---|---|---|
| E5-T10 | E5-T10 | a, main | ladder A0 to A3 and exploratory arms |
| - | E5-T11 | b, new | C1 per-tenant exact-scan check, C3 run, C5 arm |
| E5-T11 | E5-T12 | | |
| E5-T12 | E5-T13 | | |
| E7-T6 | E7-T6 | a, main | network, RDS, buckets, Cognito, SSM, cluster |
| - | E7-T7 | b, new | all IAM roles, security groups and log groups of `core` |
| E7-T7 | E7-T8 | | |
| E7-T8 | E7-T9 | | |
| - | E7-T10 | a, new | both ALBs, listeners and rules in `core` |
| E7-T9 | E7-T11 | b, main | the `app` stack with the services |
| E7-T10 | E7-T12 | | |
| E7-T11 | E7-T13 | a, main | the env-up workflows |
| - | E7-T14 | b, new | Cognito demo users and the release manifest |
| E7-T12 | E7-T15 | | |
| E7-T13 | E7-T16 | | |
| E7-T14 | E7-T17 | | |
| E7-T15 | E7-T18 | | |
| E7-T16 | E7-T19 | | |
| E7-T17 | E7-T20 | | |
| E7-T18 | E7-T21 | a, main | `_deploy`, `deploy-demo` and rollback |
| - | E7-T22 | b, new | the smoke check step and the live rollback drill |
| E7-T19 | E7-T23 | | |
| E7-T20 | E7-T24 | | |
| E8-T9 | E8-T9 | a, main | prod account and roles |
| - | E8-T10 | b, new | destroy guard and drift |
| E8-T10 | E8-T11 | | |
| E8-T11 | E8-T12 | a, main | network and data |
| - | E8-T13 | b, new | secrets, roles, jobs and the `schema-check` schedule |
| E8-T12 | E8-T14 | | |
| E8-T13 | E8-T15 | | |
| E8-T14 | E8-T16 | | |
| E8-T15 | E8-T17 | | |
| E8-T16 | E8-T18 | | |
| E8-T17 | E8-T19 | | |
| E8-T18 | E8-T20 | a, main | ops jobs and the `ops-prod` workflow |
| - | E8-T21 | b, new | the first prod deploy (runbook and real run) |
| E8-T19 | E8-T22 | | |
| E8-T20 | E8-T23 | | |
| E8-T21 | E8-T24 | | |
| E8-T22 | E8-T25 | a, main | load test |
| - | E8-T26 | b, new | rollback drill (launch gate) |
| E8-T23 | E8-T27 | | |

## 2. depends_on that a split changes (final keys)
Other tickets: today's list with mapped keys. The text of the ticket wins: when it needs something else, change the list and say so. Never a higher number.

| Final key | depends_on |
|---|---|
| E5-T11 | E5-T10, plus what C1, C3 and C5 need from today's list of E5-T10 |
| E5-T13 | today's list mapped, plus E5-T12 (the `COPY prompts/` edit) |
| E7-T7 | E7-T6 |
| E7-T9 | E7-T7, E7-T8 |
| E7-T10 | E7-T7 |
| E7-T11 | E7-T8, E7-T10, E2-T14 |
| E7-T12 | E7-T1, E7-T10 |
| E7-T13 | E7-T9, E7-T11, E7-T12, E4-T10 |
| E7-T14 | E7-T13 |
| E7-T15 | E7-T7, E7-T9, E7-T13 |
| E7-T18 | today's list mapped, plus E7-T14 (demo login) |
| E7-T21 | E7-T13, E7-T14, E7-T15, E7-T16, E7-T18, E7-T19 |
| E7-T22 | E7-T21 |
| E7-T23 | E4-T9, E1-T3, E7-T7, E4-T7 |
| E8-T2 | E8-T1, E7-T11 |
| E8-T3 | E7-T17, E7-T11 |
| E8-T10 | E8-T9 and E7-T4 |
| E8-T11 | E8-T9 |
| E8-T12 | E7-T6, E7-T10, E8-T9 |
| E8-T13 | E7-T7, E7-T9, E8-T12 |
| E8-T14 | E7-T12, E8-T11, E8-T13 |
| E8-T15 | E7-T8, E7-T11, E8-T3, E8-T13, E8-T14 |
| E8-T16 | E7-T15, E8-T3, E8-T4, E8-T5, E8-T13, E8-T15 |
| E8-T17 | E7-T19, E7-T21, E8-T9 |
| E8-T18 | E7-T9, E7-T19, E7-T22, E8-T14, E8-T15, E8-T16, E8-T17 |
| E8-T21 | E8-T20 |
| E8-T22 | today's list mapped, with E8-T21 in place of E8-T20 |
| E8-T23 | E8-T8, E8-T12, E8-T15, E8-T21 |
| E8-T24 | E2-T13, E8-T13, E8-T14 |
| E8-T26 | E8-T25, E8-T21 |

## 3. Notes
- `schema-check` schedule: its text is today in E8-T14 (final E8-T16) with the run role in E8-T11. Give it one owner. Move the schedule, failure rule and test to E8-T13 when they need nothing from a later ticket; otherwise leave them and say why. Never in both.
- A pair is not split only when its final text clearly fits one PR. Then stop and tell the planner before the script runs, because every later number changes.
