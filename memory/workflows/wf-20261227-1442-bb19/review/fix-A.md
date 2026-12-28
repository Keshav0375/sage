# Fix A: E2 to E6, arch 17.13 and 08 8.8 (both writers)

# Fix A1: E2, E3, arch 17.13

| report | row | ticket | result |
|---|---|---|---|
| part-E2.md | T4:8 depends_on | E2-T4 | applied |
| part-E2.md | plan.md:108 (part of T4:8) | plan.md | not applied: the boss regenerates plan.md |
| part-E2.md | T10:8 depends_on | E2-T10 | applied |
| part-E2.md | plan.md:114 (part of T10:8) | plan.md | not applied: the boss regenerates plan.md |
| part-E2.md | plan.md:256 prose "E2-T1, E2-T2 and E2-T10 have no dependency..." | plan.md | not applied: the boss regenerates plan.md (this line is prose, not a table row) |
| part-E2.md | ci-kong jobs (a) | E2-T4 | applied |
| part-E2.md | ci-kong jobs (b) | E2-T4 | applied |
| part-E2.md | ci-kong jobs (c) | E2-T4 | applied |
| part-E2.md | ci-kong jobs (d) | E2-T4 | applied |
| part-E2.md | ci-kong jobs (e) | E2-T15 | applied |
| part-E2.md | ci-kong jobs (f) | E2-T15 | applied |
| part-E2.md | unique job names: sentence and criterion | E2-T2 | applied |
| part-E2.md | user and assistant rows: stage 7 and criterion | E2-T11 | applied |
| part-E2.md | T17:57 bullet | E2-T17 | applied |
| part-E2.md | live-run owner | E2-T13 | applied |
| part-E2.md | live-run owner | E2-T14 | applied; applied, then replaced in round 2 (fix-A-2.md) |
| part-E2.md | live-run owner | E2-T16 | applied; applied, then replaced in round 2 (fix-A-2.md) |
| part-E2.md | live-run owner | E2-T17 | applied |
| part-E2.md | epic.md:92 timings owner (same line as part-moves D12) | E2 epic.md | applied |
| part-E2.md | epic.md:74 GitHub settings | E2 epic.md | applied |
| part-E2.md | ci-kong path rule ASSUMPTION | E2-T4 | applied |
| part-E2.md | REJECTED: rename E2-T2 file | E2-T2 | not applied: REJECTED |
| part-E2.md | E7-T4:23 step -> section | E7-T4 | not applied: group B |
| part-E2.md | E9-T1:28 job name | E9-T1 | not applied: group B |
| part-E3.md | blocker mock login, E3-T12:32-33/41/48 (REPLACED by ruling E3, 1) | E3-T12 | applied as the ruling says; no change in backend/src/config.py |
| part-E3.md | llm_egress_ack | E4-T10 | not applied: E4 file, other writer |
| part-E3.md | .int.test.tsx names, and the T10:40 clause | E3-T5..T11 | applied |
| part-E3.md | 204 routes have no response model (lines 32, 61) | E3-T2 | applied |
| part-E3.md | mock login CORS | E3-T2 | applied |
| part-E3.md | mock user: MOCK_LOGIN_TENANT_ID and MOCK_LOGIN_SUB (ruling E3, 2) | E3-T12 | applied |
| part-E3.md | mock user: E4-T10 and E9-T1 parts | E4-T10, E9-T1 | not applied: other writers |
| part-E3.md | new Idempotency-Key after HTTP error | E3-T7 | applied |
| part-E3.md | source maps: "(deploy, E7)" -> "(E7-T13)" | E3-T11 | applied |
| part-E3.md | source maps: E7-T13 part | E7-T13 | not applied: group B |
| part-E3.md | "(infra)" -> "(E8-T3)" | E3-T11 | applied |
| part-E3.md | saved log query: E8-T3 part | E8-T3 | not applied: group B |
| part-E3.md | apiFetch owner (T2:47, T2:53, T4:44) | E3-T2, E3-T4 | applied |
| part-E3.md | delete "If E3-T2 ..." sentences | E3-T5 | applied |
| part-E3.md | depends_on E3-T9 and web-vitals 6.2.3 | E3-T11 | applied |
| part-E3.md | plan.md row of E3-T11 | plan.md | not applied: the boss regenerates plan.md |
| part-E3.md | --side frontend and /callback | E3-T1 | applied |
| part-E3.md | epic depends_on E0, E1, E2 | E3 epic.md | applied |
| rulings.md E3, 1 | arch 17.13 sentences (nothing there contradicted it) | arch 17-frontend.md | applied |
| rulings.md E3, 1 | grep for http://mock-login and a separate port/network: no leftover in E3 | E3-* | applied (nothing to correct) |
| rulings.md E4-E6, 1 | six licence classes in licence.ts and its criterion | E3-T9 | applied; applied, then replaced in round 2 (fix-A-2.md) |
| part-E7a.md | E2-T2:45 E7-T5 -> E7-T3 | E2-T2 | applied |
| part-moves.md | D12 (same line as part-E2 epic.md:92; part-E2 text used) | E2 epic.md | applied |

## Seen, not changed
- part-E9.md:105 (cited answer in the local run) also asks for a sentence in E3-T13:29 (`E2E_QUESTION`, skip `no_script_injection` in the second mode). Brief A1 does not list it. Check that someone applies it.
- E3-T12: `MOCK_LOGIN_HOST_PORT` can change the published port, but `cognito.domain` is fixed at `http://localhost:9100`. With another port the browser login would miss the mock. The ruling gives both texts.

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
