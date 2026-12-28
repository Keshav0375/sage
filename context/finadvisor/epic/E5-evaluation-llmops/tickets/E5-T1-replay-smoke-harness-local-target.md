---
key: "E5-T1"
title: "Build replay smoke harness: local target, 40 items, 0 live calls"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T3", "E3-T1", "E2-T7", "E1-T6"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "deep-dive/16-everything-as-code.md#164-manual-steps"]
issue: {"repo":"Keshav0375/FinAdvisor","number":405,"id":7043484073,"node_id":"I_kwDOSfd6OM8AAAABo9MJqQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/405"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Ship the `eval run --suite smoke --target local --llm-mode replay` harness with a 40-item fixture set that runs offline with zero live LLM calls.

## Description
Implements the Eval harness and `local` target (13.1) and the deterministic PR smoke layer (13.5): "every PR, <= 5 min, $0 LLM". The replay store holds 40 fixture items (13.1, `REPLAY_FIXTURES=40`), and this ticket builds all 40.

Build, under `backend/src/eval/` (new package, built from scratch: the v2 eval runner was deleted by E0-T16; reuse the kept E0-T15 helpers `backend/tests/helpers/http_replay.py` and the cassette format in `backend/tests/fixtures/cassettes/` rather than duplicating them):
- CLI `eval run --suite {smoke,ladder,full,judge-calib} --target {local,env} --arms ... --budget-usd N --llm-mode {live,replay,record}`. This ticket implements only `--suite smoke --target local`; other suites/targets exit with a clear "not implemented" error.
- Replay store: committed cassettes plus fixed vectors under `eval/replay/`, one file per fixture item, each carrying a hash of the prompt (`prompt_version`) it was recorded with. `llm_gateway` (E2-T7) runs in `llm_mode=replay`: cassettes replay inside the gateway, so the smoke needs no Kong and no provider key, and any attempt to reach the network fails the run.
- Smoke checks over the `local` target (GitHub-hosted runner + pgvector service container): SSE event order, verifier behaviour, refusal and `sufficient=false` paths, retrieval filters, leak probes (cross-tenant, tier, jurisdiction must be 0), plus the `fa_worker` cross-tenant case (worker role run as a firm tenant reads and writes zero rows of another firm).
- Cassette hash mismatch fails the run (13.9: "PR smoke fails on cassette hash mismatch; re-record by manual dispatch"). `record` mode is a manual input only, never default: `eval run --suite smoke --target local --llm-mode record` calls the local Kong and writes the `eval/replay/` files again; it refuses to run in CI. Here a stub upstream tests it; E9-T1 runs it with real OpenAI.
- Create the new workflow `.github/workflows/eval-smoke.yml` for the `eval-smoke` check of 14.3 PR CI (ADR-079: one workflow for one job; update `tests/ci/test_ci_workflow.py` to expect the file). It only evaluates: no deploy, no indexing.
  - Starts on every pull request to `master` and `main`. No path filter on the workflow itself.
  - Job `eval-smoke` (pgvector service container, no secrets): `eval run --suite smoke --target local --llm-mode replay`, `timeout-minutes: 5`. It has `needs: changes` and is skipped when `changes` gives `run=false`.
  - Job `changes` (shown name `eval-smoke-changes`) runs `ci_gate.py changed --side eval-smoke` (this ticket adds the side `eval-smoke` to `.github/scripts/ci_gate.py`): `run=true` when a changed file is under `backend/`, `prompts/`, `eval/` or `docs/contracts/` (14.3.1 point 2), or is this workflow file, and on a push; else `run=false`.
  - Last job `eval-smoke-gate`: `needs` every other job of the file, `if: always()`, runs `ci_gate.py results`: passes when each needed job passed or was skipped by path, fails on a failed, cancelled or unexpectedly skipped job.
  - Least-privilege `permissions`, a `concurrency` group and a time limit on each job.
  - After one green run, add `eval-smoke-gate` to the required checks of `master` and `main` (GitHub only, no AWS). Manual step until E7-T4 takes it over (16.4): the owner makes the new gate required by `gh api`: add it to the list in `.github/scripts/branch_rules.py` and run the script.
- Config keys used: `EVAL_TARGET`, `LLM_MODE`, `REPLAY_FIXTURES`.

Out of scope: report schema and `env` target (E5-T2), `eval-run.yml` (E7-T19), golden set, stats, judge, ladder, release gate.

## Tests
- Unit: none. Every smoke case runs against the database, so all are in the integration file.
- Integration: `backend/tests/eval/test_smoke_replay.py` (marker `integration`, pgvector service container).
- Plan / workflow: `tests/ci/test_workflow_rules.py` (made by E2-T3), `tests/ci/test_ci_workflow.py`, `tests/ci/test_branch_rules.py`.

## Acceptance criteria
- [ ] Given a clean checkout with the pgvector service container and no network or API keys, when `eval run --suite smoke --target local --llm-mode replay` runs, then it exits 0, covers 40 items and reports 0 live calls (`backend/tests/eval/test_smoke_replay.py::test_smoke_passes_offline`).
- [ ] Given the network socket is patched to raise, when the smoke suite runs, then no socket is opened by `llm_gateway` (`test_smoke_replay.py::test_replay_makes_no_network_call`).
- [ ] Given a stub upstream, when the suite runs with `--llm-mode record`, then it writes one file per fixture with the current `prompt_version` and no key in a file, and with `CI=true` it exits non-zero and writes nothing (`test_smoke_replay.py::test_record_mode`).
- [ ] Given one cassette whose recorded prompt hash differs from the current prompt, when the suite runs, then it exits non-zero naming the fixture (`test_smoke_replay.py::test_cassette_hash_mismatch_fails`).
- [ ] Given a firm-A principal and a honeytoken of firm B in the fixture corpus, when the leak probes and the `fa_worker` cross-tenant case run, then each returns 0 rows (`test_smoke_replay.py::test_leak_probes_zero`).
- [ ] Given `.github/workflows/eval-smoke.yml`, when parsed, then job `eval-smoke` runs `eval run --suite smoke --target local --llm-mode replay` with `timeout-minutes: 5` and no secret (`tests/ci/test_ci_workflow.py::test_eval_smoke_workflow`); the PR run shows it finished in <= 5 min.
- [ ] Given `eval-smoke.yml`, then job `eval-smoke-gate` needs every other job of the file (`tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`).
- [ ] Given `eval-smoke.yml`, then the workflow has no path filter and starts on every PR (`tests/ci/test_workflow_rules.py::test_no_workflow_path_filter`).
- [ ] Given needed jobs that are success or skipped by path, then `eval-smoke-gate` (`if: always()`) passes; given failure or cancelled, it fails (`tests/ci/test_workflow_rules.py::test_gate_results`).
- [ ] Given `eval-smoke.yml`, then it has least-privilege permissions, a concurrency group and time limits (`tests/ci/test_workflow_rules.py::test_workflow_basics`).
- [ ] Given one green run, when the required-check script of E2-T3 runs, then `eval-smoke-gate` is a required check on `master` and `main` (command output in the PR).
- [ ] Given changed files under `backend/`, `prompts/`, `eval/` or `docs/contracts/`, or `eval-smoke.yml` itself, or a push, then `changes` gives `run=true`; only other files give `run=false` (`tests/ci/test_workflow_rules.py::test_changed_paths_eval_smoke`).
- [ ] Given the branch rules list, then it holds `eval-smoke-gate` (`tests/ci/test_branch_rules.py::test_required_checks_are_job_ids`).
- [ ] Given `eval/replay/`, then it holds 40 fixture files, each with a cassette, its fixed vectors and a `prompt_version` (`backend/tests/eval/test_smoke_replay.py::test_replay_store_layout`).
