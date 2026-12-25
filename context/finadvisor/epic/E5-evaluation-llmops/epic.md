---
key: "E5"
title: "Evaluation and LLMOps (L-EVAL)"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":358,"id":7043432069,"node_id":"I_kwDOSfd6OM8AAAABo9I-hQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/358"}
updated: "2026-12-25"
---
## Goal
A deterministic, offline PR smoke now, and a measured quality loop later: golden set, calibrated judge, four-arm retrieval ladder, release gate and online sampling, all written to one versioned report.

## Scope
13 tickets, E5-T1..T13. Slice 1: replay harness and report schema (T1, T2). Phase 2: golden schema and golden-gen, labelling CLI, human span-verify, stats (T3, T4, T5, T8). Phase 3: `gpt-6.2-sol` judge run and human labels, calibration, ladder, release gate and `eval-run`, online sampling, prompt mirror (T6, T7, T9-T13). T5 and T7 are human work by Keshav (~6 h and ~3-4 h); the human chain is the longest serial item of the plan. Out of scope: guard sets and verifiers (E6), Langfuse unit budget and alarms (E8), Terraform for the eval roles (E7).

## ADRs
ADR-050 (evaluation: four-arm ladder, judge gate, harness; supersedes ADR-037 and the ADR-017 gate), ADR-054 (all model calls through Kong), ADR-055 (models), ADR-056 (embeddings and luna rerank), ADR-052 (delivery workflows).

## Models and runner spend
Golden-gen and judge calibration use `gpt-6.2-sol` at the standard rate through the runner's own Kong (`/llm/offline`). Ladder arms A2 and A3 use `gpt-6-luna` for rerank and contextual prefix. Runner spend is written to a JSONL file and uploaded to `ledger/runner/<YYYY-MM>/<run_id>.jsonl` (E5-T3, E5-T11); `eval-run` imports it into `llm_ledger`, golden-gen files are imported by E8-T6. `budget_usd` caps each run.

## Exit criteria
From 13.10:
- `eval run --suite smoke --target local` passes offline in <= 5 min with 0 live calls.
- Golden validator: >= 80 clusters, <= 5 items per cluster, jurisdiction slices >= 30, every item has evidence spans or an unanswerable flag.
- Stats module reproduces n=666 (delta 0.05, pd 0.15, alpha 0.0125) and, for Holm m=3 (alpha 0.0167, z=2.394), n=625 / 243 / 154 at delta 0.05 / 0.08 / 0.10.
- Judge calibration report shows TPR, TNR, Wilson CI, phi, Lee-corrected rates.
- A full run produces the versioned report in git, S3 and Langfuse, with gate verdict.
- Exploratory arms run in the harness and are blocked from changing defaults.

## Re-plan 2026-12-20 (pruned master)
- E5-T1: no longer folds in the deleted `backend/scripts/run_eval.py`; builds `backend/src/eval/` from scratch on the kept E0-T15 helpers and cassettes, and adds the `eval-smoke` CI job (with `tests/ci/test_ci_workflow.py` update). Stays M, no dep change. No ticket grew; other E5 tickets unchanged.
