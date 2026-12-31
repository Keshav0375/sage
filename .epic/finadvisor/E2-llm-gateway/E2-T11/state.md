---
status: "running"
stage: "build"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 2, "test": 1, "accept": 1, "ship": 2}
visits: {"research": 1, "plan": 2, "build": 3, "review": 2, "test": 1, "accept": 1, "ship": 1}
last_failures: [{"stage": "plan", "slug": "plan-arch-mismatch", "reason": "a shutdown cancel during a hanging save or put skips settle (plan items 28 and 41)"}, {"stage": "review", "slug": "deadline-not-held-on-hung-db", "reason": "a frozen Postgres during retrieval holds the turn past TURN_DEADLINE_S, with no error event and no settle"}, {"stage": "ship", "slug": "ci-backend-gate", "reason": "checks failed: backend-gate, backend-integration"}]
area: ["ai", "backend", "database"]
branch: "feat/E2-T11-answer-workflow-sse-mapper"
sha: "88d58d92d558c905397ebb3e2a2932748510e5d9"
results: {}
pr: null
mark: 7557016
---
E2-T11 is running at stage build. Last failure in ship: ci-backend-gate: checks failed: backend-gate, backend-integration
