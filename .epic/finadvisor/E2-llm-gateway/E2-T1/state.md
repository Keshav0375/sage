---
status: "running"
stage: "build"
attempt: {"research": 1, "plan": 2, "build": 1}
visits: {"research": 1, "plan": 2, "build": 1}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "run.sh as planned can exit 0 when it could not run its checks (criterion 1)"}]
area: ["infra", "ai"]
branch: "spike/E2-T1-spike-s-k1-kong-model-egress"
sha: null
results: {}
pr: null
mark: 795945
---
E2-T1 is running at stage build. Last failure in plan: plan-missing-criterion: run.sh as planned can exit 0 when it could not run its checks (criterion 1)
