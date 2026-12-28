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
