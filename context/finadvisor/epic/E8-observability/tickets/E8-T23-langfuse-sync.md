---
key: "E8-T23"
title: "Sync Langfuse datasets, score configs and model prices from git"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T15", "E8-T13", "E8-T14"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":509,"id":7315820372,"node_id":"I_kwDOSfd6OM8AAAABtA6PVA","url":"https://github.com/Keshav0375/FinAdvisor/issues/509"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Langfuse datasets, score configs and model prices are JSON files in git, sent to Langfuse by one script that can also report differences.

## Description
For: both Langfuse projects (demo and prod). Why (16.2): "Langfuse datasets, score configs, model prices | `observability/langfuse/*.json`, `scripts/ops/langfuse_sync.py` | Langfuse public API (confirm each endpoint in E8-T23) | schema test, dry run | workflow after merge | the same script with `--check`, weekly | git revert, sync".

Build:
1. `observability/langfuse/datasets.json`, `score-configs.json`, `models.json`: the datasets and score configs that the eval code uses, and one price entry for each model id of the price table of E2-T7.
2. `scripts/ops/langfuse_sync.py`: reads the files, validates them against a schema, and creates or updates each object through the Langfuse public API. Host and keys come from the environment. A second run changes nothing. It deletes nothing. Modes: `--dry-run` (prints the changes, writes nothing) and `--check` (exit 1 on a difference).
3. First step: confirm each endpoint (list, create, update for the three object types) in the current Langfuse API docs, and write the endpoint and its limits in the script's docstring or `docs/runbooks/langfuse-sync.md`. If an object type has no usable endpoint, stop and report it.
4. `.github/workflows/langfuse-sync.yml` (name ASSUMPTION): sync after a merge that changes `observability/langfuse/**`; `--check` once a week. `workflow_dispatch` runs the sync, then `--check` (ASSUMPTION). One job per project. The prod job uses the GitHub environment `prod` and waits for its approval (ASSUMPTION).

Failure: an API error or a schema error makes the run red; it never touches traces or the request path.

Out of scope: the Langfuse wrapper and masking (E2-T15, E8-T5), prompts (git is canonical, E5-T13), eval runs. Live run: E9-T3 (demo project), E9-T7 (prod project).

## Tests
- Unit: `tests/ci/test_langfuse_sync.py` (`test_schema`, `test_idempotent_and_dry_run`, `test_check`, `test_prices_match_table`, `test_recorded_endpoints`, `test_workflow_triggers`), with a stub Langfuse and recorded responses.
- Integration: none. The script touches only the Langfuse API, no Postgres, Valkey, Kong or S3.

## Acceptance criteria
- [ ] Given the three files, then they pass the schema, and a bad file fails before any HTTP call (`tests/ci/test_langfuse_sync.py::test_schema`).
- [ ] Given a stub Langfuse, when the script runs twice, then the second run makes no write; with `--dry-run` there is no write at all (`test_langfuse_sync.py::test_idempotent_and_dry_run`).
- [ ] Given a stub where one price or score config differs or is missing, then `--check` exits 1 and names it; with no difference it exits 0 (`test_langfuse_sync.py::test_check`).
- [ ] Given `models.json` and the price table of the gateway, then every model id and price is equal (`test_langfuse_sync.py::test_prices_match_table`).
- [ ] Given recorded responses in the shape of the current Langfuse API docs for each list, create and update endpoint, then one sync and one `--check` pass, each request has the method and path that the script's docstring or `docs/runbooks/langfuse-sync.md` names, and an API error exits non-zero (`tests/ci/test_langfuse_sync.py::test_recorded_endpoints`).
- [ ] Given `langfuse-sync.yml`, then its triggers are a merge under `observability/langfuse/**`, the weekly `--check` and `workflow_dispatch` (sync, then `--check`), and the prod job has `environment: prod` (`tests/ci/test_langfuse_sync.py::test_workflow_triggers`).
