---
key: "E18-T10"
title: "Run the retrieval ladder A0-A3 with paired stats"
epic: "E18"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E18-T9", "E16-T7", "E16-T8"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "decision-logs.md#adr-050"]
issue: {"repo":"Keshav0375/FinAdvisor","number":416,"id":7043494651,"node_id":"I_kwDOSfd6OM8AAAABo9My-w","url":"https://github.com/Keshav0375/FinAdvisor/issues/416"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Implement `eval run --suite ladder` over arms A0-A3 and the exploratory arms, producing recall@10 per arm with Holm-corrected paired contrasts.

## Description
Implements 13.4. Arms: A0 dense-only with section-path prefix; A1 = A0 + hybrid FTS/RRF; A2 = A1 + rerank-3-lite; A3 = A2 + LLM contextual retrieval (Haiku 5.5, ingest-time). Arms are selected through the retriever's pipeline switches (E16-T6/T7/T8), not forked code.
- Primary metric: deterministic evidence-span recall@10 per item, no judge, no answer call. Secondary descriptive: MRR, gold-version-in-top-5. Target `local` (pgvector service container); re-embed only cache misses (ladder ~$1, ESTIMATE).
- Analysis via the E18-T8 module: three adjacent contrasts, Holm m=3, per-cluster aggregation, exact McNemar and sign-flip. Verdict per contrast: `improved`, `no_difference` or `inconclusive` (underpowered; MDE ~10-13 points at 400 items stated in the report; "inconclusive means the component is off by default").
- Exploratory arms in the same harness (ADR-037's four: contextual vs prefix, voyage-context-4 vs plain, rerank-3 vs lite, structured lookup vs table chunks; plus `AGENTIC_FOLLOWUP`); each declares its own metric; a guard makes it impossible for an exploratory arm result to change a default (the report marks them `exploratory: true` and the defaults-writer ignores them).
- A 30-item pilot mode (`--pilot 30`) that measures the discordant-pair rate pd and prints the achievable MDE.
- Report per E18-T2 schema, written to git summary and S3. Runs on retrieval or index change.
Out of scope: gate verdict (E18-T11), answer/judge metrics (final pipeline only, in the full suite).

## Acceptance criteria
- [ ] Given a stub retriever with scripted per-item hits for four arms, when the ladder runs, then recall@10 per arm and the three contrast results equal hand-computed values (`backend/tests/eval/test_ladder.py::test_ladder_matches_hand_computation`).
- [ ] Given a contrast with too few discordant clusters, when run, then its verdict is `inconclusive` (`test_ladder.py::test_underpowered_is_inconclusive`).
- [ ] Given an exploratory arm that beats A3, when the run finishes, then defaults config is unchanged and the report marks the arm `exploratory: true` (`test_ladder.py::test_exploratory_cannot_change_defaults`).
- [ ] Given `--pilot 30`, when run, then pd and the resulting MDE are in the report (`test_ladder.py::test_pilot_reports_pd`).
- [ ] Given `eval run --suite ladder --target local` on the committed golden set, when it finishes, then it exits 0 and a report validating against the schema is committed (recorded in the PR).
