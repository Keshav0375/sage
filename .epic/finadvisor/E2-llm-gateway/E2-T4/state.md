---
status: "running"
stage: "test"
attempt: {"research": 1, "plan": 1, "build": 1, "review": 1, "test": 1}
visits: {"research": 1, "plan": 1, "build": 1, "review": 1, "test": 2}
last_failures: [{"stage": "test", "slug": "env-stale-pycache", "reason": "test_no_dev_extra_anywhere_under_github errors reading .github/scripts/__pycache__/epic_flow.cpython-314.pyc, a git-ignored file left by a review run"}]
area: ["infra", "backend"]
branch: "feat/E2-T4-coverage-gate-and-epic-order"
sha: "43ecc1eec2e94cd3f3938e615d611ad45cb63399"
results: {"build": {"result": "pass", "sha": "43ecc1eec2e94cd3f3938e615d611ad45cb63399", "agent": "ad1bd013aa40cfe31"}, "review": {"result": "pass", "sha": "43ecc1eec2e94cd3f3938e615d611ad45cb63399", "agent": "ae9ef786d4bbb92be"}}
pr: null
mark: 2529788
env: {"test": 1}
---
E2-T4 is running at stage test. Last failure in test: env-stale-pycache: test_no_dev_extra_anywhere_under_github errors reading .github/scripts/__pycache__/epic_flow.cpython-314.pyc, a git-ignored file left by a review run
