---
key: "E9-T1"
title: "Run the full stack locally: all tests, coverage and Playwright with real OpenAI"
type: "story"
epic: "E9"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T4", "E2-T5", "E2-T7", "E2-T15", "E2-T17", "E3-T12", "E3-T13", "E4-T9", "E4-T10", "E4-T11", "E5-T1", "E5-T13", "E6-T2", "E6-T7", "E7-T25", "E8-T4", "E8-T23", "E8-T24"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9"]
issue: {"repo":"Keshav0375/FinAdvisor","number":526,"id":7324018017,"node_id":"I_kwDOSfd6OM8AAAABtIulYQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/526"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Run everything that E2 to E8 built on one laptop: all unit, integration and Playwright tests, the coverage gates, and the full stack with a real OpenAI key through Kong.
No AWS. The cassettes and replay files that need a real model are recorded here.

## Description
Implements [13.1](../../../arch/deep-dive/13-evaluation-and-llmops.md#131-components) (local target) and [12.2](../../../arch/deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9) (request flow). Keshav starts every step, on a clean checkout of `master`.

Cost: no AWS cost. Steps 4 to 7 call OpenAI and cost money; note the total of `llm_ledger` in the report. `OPENAI_API_KEY` is only in the local `.env` and only Kong reads it. Never commit it.

Report file: `docs/demo/local-run.md` in the step PR (ASSUMPTION). It holds each command, its exit code, the coverage numbers and the ledger total.

1. Backend and repo tests, with stub keys: `make test-unit`, `make test-integration`, `pytest tests/infra tests/smoke`, `python3 -m unittest discover -s tests/ci`, `pytest warehouse/dbt/tests tests/test_slo_check.py tests/load` (`tests/load` with the compose stack up), `python -m unittest tests/kong/test_render.py`, `terraform -chdir=<stack> test` for each stack that has tests.
2. Stack checks: `bash tests/kong/check_kong.sh`, `bash tests/kong/check_langfuse_tracer.sh`, `bash tests/compose/check_compose.sh`, `bash tests/compose/check_frontend.sh`.
3. Coverage and frontend: run `backend/scripts/coverage_gate.sh` on the data of step 1: run the two make targets of step 1 as `COVERAGE_FILE=.coverage.unit PYTEST_ADDOPTS=--cov make test-unit` and `COVERAGE_FILE=.coverage.integration PYTEST_ADDOPTS=--cov make test-integration` (as `backend-unit` and `backend-integration` of `ci-backend.yml` do, E2-T4; `backend-coverage` combines them). In `frontend/`: `npm ci && npm run lint && npm run typecheck && npm run coverage && npm run build && npm run e2e`.
4. Put the real `OPENAI_API_KEY` in `.env`. Also set `MOCK_LOGIN_TENANT_ID=00000000-0000-7000-8000-000000000011` and `MOCK_LOGIN_SUB=seed-firm-1-user-3` there (the tier 3 user of firm 1, E4-T10). Start the stack with the `local-auth` profile of E3-T12 (`-f docker-compose.yml -f docker-compose.local-auth.yml --profile local-auth`). The mock login is at `http://localhost:9100`. Run the seed command of E4-T10, `python -m src.seed` (ASSUMPTION), then load the firm corpus with `python -m src.ingest run --source firms` (E4-T10). Then run the two local specs against it: `E2E_BASE_URL=http://localhost:8080 E2E_USERNAME=<user> E2E_PASSWORD=<password> E2E_QUESTION="<a question that the first firm's documents answer>" npx playwright test`.
5. Synthetic firms check (E4-T10). Set `KONG_OFFLINE_ROUTE_ENABLED=true` on the local Kong only. Run the generator `backend/src/ingest/synthetic_firms.py` with `gpt-6.2-sol` (effort `low`, `/llm/offline`, standard rate, no Batch, never inside AWS). Use `python -m src.ingest.synthetic_firms --out <temporary folder>`: it writes each firm's three documents with its honeytoken. Do not replace the committed files, because the golden set uses them.
6. Record the seven `openai_*` cassettes (E2-T7): `openai_answer_cited`, `_insufficient`, `_truncated`, `_429_then_200`, `_500_twice`, `_interrupted`, `openai_degrade_cited`, with `REPLAY_RECORD=1` against the local Kong. A case that a real provider does not give on demand stays hand-written and marked UNVERIFIED in `docs/testing.md`. The loader refuses files with `authorization` or `api-key`.
7. If `prompts/static_policy/<hash>.md` changed after the recording (E6-T2 renames it to its new content hash when the `STANDING_DISCLAIMER` edit lands), re-record the E2-T7 cassettes and the 40 `eval/replay/` files of E5-T1 with `eval run --suite smoke --target local --llm-mode record`. Commit them in the step PR.

**When a step fails.** Stop. Open a fix PR with a regression test in the epic that owns the code. Run the step again. This ticket writes no feature code, no test code and no workflow code.

## Tests
None new. This ticket runs the tests of E2 to E8. Scripts: `backend/scripts/coverage_gate.sh` (E2-T4), `tests/kong/check_kong.sh` (E2-T5), `tests/compose/check_compose.sh` (present on `master`; changed by E2-T5, E2-T8, E2-T10, E7-T5), `tests/compose/check_frontend.sh` (E3-T12), the specs of `frontend/e2e/` (E3-T13), `backend/src/ingest/synthetic_firms.py` (E4-T10), the eval harness (E5-T1), `backend/tests/guard_in/test_disclaimer.py::test_replay_store_matches_prompt` (E6-T2).

## Acceptance criteria
- [ ] AC1: each command of steps 1 and 2 exits 0 with 0 failed tests. Proof: the report file.
- [ ] AC2: `coverage_gate.sh` exits 0: backend total at or above the `fail_under` of `backend/pyproject.toml` (80, or the value E2-T4 measured), unit and integration together. `npm run coverage` passes the frontend limit of 80% of lines. The changed-lines limit of 90% is shown green by the `backend-gate` and `frontend-gate` checks of the step PR. Proof: numbers in the report and the PR run link.
- [ ] AC3: `npm run lint`, `typecheck`, `build` and `e2e` exit 0, with all six spec files and 0 failures. Proof: the report file.
- [ ] AC4: with the real key, the `E2E_BASE_URL` run of step 4 passes `login.spec.ts` and `answer.spec.ts`: the answer streams and has a citation, through Kong. `docker compose exec api env` shows no `OPENAI_API_KEY`. Proof: the Playwright report and the ledger total.
- [ ] AC5: the generator run of step 5 uses model `gpt-6.2-sol`, effort `low`, route `/llm/offline` (seen in the `kong` log), writes 3 documents per firm with its honeytoken to the temporary folder, and `git status backend/corpus/synthetic` is clean (`backend/tests/ingest/test_synthetic_firms.py::test_generator_uses_offline_route` is green). Proof: the file list and the log lines.
- [ ] AC6: the seven `openai_*` cassettes are recorded, or each hand-written one is marked UNVERIFIED in `docs/testing.md`; `pytest backend/tests/llm_gateway/test_cassettes.py::test_all_replay_offline` passes and `grep -rilE 'authorization|api-key' backend/tests/fixtures/cassettes` prints nothing. Proof: the step PR.
- [ ] AC7: E6-T2 renames `prompts/static_policy/<hash>.md` to its new content hash and only restamps the replay files. So the E2-T7 cassettes are re-recorded here with real OpenAI through the local Kong (`REPLAY_RECORD=1`, step 6), and the 40 `eval/replay/` files of E5-T1 with its manual `record` mode (step 7), and committed in the step PR. Then `pytest backend/tests/guard_in/test_disclaimer.py::test_replay_store_matches_prompt` passes: each `eval/replay/` file carries the current `prompt_version`, and no network call is needed. Proof: the test output in the report.
