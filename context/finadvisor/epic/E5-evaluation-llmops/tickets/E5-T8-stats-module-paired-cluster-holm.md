---
key: "E5-T8"
title: "Build stats module: paired, cluster-aware, Holm m=3"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T2"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "deep-dive/13-evaluation-and-llmops.md#133-judge-gate-r2", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":414,"id":7043492708,"node_id":"I_kwDOSfd6OM8AAAABo9MrZA","url":"https://github.com/Keshav0375/FinAdvisor/issues/414"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Implement paired cluster-level tests, Holm correction, Wilson CI, Lee correction and the sample-size formula, checked against the published numbers.

## Description
Implements the Stats module (13.1): exact McNemar, sign-flip permutation, Holm, Wilson CI, Lee correction; `backend/src/eval/stats.py`, pure functions, no I/O.
- Per-cluster aggregation first (the cluster is the unit), then exact McNemar for binary metrics and sign-flip permutation for per-cluster mean differences; paired SE.
- Holm over the three adjacent contrasts A0->A1, A1->A2, A2->A3 (m=3): worst-case alpha 0.05/3 = 0.0167, z = 2.394.
- Sample size (Connor paired formula, power 0.8): `n_required(delta, pd, alpha)`.
- Wilson CI for proportions; Lee-corrected pass rate (r5b-A6) used for every reported pass rate; "sign flip" flag when the corrected delta differs in sign from the raw delta; phi reported (not gating).
- Underpowered contrast returns `inconclusive` (component stays off by default, 13.9).
Out of scope: wiring into the ladder run (E5-T10) and the judge gate thresholds (E5-T9).

## Tests
- Unit: `backend/tests/eval/test_stats.py`.
- Integration: none. Pure functions, no I/O.

## Acceptance criteria
- [ ] Given pd=0.15, delta=0.05, alpha=0.0125 (m=4), when `n_required` runs, then it returns 666 (`backend/tests/eval/test_stats.py::test_r5b_table_n666`).
- [ ] Given pd=0.15, power 0.8, alpha=0.05/3, when `n_required` runs for delta 0.05, 0.08, 0.10, then it returns 625, 243, 154 and the critical z is 2.394 (`test_stats.py::test_holm_m3_sample_sizes`).
- [ ] Given hand-computed discordant counts, when exact McNemar and the seeded sign-flip permutation run, then p-values match the reference values to 1e-9 (`test_stats.py::test_mcnemar_and_permutation_reference`).
- [ ] Given three p-values, when Holm runs, then adjusted rejections match the textbook step-down result including ties and one non-rejection (`test_stats.py::test_holm_stepdown`).
- [ ] Given a corrected delta of opposite sign to the raw delta, when summarised, then `sign_flip` is true (`test_stats.py::test_sign_flip_flag`); Wilson CI matches reference at 0.9 with n=64 (`test_wilson_reference`).
