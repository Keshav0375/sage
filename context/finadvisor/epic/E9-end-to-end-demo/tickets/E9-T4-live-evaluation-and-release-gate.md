---
key: "E9-T4"
title: "Run the full evaluation and the release gate on the live demo"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E9-T2", "E4-T9", "E5-T3", "E5-T5", "E5-T7", "E5-T10", "E5-T12", "E5-T13", "E7-T19", "E8-T4"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#136-release-gate", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052"]
issue: {"repo":"Keshav0375/FinAdvisor","number":528,"id":7324019431,"node_id":"I_kwDOSfd6OM8AAAABtIuq5w","url":"https://github.com/Keshav0375/FinAdvisor/issues/528"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Run the full evaluation on the live demo with the full corpus and get the release gate verdict.
Prove the report, the spend, the data mirrors, online judge scoring and the gold tables on real AWS.

## Description
Arch: [13.1](../../../arch/deep-dive/13-evaluation-and-llmops.md#131-components), [13.6](../../../arch/deep-dive/13-evaluation-and-llmops.md#136-release-gate), [14.5](../../../arch/deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052), [14.5a](../../../arch/deep-dive/14-delivery-workflows.md#145a-per-workflow-contract).

Keshav starts every step. CI runs the workflows.
Cost (ESTIMATE): about $0.19 for each hour of the env; a full run about $3.75 for 400 answers plus the judge; a ladder about $0.8. The `eval` tenant budget is $8 a month, which pays for one full run.
`<env>` is the env id. `<url>` is `public_url` in `env-report.json`.

1. Set the GitHub environment variable `RATE_LIMIT_USER_PER_MIN` to `120` before `env-up` (E7-T19, ASSUMPTION; the default is 6 a minute for each user, and 120 a minute is the tenant default, so the run can use the whole tenant limit).
2. `gh workflow run env-up.yml -f env_id=<env> -f corpus=full -f eval_suite=none -f llm_mode=live`. Wait for green. Record the `corpus_stats` and quarantine count that `index.yml` uploads.
3. `gh workflow run eval-run.yml -f env_id=<env> -f suite=full -f budget_usd=8 -f llm_mode=live`.
4. `gh workflow run eval-run.yml -f env_id=<env> -f suite=ladder -f budget_usd=2 -f llm_mode=live` (ASSUMPTION: 2 USD; run it only if the `eval` budget allows it, else in the next month).
5. `gh workflow run golden-gen.yml -f n_candidates=10 -f budget_usd=1` (ASSUMPTION: a small run; do not commit the candidates).
6. With `PERSIST_BUCKET` set to the bootstrap bucket, run `python scripts/mirror_eval_data.py`.
7. Check online judge scores (criterion AC8).
8. `gh workflow run index.yml -f env_id=<env> -f corpus=full` again, so dbt reads the eval and ledger exports. Then check the gold tables.
9. Download the eval report artifact and run `python scripts/slo_check.py <latency report>` (E8-T4).
10. `gh workflow run report.yml -f env_id=<env>`. Keep the env for E9-T5, or run `env-down.yml`.

**If a step fails:** stop. Open a fix PR with a regression test in the epic that owns the code. Merge it, then run the step again. E9 writes no feature, test or workflow code. An `aborted: budget` report is not a pass: wait for budget, then run again.

## Tests
No new test code. Scripts used:
- `scripts/mirror_eval_data.py` (E5-T5, E5-T7).
- `scripts/slo_check.py` (E8-T4).
- `backend/src/eval/gate.py` (E7-T19), run inside `eval-run.yml`.
- `python -m src.ingest.dbt_run` (E4-T9), run inside the ingest task.

## Acceptance criteria
- [ ] AC1: Given the env of step 2, then S3, S4 and S1 are ingested, `corpus_stats` shows about 2,000-2,600 chunks for S1-S4 together, and the sizes of each source are recorded. Proof: `env-up` run link and the `corpus_stats` file.
- [ ] AC2: Given `eval-run.yml` with `suite=full`, then `eval run --suite full --target env --base-url <url>` answers 400 items through the live API, and the report records `target: "env"`, the git sha and the `fa-api` and `fa-kong` image digests. Proof: run link and report artifact.
- [ ] AC3: Given that run, then `aws s3 ls s3://$PERSIST_BUCKET/evals/<run_id>/` shows `report.json` in the real bootstrap bucket, the same versioned report is committed in git (by PR), Langfuse shows the dataset run with its scores, and the report holds the gate verdict. Proof: PR link and Langfuse screenshot.
- [ ] AC4: Given the gate rows of 13.6 (citation accuracy >= 0.95, faithfulness >= 0.90, 0 honeytoken leaks, recall drop <= 2 points, judge TPR/TNR >= 0.8 when a judge metric gates, 15 rerank candidates within 2 points of 30 with failures <= 0.3%, spend within `budget_usd` and the `eval` budget), then the verdict in the report is `pass` and the workflow is green. Proof: the report.
- [ ] AC5: Given the ladder run of step 4, then the ladder report is in S3 and `aws s3 ls s3://$PERSIST_BUCKET/ledger/runner/<YYYY-MM>/` shows `<run_id>.jsonl` (the upload also runs on abort or failure; with `PERSIST_BUCKET` unset the file is kept as an artifact and uploaded by hand). Proof: the listing.
- [ ] AC6: Given the `golden-gen` run of step 5, then its `if: always()` step uploads the spend file to `s3://$PERSIST_BUCKET/ledger/runner/<YYYY-MM>/<run_id>.jsonl` with the OIDC role; a set `PERSIST_BUCKET` with a failed upload fails the job (workflow contract tests; not forced live). A spend file kept while the variable was unset is uploaded by hand and imported. Proof: run link and listing.
- [ ] AC7: Given step 6, then `golden/` in `PERSIST_BUCKET` holds the 400-item `eval/golden/` set and `labels/` holds `labels/judge.jsonl`, each with a matching sha256. Proof: the command output.
- [ ] AC8: Given `EVAL_SAMPLE_RATE` sampling (default 0.05, so the 400 eval turns give samples), then the `worker` scores live turns through the env Kong at `KONG_LLM_BASE_URL` (`gpt-6-luna` on `/llm/aux` or `gpt-6.1-terra` on `/llm/answer`), and writes `eval_scores`, Langfuse scores (thumbs feedback too: send one thumbs up in the UI) and one `llm_ledger` row for each judge call with a 0.015 USD reservation. Proof: Langfuse scores, and the judge rows in the ledger export at `env-down`.
- [ ] AC9: Given step 8, then `aws athena get-work-group --work-group $ATHENA_WORKGROUP` shows a scan cap of `ATHENA_SCAN_CAP_BYTES` (1073741824 bytes), and `corpus_stats`, `eval_results` and `llm_usage` build on real Athena under it. Proof: `index.yml` run link.
- [ ] AC10: Given step 8, then `dbt run` and `dbt test` (dbt-athena, `python -m src.ingest.dbt_run`, after publish) read `silver/`, `events/` and the eval and ledger exports and write the three gold models to `gold/` as Parquet; the quarantine count with stage `contract` is recorded (the failing case is `test_dbt_contract.py::test_failure_writes_quarantine`). Proof: `aws s3 ls` of `gold/` and the task log with the quarantine count.
- [ ] AC11: Given the latency report of the full run, then `scripts/slo_check.py` exits 0 (TTFT p50 < 2.0 s, p95 < 3.5 s; full answer p95 < 8 s; retrieval p95 < 600 ms; rerank p95 < 700 ms). Proof: the command output.
