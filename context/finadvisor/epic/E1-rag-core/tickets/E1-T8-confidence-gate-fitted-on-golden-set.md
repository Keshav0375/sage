---
key: "E1-T8"
title: "Add confidence gate with thresholds fitted on the golden set"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E1-T7","E5-T3"]
arch_refs: ["deep-dive/12-ai-system.md#1211-confidence-gate-d7","deep-dive/12-ai-system.md#1210-config-keys-v31-target","deep-dive/12-ai-system.md#1213-done-checks"]
issue: {"repo":"Keshav0375/FinAdvisor","number":409,"id":7043487775,"node_id":"I_kwDOSfd6OM8AAAABo9MYHw","url":"https://github.com/Keshav0375/FinAdvisor/issues/409"}
branch: null
pr: "https://github.com/Keshav0375/FinAdvisor/pull/465"
updated: "2026-12-25"
---
## Summary
`gate(passages) -> GateDecision` refuses when the rerank top score or the top1-top6 gap is below thresholds fitted by ROC on the golden set at refusal precision >= 0.9.

## Description
Quote 12.11: "Gate = rerank top score + top1-top6 score gap; thresholds fitted on the golden set by ROC at refusal precision >= 0.9, plus the `sufficient=false` path (ADR-008 change, r5-Q2). A gate refusal is no longer free: it costs the rerank call, about $0.002 (ESTIMATE). The reranker is now `gpt-6-luna` (D36): LLM scores (0-100) are coarser and less stable than cross-encoder scores, so the thresholds must be fitted again and the committed demo thresholds are invalid. Drift risk: thresholds shift when the rerank model changes; `eval-run` refits and the release gate checks the fitted values are committed."

Build:
- `backend/src/retrieval/gate.py`: `gate(passages) -> GateDecision(answer: bool, reason, score, gap)`; refuses (`answer=False`, refusal code `LOW_CONFIDENCE`) when `top.rerank_score < GATE_SCORE_MIN` or `(passages[0].rerank_score - passages[5].rerank_score) < GATE_GAP_MIN`; fewer than 6 passages uses the last available; no passages -> refuse. When `rerank_score` is None (degraded RRF order), the gate does not use rerank thresholds: refuse only on empty results (ASSUMPTION, arch is silent; reported as a question).
- Thresholds live in a committed file `backend/src/retrieval/gate_thresholds.json` (`GATE_SCORE_MIN`, `GATE_GAP_MIN`, `rerank_model`, `fitted_on` golden-set hash, `precision`, `date`) loaded as config; env override allowed.
- `backend/scripts/fit_gate.py` (create `backend/scripts/`; the v2 directory was deleted by E0-T16): reads the golden set (E5-T3 format: question, answerable flag, retrieved candidates with rerank scores or runs retrieval via the Retriever), sweeps a (score, gap) grid, picks thresholds maximising answered-recall subject to refusal precision >= 0.9, and writes the JSON. Answer-must-be-refused (`sentinel`) questions are included in the refuse class.
- Release check `scripts/check_gate_committed.py`: fails if `gate_thresholds.json.rerank_model` differs from the configured `RERANK_MODEL`.

Out of scope: building the golden set (E5), the numeric gate (E6), refusal SSE mapping (E2-T10).

From E1 close (2026-12-24): the real-golden-set criterion below (issue #409) is met in E5-T10, not in E5-T3: the verified set is merged by E5-T5. Until then the committed thresholds are a demo fit (`demo_set: true`); E2-T8 refits the demo set and `rerank_model` for the `gpt-6-luna` reranker. E1-T8 does not block E5-T10: its other criteria are done, and issue #409 stays open until E5-T10 closes it.

## Acceptance criteria
- [ ] Given passages with top score below `GATE_SCORE_MIN`, or a gap below `GATE_GAP_MIN`, when gated, then `answer=False` with reason `LOW_CONFIDENCE`; above both, `answer=True`: `backend/tests/unit/test_gate.py::test_refuse_and_answer_cases`.
- [ ] Given a synthetic golden set with known separable scores, when `fit_gate.py` runs, then the written thresholds give refusal precision >= 0.9 on that set and the file contains `rerank_model` and `fitted_on`: `backend/tests/unit/test_fit_gate.py::test_fit_meets_precision`.
- [ ] Given the real golden set (E5-T3) and recorded retrieval with `gpt-6-luna` rerank scores, when `fit_gate.py` runs in CI replay mode, then `gate_thresholds.json` is committed with precision >= 0.9 (command: `python backend/scripts/fit_gate.py --check`, exit 0; exits non-zero when the committed thresholds give < 0.9).
- [ ] Given `RERANK_MODEL` changed but the JSON not refit, when `python scripts/check_gate_committed.py` runs, then exit 1: `backend/tests/unit/test_gate.py::test_stale_thresholds_detected`.
- [ ] Given empty or degraded (no rerank_score) input, then no exception is raised and the documented decision is returned: `test_gate.py::test_degraded_and_empty`.
