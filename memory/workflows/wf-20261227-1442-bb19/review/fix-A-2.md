# Fix A2: E4, E5, E6, arch 08 8.8

| report | row | ticket | result |
|---|---|---|---|
| part-E4-E6 | blocker: licence classes (six classes, per ruling "E4, E5, E6, 1") | E6-T7 (list, strings, criterion, two test names), E4-T10 (`synthetic`), E4-T6 (`sec_filing`), arch 08 8.8 (no count there) | applied. The E3-T9 part belongs to the other writer |
| part-E4-E6 | fix: E2-T2 and E3-T1 dependencies, `eval-smoke` side | E5-T1 | applied |
| part-E4-E6 | fix: E2-T2 dependency | E4-T9 | applied |
| part-E4-E6 | fix: quarantine row of a failing gold test | E4-T9 | applied |
| part-E4-E6 | fix: injected `unit_budget_ok()` | E5-T12 | applied. The E8-T5 part belongs to group B |
| part-E4-E6 | fix: thumbs score, E2-T17 dependency | E5-T12 | applied |
| part-E4-E6 | fix: restamp `eval/replay/` | E5-T13 | applied |
| part-E4-E6 | fix: E5-T1 and E5-T13 dependencies | E6-T2 | applied |
| part-E4-E6 | fix: one Presidio engine in the process pool | E6-T4 (3 places) | applied |
| part-E4-E6 | fix: `scan_diff_count` column | E6-T5 | applied |
| part-E4-E6 | nit: exit criterion needs no live run | E5 epic.md | applied |
| part-E4-E6 | nit: who builds `context_prefix` | E5-T10 | applied |
| part-E4-E6 | nit: E2-T10 dependency | E6-T1 | applied |
| part-E4-E6 | nit: integration test list; E2-T8 dependency | E4-T10, E4-T2 | applied |
| part-E3 | blocker: `llm_egress_ack`, with `test_seed_budgets` addition | E4-T10 | applied |
| part-E3 | fix: firm ids and `idp_sub`, with `test_seed_users` addition | E4-T10 | applied. The E3-T12 and E9-T1 parts belong to other writers |

## Seen, not changed

- E8-T5 must supply the counter to `unit_budget_ok()` and get `E5-T12` in `depends_on` (group B).
- E6-T4: the test name `test_shared_engine` now checks one pool, not one shared engine. No row renames it.
- E5-T12: the feedback route (api process) now sends to Langfuse. I did not check that the arch gives the api the Langfuse client and keys.
- No stray file: `/tmp/claude-501/p.sh` does not exist. The refused call never ran.

## Round 2 (update 19:25)

| point | ticket (changed file) | result |
|---|---|---|
| 1 licence strings and class list | E6-T7 | applied (criteria and test names already agree) |
| 1 licence strings | E3-T9 | applied (the criterion names the six classes and holds no string) |
| 1 new strings | arch 08 8.8 | applied |
| 1 "(the drill document too)" | E4-T10 | applied |
| 1 `licence_class` `sec_filing` | E4-T6 | applied in round 1; checked, no change |
| 1 literal `us_gov` | E4-T2 | applied |
| 1 literal `eu_consolidated_ccby` | E4-T4 | applied |
| 1 literal `ogl` | E4-T5 | applied |
| 1 grep for the old strings in E2 to E6 and arch 08 | all | applied: no hit |
| 2 `app.tenant_id` for the quarantine insert | E4-T9 | applied |
| 3 seed command `python -m src.seed` | E4-T10 | applied; the "Point the `local-auth` user" sentence is not added, as ruled |
| 4 `E2E_QUESTION` | E3-T13 | applied |
| 5 pointer E9-T3 | E2-T13 | applied in round 1; checked, no change |
| 5 pointer "E9-T1" | E4-T10 | applied |
| 5 "Live run: none" | E2-T14 (alarm sentence kept) | applied |
| 5 "Live run: none" | E2-T16 | applied |
| 5 "Live run: none" | E3-T11 | applied |
| 5 "Live run: none" | E4-T7 | applied |
| 5 "Live run: none" | E6-T5 | applied |

### Seen, not changed (round 2)
- E3-T12 changed during this round, and not by me: `${MOCK_LOGIN_HOST_PORT:-9100}` became `9100` (compared with `before-fix/round-A3/`). Check that this was intended.
- E9-T1 must use `python -m src.seed` and set `E2E_QUESTION` (group B).
