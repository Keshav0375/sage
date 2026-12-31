---
status: "running"
stage: "build"
attempt: {"research": 1, "plan": 1, "build": 1, "review": 2}
visits: {"research": 1, "plan": 1, "build": 2, "review": 1}
last_failures: [{"stage": "review", "slug": "no-store-missing", "reason": "the 6 new personal-data routes send no Cache-Control: no-store, which arch 17.10 requires from the api"}]
area: ["backend", "database"]
branch: "feat/E2-T17-conversation-and-feedback-routes"
sha: "03373eaa5dc77f638a5fecece755f71d7858b096"
results: {}
pr: null
mark: 8945321
---
E2-T17 is running at stage build. Last failure in review: no-store-missing: the 6 new personal-data routes send no Cache-Control: no-store, which arch 17.10 requires from the api
