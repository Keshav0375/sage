---
key: "E5-T3"
title: "Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E4-T4", "E4-T5", "E4-T6", "E4-T10", "E5-T2"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#132-golden-set-d15-d16", "deep-dive/13-evaluation-and-llmops.md#1310-done-checks", "deep-dive/14-delivery-workflows.md#145-dispatch-workflows-d25-adr-052", "deep-dive/12-ai-system.md#123-model-routing-d2-d31-adr-043-adr-055", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use", "deep-dive/13-evaluation-and-llmops.md#1313-eval-spend-project-budget-role-and-spend-file-d45-d50", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-067-separate-openai-projects-for-ingest-and-evals"]
issue: {"repo":"Keshav0375/FinAdvisor","number":408,"id":7043486833,"node_id":"I_kwDOSfd6OM8AAAABo9MUcQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/408"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Define the golden-item schema, a validator that enforces the set's shape, and the env-less `golden-gen` workflow that produces ~600 candidates at the standard rate through the runner's own Kong, capped by a required `budget_usd` input, with the run's spend saved to a file.

## Description
Implements 13.2 and the golden validator done-check (13.10).

Schema (`eval/golden/schema.json`, JSONL items): `id`, `question`, `jurisdiction` (US/EU/UK), `cluster_id` (provision = CFR section, EU article/annex, UK SI provision, or one fund), `evidence_spans` (chunk/document ref + offsets) or `unanswerable: true`, `reference_answer`, `source` (S1-S5), `verified: bool`. Public-corpus and synthetic items only; private publisher items are dropped (R3).
Validator `eval golden validate [path]` (`GOLDEN_PATH=eval/golden/`): >= 80 clusters, <= 5 items per cluster, >= 30 items per jurisdiction slice, every item has evidence spans or the unanswerable flag. Exit non-zero with the failing rule.
`golden-gen` workflow (`.github/workflows/golden-gen.yml`, inputs `n_candidates` default 600 and `budget_usd`, `required: true`, no default; least-privilege permissions, a concurrency group and a time limit, ADR-079):
- The runner starts the Kong container from `kong/` with `KONG_OFFLINE_ROUTE_ENABLED=true`. `OPENAI_API_KEY` (the key of the eval OpenAI project, 13.13, ADR-067) comes from GitHub environment secrets and is given to the Kong container only; the job holds `KONG_LLM_API_KEY`. No direct provider call.
- `gpt-6.2-sol` generates candidates from the corpus with the S5 seed (`/llm/offline`, effort `low`, standard rate); `gpt-6.1-terra` closed-book x3 (`/llm/answer`) drops items answerable without evidence; `gpt-6-luna` entailment filter (`/llm/aux`). Model ids come from config.
- Output `golden-candidates.jsonl` as workflow artifact. Unanswerable items (~15%, ASSUMPTION) attach to the nearest provision cluster. Honeytoken strings per firm are carried for leak probes.
- Budget: a small per-run cap, new in this ticket, `backend/src/eval/run_cap.py` (name proposed): `RunCap(limit_usd)` with `spent_usd`, `add(cost_usd)` and `check()`. `limit_usd` is `budget_usd`. `check()` runs before each call and raises `RunCapExceeded` when `spent_usd` >= `limit_usd`; `add` takes the cost of each finished call. The run then aborts with a non-zero exit. It uses no database. E5-T10 reuses it.

Spend file (the runner has no database): `backend/src/llm_gateway/ledger_file.py` (name proposed), a ledger sink selected by `LLM_LEDGER_FILE` (name proposed). It writes one JSON line per model call in the row format of the E2-T13 export (reuse that serialiser; each row has a unique id). Each row also carries the four new ledger columns: `tenant_id` = the fixed id of the `eval` tenant (from the seed), a `turn_id` (a new uuid for each call), `month` (first day of the UTC month of `ts`, as a date) and `estimated`. 13.13: "Each spend-file row (E5-T3, E5-T10, E5-T11, E7-T19) carries the `eval` `tenant_id`, a `turn_id` and `estimated`." With this sink the gateway needs no database, so no tenant budget is reserved here; `budget_usd` limits the run, and the import counts the rows on the `eval` tenant (09 9.5). The workflow's `if: always()` step uploads the file to `s3://$PERSIST_BUCKET/ledger/runner/<YYYY-MM>/<run_id>.jsonl`, also when the run aborts or fails. Upload only, no import (E8-T6 imports these files at env-up). The bucket and the OIDC role come from E7; while `PERSIST_BUCKET` is unset, the step keeps the file as a workflow artifact and logs a warning. That run's spend is not in the `eval` tenant's `used_usd` until the artifact is uploaded by hand and imported, from `ledger/runner/<YYYY-MM>/<run_id>.jsonl`. A set `PERSIST_BUCKET` with a failed upload fails the job.

CI: the `eval-smoke` job of `eval-smoke.yml` (E5-T1) also runs `eval golden validate eval/golden/` (16.2). While `eval/golden/` holds no `*.jsonl` file yet, the command says so and exits 0 (ASSUMPTION).

Generation is a pure function of an injected LLM client so tests run with a stub.

Out of scope: human verification (E5-T4/T5), the committed 400-item set itself (produced when the workflow is run and the verified PR merges); live run: E9-T4 (the spend-file upload to the real bucket).

From E1: the gate fit on the real golden set is a criterion of E5-T10, not of this ticket, because the verified set is merged by E5-T5, which depends on this ticket.

## Tests
- Unit: `backend/tests/eval/test_golden_validator.py`, `backend/tests/eval/test_golden_gen.py` (stub LLM and stub Kong), `backend/tests/eval/test_run_cap.py`.
- Integration: `backend/tests/integration/test_runner_ledger_file.py` (Postgres).
- Plan / workflow: `backend/tests/eval/test_workflow_contract.py`, `tests/ci/test_ci_workflow.py`, `tests/ci/test_workflow_rules.py`.

## Acceptance criteria
- [ ] Given a fixture set of 400 items in 80 clusters, when `eval golden validate` runs, then exit 0 (`backend/tests/eval/test_golden_validator.py::test_valid_set_passes`).
- [ ] Given 79 clusters, or a cluster with 6 items, or a jurisdiction slice with 29 items, or an item with neither spans nor unanswerable flag, when validated, then exit non-zero naming the rule (`test_golden_validator.py::test_rejects_each_violation`, parametrised).
- [ ] Given a stub LLM client and a 600-candidate response, when golden-gen runs, then the closed-book and entailment filters drop the stubbed answerable-without-evidence and unentailed items and the output validates against the schema (`backend/tests/eval/test_golden_gen.py::test_filters_and_output`).
- [ ] Given a stubbed Kong, when golden-gen runs, then generator calls go to `/llm/offline`, closed-book calls to `/llm/answer`, entailment calls to `/llm/aux`, and no other host is contacted (`test_golden_gen.py::test_routes_through_kong`).
- [ ] Given a `budget_usd` that the stubbed spend reaches after N calls, when golden-gen runs, then call N+1 is not made, the exit code is non-zero and the spend file holds N rows (`test_golden_gen.py::test_budget_usd_aborts_run`).
- [ ] Given `RunCap(limit_usd=0.03)`, when two costs of 0.01 are added, then `check()` passes and `spent_usd` is 0.02; after a third it raises `RunCapExceeded` (`backend/tests/eval/test_run_cap.py::test_aborts_at_limit`).
- [ ] Given a run of N model calls with `LLM_LEDGER_FILE` set and no database, when it ends, then the file has N JSON lines with unique ids that `ledger_export import` loads into an empty DB with the same total (`backend/tests/integration/test_runner_ledger_file.py::test_rows_match_export_format`).
- [ ] Given `.github/workflows/golden-gen.yml`, when parsed, then the inputs are exactly `n_candidates` and `budget_usd` (required, no default), the Kong container gets `KONG_OFFLINE_ROUTE_ENABLED=true`, and the upload step has `if: always()`, key `ledger/runner/<YYYY-MM>/<run_id>.jsonl` and no `import` call (`backend/tests/eval/test_workflow_contract.py::test_golden_gen_contract`).
- [ ] Given a run with `LLM_LEDGER_FILE` set, then every row has `tenant_id` = the `eval` tenant id, a unique `turn_id`, `month` = the first day of the UTC month of `ts`, and `estimated` (`backend/tests/integration/test_runner_ledger_file.py::test_rows_carry_eval_tenant`).
- [ ] Given a private-publisher item in the candidates, when filtered, then it is absent from the output (`test_golden_gen.py::test_private_items_dropped`).
- [ ] Given `golden-gen.yml`, then an unset `PERSIST_BUCKET` selects the artifact upload with a `::warning::`, and a set one has no `continue-on-error` on the S3 upload (`backend/tests/eval/test_workflow_contract.py::test_golden_gen_bucket_fallback`).
- [ ] Given `eval/golden/schema.json`, then it is committed and every fixture item of the validator tests passes it, and an item without `cluster_id` fails (`backend/tests/eval/test_golden_validator.py::test_schema_file`).
- [ ] Given `.github/workflows/eval-smoke.yml`, then job `eval-smoke` runs `eval golden validate eval/golden/`; with no item file it exits 0, and with a set that breaks a rule it exits non-zero (`tests/ci/test_ci_workflow.py::test_eval_smoke_runs_golden_validator`, `backend/tests/eval/test_golden_validator.py::test_empty_dir_passes`).
- [ ] Given `golden-gen.yml`, then it has least-privilege permissions, a concurrency group and a time limit (`tests/ci/test_workflow_rules.py::test_workflow_basics`).
