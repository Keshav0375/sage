---
key: "E5-T13"
title: "Make prompts Git-canonical with best-effort Langfuse mirror"
type: "story"
epic: "E5"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T15", "E4-T9", "E5-T12"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness", "deep-dive/16-everything-as-code.md#162-what-is-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":406,"id":7043484913,"node_id":"I_kwDOSfd6OM8AAAABo9MM8Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/406"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Store prompts as `prompts/<name>/<hash>.md` in Git, derive `prompt_version` from the hash, and mirror to Langfuse labels without ever failing on it.

## Description
Implements the prompt rules of 13.7.
- Layout `prompts/<name>/<hash>.md`; `hash` = sha256 prefix of the file content; loader `load_prompt(name)` returns text plus `prompt_version` (hash). A CI check (a step in `eval-smoke.yml`, ASSUMPTION; its changed paths include `prompts/`) fails when a file name does not match its content hash or two files claim the same latest label.
- `prompt_version` is part of the answer-cache key (E1-T9), sent to `langfuse-tracer` as `X-FA-Prompt-Version` (so it is on every Langfuse generation) and set in every eval report; reuse the existing field, add no second source.
- Mirror: a script/step pushes prompts to Langfuse labels best-effort (Hobby prompt API access UNCONFIRMED): on API refusal or error it logs a warning and exits 0; Git stays canonical.
- A PR changing a prompt must carry refreshed cassettes: the E5-T1 hash check is the enforcement; this ticket adds a unit test that editing a prompt changes `prompt_version`.
- `prompts/` ships inside the `fa-api` image, so a rollback of the image also rolls back the prompts (16.2: git revert, new image). E5-T12 adds `COPY prompts/` to the runtime stage.
- Move `backend/src/llm_gateway/prompts/static_policy_v1.md` (E2-T6) to `prompts/static_policy/<hash>.md`. `llm_gateway` takes the text and `prompt_version` from `load_prompt("static_policy")`; delete the old loader. Set the `prompt_version` stamp of each `eval/replay/` file to the new hash; the text is unchanged, so make no live call.
Out of scope: the prompts' content, Langfuse prompt-managed fetch at runtime.

## Tests
- Unit: `backend/tests/eval/test_prompts.py` (stub Langfuse).
- Integration: `tests/compose/check_compose.sh` (the built `fa-api` image).
- Plan / workflow: `tests/ci/test_ci_workflow.py`.

## Acceptance criteria
- [ ] Given a prompt file whose name does not equal its content hash, when the lint runs, then it exits non-zero (`backend/tests/eval/test_prompts.py::test_hash_name_mismatch_fails`).
- [ ] Given a one-character edit to a prompt, when loaded, then `prompt_version` differs (`test_prompts.py::test_version_changes_with_content`).
- [ ] Given a Langfuse client stub raising a 403, when the mirror runs, then it logs a warning and returns success (`test_prompts.py::test_mirror_is_best_effort`).
- [ ] Given a stub Langfuse, when the mirror runs, then each prompt is pushed once with its hash as label (`test_prompts.py::test_mirror_pushes_labels`).
- [ ] Given the built `fa-api` image, when `load_prompt` runs inside it for each committed prompt, then it returns the text and the hash of the file in git (`tests/compose/check_compose.sh`, prompt step).
- [ ] Given `.github/workflows/eval-smoke.yml`, then a CI step runs the hash-name check on the committed `prompts/` and fails the PR on a mismatch (`tests/ci/test_ci_workflow.py::test_ci_runs_prompt_hash_check`).
- [ ] Given an `answer` turn, then `GatewayRequest.prompt_version` equals the hash of the `prompts/static_policy/` file, and no prompt file is left under `backend/src/` (`test_prompts.py::test_gateway_uses_git_prompt`).
- [ ] Given a prompt that was changed and then reverted to the earlier file, when `load_prompt` runs, then it returns the old `prompt_version` (`backend/tests/eval/test_prompts.py::test_revert_restores_version`).
