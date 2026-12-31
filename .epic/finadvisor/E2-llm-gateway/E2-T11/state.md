---
status: "running"
stage: "test"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 2, "test": 1, "accept": 1, "ship": 2}
visits: {"research": 1, "plan": 2, "build": 3, "review": 3, "test": 2, "accept": 1, "ship": 1}
last_failures: [{"stage": "plan", "slug": "plan-arch-mismatch", "reason": "a shutdown cancel during a hanging save or put skips settle (plan items 28 and 41)"}, {"stage": "review", "slug": "deadline-not-held-on-hung-db", "reason": "a frozen Postgres during retrieval holds the turn past TURN_DEADLINE_S, with no error event and no settle"}, {"stage": "ship", "slug": "ci-backend-gate", "reason": "checks failed: backend-gate, backend-integration"}]
area: ["ai", "backend", "database"]
branch: "feat/E2-T11-answer-workflow-sse-mapper"
sha: "ef723512d291f7a60e81caa75391911c730f0680"
results: {"build": {"result": "pass", "sha": "ef723512d291f7a60e81caa75391911c730f0680", "agent": "ae6e6c8942f3bd89d"}, "review": {"result": "pass", "sha": "ef723512d291f7a60e81caa75391911c730f0680", "agent": "a42ea53966342bebf"}}
pr: null
mark: 7633081
---
E2-T11 is running at stage test. Last failure in ship: ci-backend-gate: checks failed: backend-gate, backend-integration
