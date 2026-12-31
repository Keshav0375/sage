---
status: "running"
stage: "review"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 1}
visits: {"research": 1, "plan": 2, "build": 1, "review": 1}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "the named test for \"probe success closes the breaker\" passes on code that never closes it."}]
area: ["ai", "backend"]
branch: "feat/E2-T12-breaker-tier-degrade-concurrency"
sha: "3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72"
results: {"build": {"result": "pass", "sha": "3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72", "agent": "a1013430bf320ea8f"}}
pr: null
mark: 10342800
---
E2-T12 is running at stage review. Last failure in plan: plan-missing-criterion: the named test for "probe success closes the breaker" passes on code that never closes it.
