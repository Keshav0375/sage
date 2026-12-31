---
status: "running"
stage: "ship"
attempt: {"research": 1, "plan": 2, "build": 1, "review": 2, "test": 1, "accept": 1, "ship": 1}
visits: {"research": 1, "plan": 2, "build": 2, "review": 2, "test": 1, "accept": 1, "ship": 1}
last_failures: [{"stage": "plan", "slug": "plan-arch-mismatch", "reason": "a shutdown cancel during a hanging save or put skips settle (plan items 28 and 41)"}, {"stage": "review", "slug": "deadline-not-held-on-hung-db", "reason": "a frozen Postgres during retrieval holds the turn past TURN_DEADLINE_S, with no error event and no settle"}]
area: ["ai", "backend", "database"]
branch: "feat/E2-T11-answer-workflow-sse-mapper"
sha: "88d58d92d558c905397ebb3e2a2932748510e5d9"
results: {"build": {"result": "pass", "sha": "88d58d92d558c905397ebb3e2a2932748510e5d9", "agent": "a4c70cef63d02a90c"}, "review": {"result": "pass", "sha": "88d58d92d558c905397ebb3e2a2932748510e5d9", "agent": "abab09ac3fa2e1d17"}, "test": {"result": "pass", "sha": "88d58d92d558c905397ebb3e2a2932748510e5d9", "agent": "ad452e2b7f7385603"}, "accept": {"result": "pass", "sha": "88d58d92d558c905397ebb3e2a2932748510e5d9", "agent": "a5651b0a34c346f2d"}}
pr: null
mark: 7554967
---
E2-T11 is running at stage ship. Last failure in review: deadline-not-held-on-hung-db: a frozen Postgres during retrieval holds the turn past TURN_DEADLINE_S, with no error event and no settle
