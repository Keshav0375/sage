---
key: "E5-T2"
title: "Add env target and freeze the eval report schema"
epic: "E5"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E5-T1"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17", "deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#138-config-keys-names-proposed", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":407,"id":7043485846,"node_id":"I_kwDOSfd6OM8AAAABo9MQlg","url":"https://github.com/Keshav0375/FinAdvisor/issues/407"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Add the `env` target (live API URL of an `env-up` environment) and freeze the versioned JSON report schema that every later suite writes.

## Description
Implements the `env` target (13.1) and the report format (13.7). This is the frozen interface other lanes wait for ("eval report schema (E5-T2)").

Report JSON, `schema_version: 1`, fields: `schema_version`, `run_id`, git sha, `prompt_version`, `models` (answer, degrade, judge), `corpus_epoch`, `embed_gen`, `suite`, `target`, `arms`, per-metric values (Lee-corrected, with raw value kept), CIs, sign-flip flags, `gate` verdict (per-row pass/fail plus overall), `cost` (usd, live calls). Implement as a pydantic model in `backend/src/eval/report.py` plus an exported JSON Schema committed at `eval/report.schema.json`; changes after merge require a `schema_version` bump.
Writers: Markdown job summary; S3 `evals/<run_id>/report.json` in the bootstrap bucket (boto3, bucket from config, skipped with a log line when no bucket is configured so `local` stays offline); Langfuse dataset-run scores via the E0-T8 wrapper, best-effort.
`env` target: `--target env --base-url URL`, runs the smoke suite against the live API with a test principal; needs the ingested corpus. Config: `EVAL_TARGET`, `EVAL_BUDGET_USD`.

Out of scope: gate computation (E5-T11), the `eval-run` workflow (E5-T11), stats (E5-T8).

## Acceptance criteria
- [ ] Given a smoke run on `local`, when it finishes, then `report.json` validates against `eval/report.schema.json` and contains every field above (`backend/tests/eval/test_report.py::test_report_matches_schema`).
- [ ] Given the schema file, when regenerated from the pydantic model, then it equals the committed file (`test_report.py::test_schema_file_in_sync`).
- [ ] Given a report lacking `prompt_version` or `models`, when validated, then validation fails (`test_report.py::test_required_fields`).
- [ ] Given a moto-mocked S3 bucket, when a report is written, then object `evals/<run_id>/report.json` exists; given no bucket configured, then the write is skipped without error (`test_report.py::test_s3_write_and_skip`).
- [ ] Given a stub HTTP server speaking the SSE contract, when `--target env --base-url` runs smoke, then it exits 0 and the report records `target: "env"` (`backend/tests/eval/test_env_target.py::test_env_target_against_stub`).
