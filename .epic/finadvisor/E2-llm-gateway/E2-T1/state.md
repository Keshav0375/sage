---
status: "running"
stage: "build"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 2}
visits: {"research": 1, "plan": 2, "build": 2, "review": 1}
last_failures: [{"stage": "plan", "slug": "plan-missing-criterion", "reason": "run.sh as planned can exit 0 when it could not run its checks (criterion 1)"}, {"stage": "review", "slug": "schema-key-order-lost", "reason": "row 2 prints PASS, but Kong's chat route reorders the response_format schema keys, and the order changes per call"}]
area: ["infra", "ai"]
branch: "spike/E2-T1-spike-s-k1-kong-model-egress"
sha: "0146b0906d671eca65e95e4cc17ed55f041143db"
results: {}
pr: null
mark: 1041536
---
E2-T1 is running at stage build. Last failure in review: schema-key-order-lost: row 2 prints PASS, but Kong's chat route reorders the response_format schema keys, and the order changes per call
