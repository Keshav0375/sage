# Plan check, round 1 (checker a65ba90d299919e5e, Plan/sonnet, 2026-12-15)

Verdict: FAIL. C5 deps (no cycles), C6 first slice closed, C7 v2 map (315 rows) PASS.
FAILs: C1 E0 depends_on/size differ from plan.md rows; C2 vague ACs E9-T1 (3), E16-T12, E17-T1, E20-T1, E20-T5;
C3 v2-era anchors in E0-T1..T15 and bare ref in E20-T1; C8 plan.md section 5 v3 row unfilled
(computed: remaining 12.0 d / 14 tickets, total 16.0 d / 18 tickets, chain E0-T13 -> E16-T2 -> E16-T5 -> E17-T2 -> E17-T3 -> E17-T4 -> E18-T3 -> E18-T5 -> E18-T6 -> E18-T7 -> E18-T9 -> E18-T10 -> E18-T11);
C9 E0-T7 live AC names Cloud Run; E2-T5 filename stale (cloud-run, 3-9-4).

Planner rulings: ticket files are the truth for E0 deps and size (E0-T14 = M); plan.md rows are updated to match.
Done tickets keep their bodies; only arch_refs are repointed and the E0-T7 AC gets a v3 note. E2-T5 file is renamed (key, issue #43, branch unchanged).
Fixes applied by worker a63a233de203c4b9d.

# Round 2 (same checker, script scratchpad/chk2.py, 2026-12-15)

Verdict: PASS. C1-C9 all pass.
- C1: 95 files = 95 plan keys; sizes and depends_on match. Cosmetic: E8-T1 (done) is M in its file and "-" in plan.md.
- C2: every non-done ticket has runnable ACs. C3: every arch_ref (file, anchor, ADR) resolves. C4: epic field matches folder for all 95.
- C5: no cycles. C6: first slice is dependency-closed. C7: 315 rows (18 keep, 191 merge-into, 106 close), all targets are v3 keys.
- C8: 16.0 d total, 12.0 d remaining, equal to the section 5 v3 row. The chains differ only at ties (E17-T4 vs E17-T6, E0-T4/T5 vs E0-T9).
- C9: the remaining Cloud Run, GCP and BigQuery hits are history or out-of-scope notes. E0-T7 carries the v3 note.
- E2-T5: title says Kong 3.9.5, file renamed, no 3.9.4 text remains.
