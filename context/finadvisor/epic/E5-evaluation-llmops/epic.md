---
key: "E5"
title: "Evaluation and LLMOps (L-EVAL)"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E4"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#134-arm-set-and-ladder", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "deep-dive/13-evaluation-and-llmops.md#1312-rerank-and-gate-checks-d43-d44", "deep-dive/13-evaluation-and-llmops.md#1313-eval-spend-project-budget-role-and-spend-file-d45-d50", "decision-logs.md#adr-061-no-rerank-score-means-passages-only", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals", "decision-logs.md#adr-076-rag-recall-check-per-tenant-and-unsupported-quote-class"]
issue: {"repo":"Keshav0375/FinAdvisor","number":358,"id":7043432069,"node_id":"I_kwDOSfd6OM8AAAABo9I-hQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/358"}
updated: "2026-12-27"
---
## Goal
A deterministic, offline PR smoke first, then a measured quality loop: golden set, calibrated judge, four-arm retrieval ladder, release gate and online sampling, all written to one versioned report.

## Scope
13 tickets, E5-T1..T13. The release gate and `eval-run` workflow (E7-T19) are built in E7, because they use the `env-up` outputs. v3.4: E5 is built and tested with no deployed AWS environment (real OpenAI only through the local Kong; S3, Kong and the env API are stubbed or moto in tests). Every live run is in E9-T4. Slice 1: replay harness and report schema (T1, T2). Phase 2: golden schema and golden-gen, labelling CLI, human span-verify, stats (T3, T4, T5, T8). Phase 3: `gpt-6.2-sol` judge run and human labels, calibration, ladder, release gate and `eval-run`, online sampling, prompt mirror (E5-T6, E5-T7, E5-T9..T13, E7-T19). T5 and T7 are human work by Keshav (~6 h and ~3-4 h); the human chain is the longest serial item of the plan. v3.2: E5-T3, E5-T10, E5-T11, E7-T19 spend on the `eval` tenant with its own OpenAI project key. v3.3 (ADR-076): E5-T2 adds the report-only class "quote real, sentence not supported"; E5-T11 adds the per-tenant recall check against an exact scan, the run of that class, and one test arm (one extra retrieval after a gate refusal). E5-T10 compares 15 with 30 rerank candidates, fits the luna gate, sets `SIMILARITY_FLOOR` and repeats the 0.3% rerank failure check. E7-T19 gates on these. Out of scope: guard sets and verifiers (E6), Langfuse unit budget and alarms (E8), Terraform for the eval roles (E7).

## Workflows
| Workflow file | What starts it | What it does | Ticket |
|---|---|---|---|
| `eval-smoke.yml` | pull request | 40 recorded questions, 0 live calls; golden validator and prompt hash check; gate job `eval-smoke-gate` (required check) | E5-T1 (E5-T3, E5-T13 add steps) |
| `golden-gen.yml` | by hand | about 600 golden candidates through the runner's Kong, capped by `budget_usd`; no AWS environment | E5-T3 |
| `eval-run.yml` | by hand, or called | full evaluation on an environment, writes the release gate report; no deploy | built in E7-T19; live run E9-T4 |

## ADRs
ADR-050 (evaluation: four-arm ladder, judge gate, harness; supersedes ADR-037 and the ADR-017 gate), ADR-054 (all model calls through Kong), ADR-055 (models), ADR-056 (embeddings and luna rerank), ADR-052 (delivery workflows), ADR-061 (no rerank score means passages only), ADR-062 (budget per tenant), ADR-067 (separate OpenAI project for evals), ADR-076 (recall check per tenant and unsupported-quote class), ADR-079 (one workflow for one job).

## Models and runner spend
Golden-gen and judge calibration use `gpt-6.2-sol` at the standard rate through the runner's own Kong (`/llm/offline`). Ladder arms A2 and A3 use `gpt-6-luna` for rerank and contextual prefix. Runner spend is written to a JSONL file and uploaded to `ledger/runner/<YYYY-MM>/<run_id>.jsonl` (E5-T3, E7-T19); `eval-run` imports it into `llm_ledger` and updates the `eval` tenant's `used_usd`, golden-gen files are imported by E8-T6. Each row carries the `eval` `tenant_id`, a `turn_id`, `month` and `estimated`. `budget_usd` caps each run; at the `eval` tenant budget (demo $8 a month) the run aborts.

## Exit criteria
From 13.10:
- `eval run --suite smoke --target local` passes offline in <= 5 min with 0 live calls.
- Golden validator: >= 80 clusters, <= 5 items per cluster, jurisdiction slices >= 30, every item has evidence spans or an unanswerable flag.
- Stats module reproduces n=666 (delta 0.05, pd 0.15, alpha 0.0125) and, for Holm m=3 (alpha 0.0167, z=2.394), n=625 / 243 / 154 at delta 0.05 / 0.08 / 0.10.
- Judge calibration report shows TPR, TNR, Wilson CI, phi, Lee-corrected rates.
- The report writer writes the Markdown job summary and the versioned report to moto S3 and a stub Langfuse (E5-T2 tests). A full run on a live environment, with the report committed in git, is E9-T4.
- 15 rerank candidates are within 2 points of 30 (else 30 cut to 300 tokens); rerank timeouts plus errors <= 0.3%; `SIMILARITY_FLOOR` is set.
- Exploratory arms run in the harness and are blocked from changing defaults.
- The ladder summary lists recall@6 against an exact scan and p95 for each firm, and the unsupported-quote count (report only).
