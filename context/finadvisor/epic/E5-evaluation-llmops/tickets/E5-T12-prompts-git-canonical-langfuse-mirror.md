---
key: "E5-T12"
title: "Make prompts Git-canonical with best-effort Langfuse mirror"
epic: "E5"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E2-T13"]
arch_refs: ["deep-dive/13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17", "deep-dive/13-evaluation-and-llmops.md#139-failure-modes", "decision-logs.md#adr-050-evaluation-four-arm-ladder-judge-gate-harness"]
issue: {"repo":"Keshav0375/FinAdvisor","number":406,"id":7043484913,"node_id":"I_kwDOSfd6OM8AAAABo9MM8Q","url":"https://github.com/Keshav0375/FinAdvisor/issues/406"}
branch: null
pr: null
updated: "2026-12-25"
---
## Summary
Store prompts as `prompts/<name>/<hash>.md` in Git, derive `prompt_version` from the hash, and mirror to Langfuse labels without ever failing on it.

## Description
Implements the prompt rules of 13.7.
- Layout `prompts/<name>/<hash>.md`; `hash` = sha256 prefix of the file content; loader `load_prompt(name)` returns text plus `prompt_version` (hash). A CI check fails when a file name does not match its content hash or two files claim the same latest label.
- `prompt_version` is part of the answer-cache key (E1-T9), sent to `langfuse-tracer` as `X-FA-Prompt-Version` (so it is on every Langfuse generation) and set in every eval report; reuse the existing field, add no second source.
- Mirror: a script/step pushes prompts to Langfuse labels best-effort (Hobby prompt API access UNCONFIRMED): on API refusal or error it logs a warning and exits 0; Git stays canonical.
- A PR changing a prompt must carry refreshed cassettes: the E5-T1 hash check is the enforcement; this ticket adds a unit test that editing a prompt changes `prompt_version`.
Out of scope: the prompts' content, Langfuse prompt-managed fetch at runtime.

## Acceptance criteria
- [ ] Given a prompt file whose name does not equal its content hash, when the lint runs, then it exits non-zero (`backend/tests/eval/test_prompts.py::test_hash_name_mismatch_fails`).
- [ ] Given a one-character edit to a prompt, when loaded, then `prompt_version` differs (`test_prompts.py::test_version_changes_with_content`).
- [ ] Given a Langfuse client stub raising a 403, when the mirror runs, then it logs a warning and returns success (`test_prompts.py::test_mirror_is_best_effort`).
- [ ] Given a stub Langfuse, when the mirror runs, then each prompt is pushed once with its hash as label (`test_prompts.py::test_mirror_pushes_labels`).
