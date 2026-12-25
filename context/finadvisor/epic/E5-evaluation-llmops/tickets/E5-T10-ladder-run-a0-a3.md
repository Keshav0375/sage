---
key: "E5-T10"
title: "Run the retrieval ladder A0-A3 with paired stats"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T9", "E1-T7", "E1-T8"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":416,"id":7043494651,"node_id":"I_kwDOSfd6OM8AAAABo9My-w","url":"https://github.com/Keshav0375/FinAdvisor/issues/416"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Implement `eval run --suite ladder` over arms A0-A3 and the exploratory arms, producing recall@10 per arm with Holm-corrected paired contrasts.

## Description
Implements 13.4. Arms: A0 dense-only with section-path prefix; A1 = A0 + hybrid FTS/RRF; A2 = A1 + `gpt-6-luna` rerank; A3 = A2 + LLM contextual retrieval (`gpt-6-luna` prefix, ingest-time). Arms are selected through the retriever's pipeline switches (E1-T6/T7/T8), not forked code.
- Primary metric: deterministic evidence-span recall@10 per item, no judge, no answer call. Secondary descriptive: MRR, gold-version-in-top-5. Target `local` (pgvector service container); live model calls (embeddings, rerank) go through Kong (ASSUMPTION: the `local` target starts the Kong container). Re-embed only cache misses; rerank cost 400 items x 2 arms x $0.002 = ~$1.6 (ESTIMATE); the A3 prefix cost is to recompute.
- Analysis via the E5-T8 module: three adjacent contrasts, Holm m=3, per-cluster aggregation, exact McNemar and sign-flip. Verdict per contrast: `improved`, `no_difference` or `inconclusive` (underpowered; MDE ~10-13 points at 400 items stated in the report; "inconclusive means the component is off by default").
- Exploratory arms in the same harness (rerank off / 15 / 30 candidates; Ollama as answer model, local; contextual vs prefix; structured lookup vs table chunks; `AGENTIC_FOLLOWUP`); each declares its own metric before running; a guard makes it impossible for an exploratory arm result to change a default (the report marks them `exploratory: true` and the defaults-writer ignores them).
- A 30-item pilot mode (`--pilot 30`) that measures the discordant-pair rate pd and prints the achievable MDE.
- Report per E5-T2 schema, written to git summary and S3. Runs on retrieval or index change.
Out of scope: gate verdict (E5-T11), answer/judge metrics (final pipeline only, in the full suite).
- Spend outside `eval-run`: a live ladder run (for example on a laptop) takes `budget_usd` (required; `BudgetGuard` against the run's own spend) and writes the spend file with the E5-T3 `LLM_LEDGER_FILE` sink, then uploads it to `ledger/runner/<YYYY-MM>/<run_id>.jsonl`, also when the run aborts or fails. With `PERSIST_BUCKET` unset it keeps the file and warns (upload by hand).

Gate refit: the committed thresholds are a demo fit and are invalid for the luna reranker (LLM scores 0-100 are coarser and less stable than cross-encoder scores). Fit `GATE_SCORE_MIN` and `GATE_GAP_MIN` again on the golden set with luna scores recorded through `/llm/aux`.

This ticket owns three open questions (10.3). Measure each on the golden set and record the decision: (a) FTS uses `websearch_to_tsquery`, which requires every word: should it use an OR query or keywords? (b) When rerank is down the gate answers with no score check: is that acceptable? (c) Children of one parent can fill several of the 6 rerank places: should one parent be limited?

Also from E1: `scripts/fit_gate.py` does not read the golden-set format: add an adapter from the golden set plus recorded rerank scores to its set file (`demo`, `note`, `rerank_model`, `items` with `id`, `question`, `answerable`, `sentinel`, `rerank_scores`); E1-T8 criterion 3 (issue #409) waits for it. `fit_gate.py --check` has no floor on the number of refusals.

## Acceptance criteria
- [ ] Given a stub retriever with scripted per-item hits for four arms, when the ladder runs, then recall@10 per arm and the three contrast results equal hand-computed values (`backend/tests/eval/test_ladder.py::test_ladder_matches_hand_computation`).
- [ ] Given a contrast with too few discordant clusters, when run, then its verdict is `inconclusive` (`test_ladder.py::test_underpowered_is_inconclusive`).
- [ ] Given an exploratory arm that beats A3, when the run finishes, then defaults config is unchanged and the report marks the arm `exploratory: true` (`test_ladder.py::test_exploratory_cannot_change_defaults`).
- [ ] Given `--pilot 30`, when run, then pd and the resulting MDE are in the report (`test_ladder.py::test_pilot_reports_pd`).
- [ ] Given `eval run --suite ladder --target local` on the committed golden set, when it finishes, then it exits 0 and a report validating against the schema is committed (recorded in the PR).
- [ ] Given the verified golden set in `eval/golden/` and recorded `gpt-6-luna` rerank scores, when `scripts/fit_gate.py` fits the gate, then refusal precision is >= 0.9, the committed thresholds file has `demo_set: false` and `rerank_model: gpt-6-luna`, and `fit_gate.py --check` and `scripts/check_gate_committed.py` exit 0; this closes criterion 3 of E1-T8 (issue #409).
- [ ] Given a stubbed Kong, when arms A2 and A3 run, then rerank calls go to `/llm/aux` with model `gpt-6-luna`, and A3 retrieves over the chunks with the luna `context_prefix` (`test_ladder.py::test_a2_a3_use_luna`).
- [ ] Given the committed ladder summary, then it has one line each for questions (a), (b) and (c) with the measured numbers and the decision (`backend/tests/eval/test_ladder.py::test_summary_has_open_question_lines`).
- [ ] Given a live-mode ladder outside `eval-run` with a stubbed Kong and moto S3, then without `budget_usd` it exits non-zero before any call; when the budget is reached it aborts, and the spend file with one row per call made is uploaded under `ledger/runner/<YYYY-MM>/` (`backend/tests/eval/test_ladder.py::test_live_run_spend_file`).
