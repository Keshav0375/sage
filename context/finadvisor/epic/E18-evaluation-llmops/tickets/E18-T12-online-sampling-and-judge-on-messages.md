---
key: "E18-T12"
title: "Add online sampling and judge scoring on messages"
epic: "E18"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E18-T9", "E17-T7"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "deep-dive/05-data-model-and-storage.md#53-tables", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "decision-logs.md#adr-050"]
issue: {"repo":"Keshav0375/FinAdvisor","number":418,"id":7043496470,"node_id":"I_kwDOSfd6OM8AAAABo9M6Fg","url":"https://github.com/Keshav0375/FinAdvisor/issues/418"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Sample completed turns into the outbox as `eval.sample` rows and have the worker score them with the calibrated judge into `eval_scores` and Langfuse.

## Description
Implements the "Online sampling" row of 13.5. 
- At answer completion (status `complete`), with probability `EVAL_SAMPLE_RATE=0.05` (ASSUMPTION default) write an outbox row `eval.sample` carrying ids, hashes and flags only, no text. Sampling is skipped when the judge is not calibrated (`eval/judge-status.json` `judge_passed` false).
- The `worker` (role `fa_worker`: SELECT on `messages`, INSERT on `eval_scores`, 05 5.3) consumes the row through the outbox relay (E17-T7), reads the redacted turn under RLS, scores with `ONLINE_JUDGE_MODEL` and writes `eval_scores` (`message_id`, `judge_model`, `metric`, `score`, `created_at`) and Langfuse scores. `fa_app` has no grant on `eval_scores`. Thumbs feedback is stored and sent as a score.
- Budget: when the Langfuse unit counter (09.3) is exhausted the sampler drops online scoring first; reports still land in git/S3 (13.9). Judge token spend counted in the spend ledger.
Out of scope: relay implementation (E17-T7), alarms (E20), UI thumbs control.

## Acceptance criteria
- [ ] Given `EVAL_SAMPLE_RATE=1.0` and a completed turn, when the turn finishes, then one `eval.sample` outbox row exists with no text field; given a `refused` or `failed` turn, then none (`backend/tests/eval/test_online_sampling.py::test_sample_row_content_free`).
- [ ] Given a seeded RNG and rate 0.05 over 2000 turns, when sampled, then the count is within 5% +/- 3 sigma of 100 (`test_online_sampling.py::test_sample_rate`).
- [ ] Given an `eval.sample` row and a stub judge, when the worker processes it as `fa_worker`, then an `eval_scores` row for the right tenant exists and `fa_app` cannot SELECT it (`backend/tests/integration/test_eval_scores_rls.py::test_worker_writes_app_cannot_read`).
- [ ] Given the unit budget is exhausted, when a sample is due, then no judge call or score write occurs and a drop counter increments (`test_online_sampling.py::test_budget_drop`).
- [ ] Given `judge_passed: false`, when a turn completes, then no sample row is written (`test_online_sampling.py::test_uncalibrated_judge_disables_sampling`).
