# Small CI hardening found in the E2-T3 review

- type: bug, epic: E2, human only: no
- `epic-flow.yml:29` gives `PROJECT_TOKEN` to a script checked out from the pull request, so a branch in this repo can read the token. Older than E2-T3.
- A PR retargeted to `master` starts no CI run until the next push (default `pull_request` types). Older than E2-T3.
- `tests/ci/test_workflow_rules.py:86`: the gate check accepts a pipe (`ci_gate.py results | tee log` would hide a failure). Require the exact run line.
- `tests/ci/test_ci_workflow.py:46`: `job_block` does not end at a job key with a trailing comment. E2-T4 must write `backend-coverage:` with no comment on that line, or fix the regex.
