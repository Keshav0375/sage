---
key: "E5-T10"
title: "Run the retrieval ladder A0-A3 with paired stats"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E5-T9", "E1-T7", "E1-T8", "E4-T10"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "deep-dive/13-evaluation-and-llmops.md#1312-rerank-and-gate-checks-d43-d44", "deep-dive/13-evaluation-and-llmops.md#1313-eval-spend-project-budget-role-and-spend-file-d45-d50", "decision-logs.md#adr-061-no-rerank-score-means-passages-only", "deep-dive/12-ai-system.md#1211-confidence-gate-d7", "decision-logs.md#adr-076-rag-recall-check-per-tenant-and-unsupported-quote-class", "deep-dive/05-1-rls-indexes-versioning-and-deletion.md#512-vector-index-fts-and-the-hybrid-statement-d12"]
issue: {"repo":"Keshav0375/FinAdvisor","number":416,"id":7043494651,"node_id":"I_kwDOSfd6OM8AAAABo9My-w","url":"https://github.com/Keshav0375/FinAdvisor/issues/416"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Implement `eval run --suite ladder` over arms A0-A3 and the exploratory arms, producing recall@10 per arm with Holm-corrected paired contrasts.

## Description
Implements 13.4. Arms: A0 dense-only with section-path prefix; A1 = A0 + hybrid FTS/RRF; A2 = A1 + `gpt-6-luna` rerank; A3 = A2 + LLM contextual retrieval (`gpt-6-luna` prefix, ingest-time). Arms are selected through the retriever's pipeline switches (E1-T6/T7/T8), not forked code.
- Primary metric: deterministic evidence-span recall@10 per item, no judge, no answer call. Secondary descriptive: MRR, gold-version-in-top-5. Target `local` (pgvector service container); live model calls (embeddings, rerank) go through Kong (ASSUMPTION: the `local` target starts the Kong container). Re-embed only cache misses; rerank cost 400 items x 2 arms x $0.000975 (15 candidates) = ~$0.8 (ESTIMATE); the A3 prefix cost is to recompute.
- Analysis via the E5-T8 module: three adjacent contrasts, Holm m=3, per-cluster aggregation, exact McNemar and sign-flip. Verdict per contrast: `improved`, `no_difference` or `inconclusive` (underpowered; MDE ~10-13 points at 400 items stated in the report; "inconclusive means the component is off by default").
- Exploratory arms in the same harness (rerank off / 15 / 30 candidates; contextual vs prefix; structured lookup vs table chunks; `AGENTIC_FOLLOWUP`); each declares its own metric before running; a guard makes it impossible for an exploratory arm result to change a default (the report marks them `exploratory: true` and the defaults-writer ignores them).
- A 30-item pilot mode (`--pilot 30`) that measures the discordant-pair rate pd and prints the achievable MDE.
- Report per E5-T2 schema, written to git summary and S3. Runs on retrieval or index change.
RAG checks C1, C3 and C5 (ADR-076, 13.4, 13.5). They run with the ladder, on a retrieval or index change. Flag names are an ASSUMPTION.
1. C1, per-tenant recall (`--tenant-recall`, about $0 a month, ESTIMATE): for each firm, compare the HNSW + RLS results with an exact scan (no HNSW index) under the same RLS and filters. Run the smallest tenant, the strictest tier (tier 1, fewest rows, ASSUMPTION) and a past `as_of`. This ticket builds the fixture: a committed build with about 30% superseded rows (closed `system_range`, ASSUMPTION). The report lists recall@6 against the exact scan and retrieval p95 for each firm. A tenant is a miss when recall@6 is below 0.95 (ASSUMPTION) or retrieval p95 is above its latency budget in 12.2 (ASSUMPTION). A miss for any tenant is the partition trigger, next to the chunk count. Fix order: iterative scan (already set), partial index on current rows, exact scan for small tenants, LIST partitions. This ticket measures; it builds none of the fixes.
2. C3, unsupported-quote run (`--unsupported-quotes`, about $0.18 per 400 answers, ESTIMATE): over final-pipeline answers with their cited quotes, `gpt-6-luna` on `/llm/aux` counts each sentence whose quote is real but does not support it. It fills `unsupported_quote` of E5-T2. Report only: no threshold, no gate change. The spend rule below applies.
3. C5, one test arm, exploratory, adopted only on a win: one extra retrieval after a gate refusal, as a flagged eval arm. It changes neither the data model nor the product retrieval path.

Out of scope: a language-aware (EN, DE, FR) text search arm (trigger: the first DE or FR document; the corpus is English); gate verdict (E7-T19), answer/judge metrics (final pipeline only, in the full suite; the C3 run is the exception).
- Spend outside `eval-run`: a live ladder run (for example on a laptop) takes `budget_usd` (required; the `RunCap` of E5-T3, `backend/src/eval/run_cap.py`, against the run's own spend) and writes the spend file with the E5-T3 `LLM_LEDGER_FILE` sink, then uploads it to `ledger/runner/<YYYY-MM>/<run_id>.jsonl`. Each row carries `tenant_id` (the `eval` tenant), a `turn_id`, `month` and `estimated` (E5-T3). It uses the key of the eval OpenAI project. The upload also happens when the run aborts or fails. With `PERSIST_BUCKET` unset it keeps the file and warns (upload by hand).

Gate refit: the committed thresholds are a demo fit and are invalid for the luna reranker (LLM scores 0-100 are coarser and less stable than cross-encoder scores). Fit `GATE_SCORE_MIN` and `GATE_GAP_MIN` again on the golden set with luna scores recorded through `/llm/aux`.

Rerank and gate checks (13.12, D43, D44, ADR-061):
1. 15 against 30 candidates: run both. "15 is released only if recall@6 and refusal precision each stay within 2 points of 30". The report holds both numbers for both counts. If 15 loses more, the result is: 30 candidates cut to 300 tokens each. E7-T19 reads this from the report. This check is separate from the exploratory arms.
2. Fit the luna gate on the 15-candidate scores (or on the count that is released).
3. Fit `SIMILARITY_FLOOR` and set it (`backend/src/config.py`, `.env.example`, `docker-compose.yml`; it is unset until this ticket). It is compared with the cosine similarity of the best vector hit. With no rerank score: below the floor refuse, above it answer marked degraded. With no query vector: passages only.
4. Repeat the failure check of E2-T3: `gpt-6-luna` rerank timeouts (`RERANK_TIMEOUT_MS=1500`) plus errors <= 0.3% over at least 1,000 calls. If it fails: send a second equal call at 700 ms and use the first valid reply. If that also fails: tell Keshav the full-answer rate we can reach. Do not switch the gate off.

This ticket owns two open questions (10.3). Measure each on the golden set and record the decision: (a) FTS uses `websearch_to_tsquery`, which requires every word: should it use an OR query or keywords? (c) Children of one parent can fill several of the 6 rerank places: should one parent be limited?

Also from E1: `scripts/fit_gate.py` does not read the golden-set format: add an adapter from the golden set plus recorded rerank scores to its set file (`demo`, `note`, `rerank_model`, `items` with `id`, `question`, `answerable`, `sentinel`, `rerank_scores`); E1-T8 criterion 3 (issue #409) waits for it. `fit_gate.py --check` has no floor on the number of refusals.

## Acceptance criteria

### Part 1: ladder
- [ ] Given a stub retriever with scripted per-item hits for four arms, when the ladder runs, then recall@10 per arm and the three contrast results equal hand-computed values (`backend/tests/eval/test_ladder.py::test_ladder_matches_hand_computation`).
- [ ] Given a contrast with too few discordant clusters, when run, then its verdict is `inconclusive` (`test_ladder.py::test_underpowered_is_inconclusive`).
- [ ] Given an exploratory arm that beats A3, when the run finishes, then defaults config is unchanged and the report marks the arm `exploratory: true` (`test_ladder.py::test_exploratory_cannot_change_defaults`).
- [ ] Given `--pilot 30`, when run, then pd and the resulting MDE are in the report (`test_ladder.py::test_pilot_reports_pd`).
- [ ] Given `eval run --suite ladder --target local` on the committed golden set, when it finishes, then it exits 0 and a report validating against the schema is committed (recorded in the PR).
- [ ] Given the verified golden set in `eval/golden/` and recorded `gpt-6-luna` rerank scores, when `scripts/fit_gate.py` fits the gate, then refusal precision is >= 0.9, the committed thresholds file has `demo_set: false` and `rerank_model: gpt-6-luna`, and `fit_gate.py --check` and `scripts/check_gate_committed.py` exit 0; this closes criterion 3 of E1-T8 (issue #409).
- [ ] Given scripted results at 15 and 30 candidates, when 15 is 2.0 points below 30 in recall@6 and refusal precision, then the report releases 15; at 2.5 points in either one it releases 30 cut to 300 tokens (`backend/tests/eval/test_ladder.py::test_15_vs_30_rule`).
- [ ] Given the golden-set run, then `SIMILARITY_FLOOR` has a committed value with its refusal precision in the report, and a turn with no rerank score refuses below it, answers marked degraded above it, and returns passages only with no query vector (`backend/tests/eval/test_ladder.py::test_similarity_floor_fit`).
- [ ] Given at least 1,000 rerank calls, then the report records the timeout plus error rate; 3 failures in 1,000 pass and 4 fail (`backend/tests/eval/test_ladder.py::test_rerank_failure_rate_rule`; the measured rate is recorded in the PR).
- [ ] Given a stubbed Kong, when arms A2 and A3 run, then rerank calls go to `/llm/aux` with model `gpt-6-luna`, and A3 retrieves over the chunks with the luna `context_prefix` (`test_ladder.py::test_a2_a3_use_luna`).
- [ ] Given the committed ladder summary, then it has one line each for questions (a) and (c) with the measured numbers and the decision (`backend/tests/eval/test_ladder.py::test_summary_has_open_question_lines`).
- [ ] Given a live-mode ladder outside `eval-run` with a stubbed Kong and moto S3, then without `budget_usd` it exits non-zero before any call; when the budget is reached it aborts, and the spend file with one row per call made, each with the `eval` `tenant_id`, a `turn_id`, `month` and `estimated`, is uploaded under `ledger/runner/<YYYY-MM>/` (`backend/tests/eval/test_ladder.py::test_live_run_spend_file`).

### Part 2: C1, C3 and C5 checks (becomes the next ticket)
- [ ] Given the fixture, then 25% to 35% of its chunk rows are superseded and the exact-scan query plan uses no HNSW index (`backend/tests/eval/test_tenant_recall.py::test_fixture_and_exact_plan`).
- [ ] Given a stubbed HNSW leg that drops one row of the smallest firm, when `--tenant-recall` runs, then the report lists every firm for the tier 1 and past `as_of` cases, that firm has recall below 1.0, and no row of another firm appears (`test_tenant_recall.py::test_miss_is_reported_per_tenant`).
- [ ] Given scripted results where one firm has recall@6 of 0.94, one has p95 above the latency budget and one has 0.95 within budget, when `--tenant-recall` runs, then the first two are marked a miss and the third is not (`backend/tests/eval/test_tenant_recall.py::test_miss_rule`).
- [ ] Given the run on the fixture, then the committed summary has recall@6 and p95 for each firm (`test_tenant_recall.py::test_summary_has_each_firm`).
- [ ] Given a stubbed judge and answers with one supported sentence, one real but unsupported quote and one quote that is not in the passage, when `--unsupported-quotes` runs, then the count is 1, the call goes to `/llm/aux` with `gpt-6-luna`, and the thresholds file is unchanged (`backend/tests/eval/test_unsupported_quote.py::test_class_count`).
- [ ] Given the C5 arm, when the ladder runs, then it is marked `exploratory: true` with its declared metric, the extra retrieval runs only after a gate refusal, and no default or migration changes (`backend/tests/eval/test_ladder.py::test_c5_extra_retrieval_arm`).
