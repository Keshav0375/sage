---
key: "E5-T1"
title: "Build replay smoke harness: local target, 10 items, 0 live calls"
epic: "E5"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T5", "E1-T6"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#131-components", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":405,"id":7043484073,"node_id":"I_kwDOSfd6OM8AAAABo9MJqQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/405"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Ship the `eval run --suite smoke --target local --llm-mode replay` harness with a 10-item fixture set that runs offline with zero live LLM calls.

## Description
Implements the Eval harness and `local` target (13.1) and the deterministic PR smoke layer (13.5): "every PR, <= 5 min, $0 LLM"; the 10 items are slice 1 of the 40-fixture replay store (`REPLAY_FIXTURES=40` is reached later by adding fixtures, not by new code).

Build, under `backend/src/eval/` (new package, built from scratch: the v2 eval runner was deleted by E0-T16; reuse the kept E0-T15 helpers `backend/tests/helpers/http_replay.py` and the cassette format in `backend/tests/fixtures/cassettes/` rather than duplicating them):
- CLI `eval run --suite {smoke,ladder,full,judge-calib} --target {local,env} --arms ... --budget-usd N --llm-mode {live,replay}`. This ticket implements only `--suite smoke --target local`; other suites/targets exit with a clear "not implemented" error.
- Replay store: committed cassettes plus fixed vectors under `eval/replay/`, one file per fixture item, each carrying a hash of the prompt (`prompt_version`) it was recorded with. `llm_gateway` (E2-T5) runs in `llm_mode=replay`: cassettes replay inside the gateway, so the smoke needs no Kong and no provider key, and any attempt to reach the network fails the run.
- Smoke checks over the `local` target (GitHub-hosted runner + pgvector service container): SSE event order, verifier behaviour, refusal and `sufficient=false` paths, retrieval filters, leak probes (cross-tenant, tier, jurisdiction must be 0), plus the `fa_worker` cross-tenant case (worker role run as a firm tenant reads and writes zero rows of another firm).
- Cassette hash mismatch fails the run (13.9: "PR smoke fails on cassette hash mismatch; re-record by manual dispatch"). `record` mode is a manual input only, never default.
- Add the `eval-smoke` job of 14.3 PR CI to `.github/workflows/ci.yml` (it does not exist on the pruned master; update `tests/ci/test_ci_workflow.py` to expect it): `eval run --suite smoke --target local --llm-mode replay`, <= 5 min.
- Config keys used: `EVAL_TARGET`, `LLM_MODE`, `REPLAY_FIXTURES`.

Out of scope: report schema and `env` target (E5-T2), golden set, stats, judge, ladder, release gate, the full 40-fixture set beyond the 10 here (extended by owners of E6/E2 fixtures).

## Acceptance criteria
- [ ] Given a clean checkout with the pgvector service container and no network or API keys, when `eval run --suite smoke --target local --llm-mode replay` runs, then it exits 0, covers 10 items and reports 0 live calls (`backend/tests/eval/test_smoke_replay.py::test_smoke_passes_offline`).
- [ ] Given the network socket is patched to raise, when the smoke suite runs, then no socket is opened by `llm_gateway` (`test_smoke_replay.py::test_replay_makes_no_network_call`).
- [ ] Given one cassette whose recorded prompt hash differs from the current prompt, when the suite runs, then it exits non-zero naming the fixture (`test_smoke_replay.py::test_cassette_hash_mismatch_fails`).
- [ ] Given a firm-A principal and a honeytoken of firm B in the fixture corpus, when the leak probes and the `fa_worker` cross-tenant case run, then each returns 0 rows (`test_smoke_replay.py::test_leak_probes_zero`).
- [ ] Given a PR, when CI runs, then job `eval-smoke` is present, required and finishes in <= 5 min (`.github/workflows/ci.yml` job `eval-smoke`; check on the PR run).
- [ ] Given `eval/replay/`, then it holds 10 fixture files, each with a cassette, its fixed vectors and a `prompt_version` (`backend/tests/eval/test_smoke_replay.py::test_replay_store_layout`).
