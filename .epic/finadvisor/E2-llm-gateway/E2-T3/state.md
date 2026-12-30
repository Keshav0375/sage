---
status: "running"
stage: "test"
attempt: {"research": 1, "plan": 1, "build": 1, "review": 2, "test": 1}
visits: {"research": 1, "plan": 1, "build": 2, "review": 2, "test": 1}
last_failures: [{"stage": "review", "slug": "gate-guard-misses-job", "reason": "today's three gates are correct, but the test that guards them does not see every job."}]
area: ["infra", "backend"]
branch: "feat/E2-T3-split-ci-workflows-and-gates"
sha: "21e2ffbaae4a4d30b5d691beb22f292bedbd8d21"
results: {"build": {"result": "pass", "sha": "21e2ffbaae4a4d30b5d691beb22f292bedbd8d21", "agent": "a2230ca33f449d450"}, "review": {"result": "pass", "sha": "21e2ffbaae4a4d30b5d691beb22f292bedbd8d21", "agent": "afcebcd6d43ec2737"}}
pr: null
mark: 930704
---
E2-T3 is running at stage test. Last failure in review: gate-guard-misses-job: today's three gates are correct, but the test that guards them does not see every job.
