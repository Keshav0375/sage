---
status: "running"
stage: "build"
attempt: {"research": 1, "plan": 2, "build": 1}
visits: {"research": 1, "plan": 2, "build": 1}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "the named test for \"probe success closes the breaker\" passes on code that never closes it."}]
area: ["ai", "backend"]
branch: "feat/E2-T12-breaker-tier-degrade-concurrency"
sha: null
results: {}
pr: null
mark: 10300729
---
E2-T12 is running at stage build. Last failure in plan: plan-missing-criterion: the named test for "probe success closes the breaker" passes on code that never closes it.
